"""
backend/modes/subasta_pokemon/pvp_tournament.py
Gestor de Torneo PvP (Round-Robin Paralelo / Secuencial), Team Preview,
resolución simultánea de turnos y Modo Espectador para Subasta Pokémon.
"""

import copy
from typing import Any, Dict, List, Optional, Tuple

from backend.engine.pkmn_ai_engine.core.adapter import adapt_draft_pokemon, get_ev_cap_for_year
from backend.engine.pkmn_ai_engine.core.models import Action, BattleSnapshot
from backend.engine.pkmn_ai_engine.core.pvp_projector import (
    build_team_preview_for_viewer,
    project_battle_for_viewer,
    update_revealed_meta_from_events,
)
from backend.engine.pkmn_ai_engine.resolver.combat_engine import CombatEngine
from backend.modes.subasta_pokemon import orders_engine


def get_tournament_year_for_stage(stage: int) -> int:
    if stage <= 4:
        return 1
    if stage <= 8:
        return 2
    return 3


def get_level_cap_for_year(year: int) -> int:
    if year <= 1:
        return 20
    if year == 2:
        return 40
    return 100


def generate_round_robin_matches(players: List[str], year: int) -> List[Dict[str, Any]]:
    """
    Genera emparejamientos todos-contra-todos (Round-Robin) usando el método del círculo
    para distribuir los turnos de forma equilibrada cuando se juega en orden.
    """
    clean_players = [p for p in players if p]
    if len(clean_players) < 2:
        return []

    roster: List[Optional[str]] = list(clean_players)
    if len(roster) % 2 == 1:
        roster.append(None)  # Bye

    n = len(roster)
    num_rounds = n - 1
    matches: List[Dict[str, Any]] = []
    match_counter = 0

    working = list(roster)
    for r_idx in range(num_rounds):
        for i in range(n // 2):
            p1 = working[i]
            p2 = working[n - 1 - i]
            if p1 is None or p2 is None:
                continue
            match_counter += 1
            # Alternar lado P1/P2 por ronda para balance visual
            if r_idx % 2 == 1 and i == 0:
                p1, p2 = p2, p1
            matches.append({
                "match_id": f"y{year}_m{match_counter}",
                "round": r_idx + 1,
                "p1": p1,
                "p2": p2,
                "status": "pending",
                "winner": None,
                "loser": None,
                "p1_points": 0,
                "p2_points": 0,
                "p1_alive": 0,
                "p2_alive": 0,
                "finish_reason": None,
                "team_preview": None,
                "active_battle": None,
                "spectators": [],
            })
        # Rotar todos excepto el primero
        working = [working[0]] + [working[-1]] + working[1:-1]

    return matches


def init_tournament_phase(subasta_state: Dict[str, Any]) -> Dict[str, Any]:
    """Inicializa la estructura del torneo PvP para la etapa actual (4, 8 o 12)."""
    stage = int(subasta_state.get("current_stage", 4))
    year = get_tournament_year_for_stage(stage)
    mode = subasta_state.get("combat_schedule_mode", "parallel")
    if mode not in ("parallel", "sequential"):
        mode = "parallel"

    players = list(subasta_state.get("player_order") or subasta_state.get("players", {}).keys())
    matches = generate_round_robin_matches(players, year)

    tournament = {
        "year": year,
        "mode": mode,
        "status": "team_setup" if matches else "completed",
        "locked_teams": {},
        "matches": matches,
        "current_match_id": matches[0]["match_id"] if (mode == "sequential" and matches) else None,
    }
    subasta_state["tournament_phase"] = tournament
    return tournament


def ensure_tournament_phase(subasta_state: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    stage = int(subasta_state.get("current_stage", 0))
    if stage not in (4, 8, 12):
        return None
    expected_year = get_tournament_year_for_stage(stage)
    existing = subasta_state.get("tournament_phase")
    if not existing or int(existing.get("year", 0)) != expected_year:
        return init_tournament_phase(subasta_state)
    return existing


def find_match(tournament: Dict[str, Any], match_id: str) -> Optional[Dict[str, Any]]:
    for m in tournament.get("matches", []):
        if m.get("match_id") == match_id:
            return m
    return None


def lock_player_pvp_team(
    subasta_state: Dict[str, Any],
    username: str,
    pokemon_indices: List[int],
) -> Tuple[bool, str]:
    tournament = ensure_tournament_phase(subasta_state)
    if not tournament:
        return False, "No estás en una fase de torneo PvP."

    player = subasta_state.get("players", {}).get(username)
    if not player:
        return False, "Jugador no encontrado en la sala."

    if int(player.get("money", 0)) < 0:
        return False, "Tienes saldo negativo. Vende Pokémon antes de confirmar tu equipo."

    owned = player.get("pokemon", [])
    if not owned:
        return False, "No tienes Pokémon en tu colección para combatir."

    if not isinstance(pokemon_indices, list):
        return False, "Selección de equipo inválida."

    deduped: List[int] = []
    seen = set()
    for raw_idx in pokemon_indices:
        try:
            idx = int(raw_idx)
        except (TypeError, ValueError):
            continue
        if 0 <= idx < len(owned) and idx not in seen:
            seen.add(idx)
            deduped.append(idx)
        if len(deduped) == 6:
            break

    required_count = min(6, len(owned))
    if len(deduped) < required_count:
        return False, f"Debes seleccionar {required_count} Pokémon en tu alineación."

    tournament.setdefault("locked_teams", {})[username] = deduped

    all_players = set(subasta_state.get("players", {}).keys())
    locked_players = set(tournament["locked_teams"].keys())
    if all_players and all_players.issubset(locked_players):
        if tournament.get("matches"):
            if tournament.get("status") == "team_setup":
                tournament["status"] = "in_progress"
        else:
            tournament["status"] = "completed"

    return True, ""


def _build_adapted_team(player_data: Dict[str, Any], indices: List[int], year: int) -> List[Dict[str, Any]]:
    target_level = get_level_cap_for_year(year)
    base_ev_cap = get_ev_cap_for_year(year)
    bonus_by_year = player_data.get("ev_cap_bonus_by_year") or {}
    year_delta = int(bonus_by_year.get(str(int(year)), bonus_by_year.get(int(year), 0)) or 0)
    owned = player_data.get("pokemon", [])
    team_dicts: List[Dict[str, Any]] = []
    used_ids = set()

    for slot_idx, poke_idx in enumerate(indices[:6]):
        if not 0 <= poke_idx < len(owned):
            continue
        raw_poke = copy.deepcopy(owned[poke_idx])
        poke_delta = (
            int(raw_poke.get("ev_cap_bonus") or 0)
            if int(raw_poke.get("ev_cap_bonus_year") or 0) == int(year)
            else 0
        )
        poke_ev_cap = max(0, min(510, base_ev_cap + year_delta + poke_delta))
        ps = adapt_draft_pokemon(raw_poke, override_level=target_level, max_ev_total=poke_ev_cap)
        ps.slot_index = slot_idx
        ps.revealed = False

        # Garantizar ID único dentro del equipo si hay especies repetidas
        base_id = ps.id
        if base_id in used_ids:
            ps.id = f"{base_id}#{slot_idx}"
        used_ids.add(ps.id)
        team_dicts.append(ps.to_dict())

    return team_dicts


def get_viewer_role(match: Dict[str, Any], username: str) -> str:
    if username == match.get("p1"):
        return "p1"
    if username == match.get("p2"):
        return "p2"
    return "spectator"


def build_pvp_update_payload(
    tournament: Dict[str, Any],
    match: Dict[str, Any],
    viewer_role: str,
    events: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Construye el payload del evento WebSocket `pvp_battle_update` para un observador específico."""
    p1_name = match["p1"]
    p2_name = match["p2"]
    status = match.get("status", "pending")
    year = int(tournament.get("year", 1))

    if status == "team_preview":
        tp = match.get("team_preview") or {}
        preview_payload = build_team_preview_for_viewer(
            tp.get("p1_team") or [],
            tp.get("p2_team") or [],
            viewer_role=viewer_role,
            p1_name=p1_name,
            p2_name=p2_name,
        )
        p1_ready = tp.get("p1_lead") is not None
        p2_ready = tp.get("p2_lead") is not None
        my_ready = (
            p1_ready if viewer_role == "p1"
            else (p2_ready if viewer_role == "p2" else False)
        )
        return {
            "match_id": match["match_id"],
            "year": year,
            "phase_status": "team_preview",
            "viewer_role": viewer_role,
            "p1_name": p1_name,
            "p2_name": p2_name,
            "p1_ready": p1_ready,
            "p2_ready": p2_ready,
            "my_ready": my_ready,
            "team_preview": preview_payload,
            "events": [],
        }

    battle = match.get("active_battle") or {}
    snap_dict = battle.get("snapshot") or {}
    revealed_meta = battle.get("revealed_meta") or {"p1": {}, "p2": {}}
    projected = project_battle_for_viewer(
        snapshot_dict=snap_dict,
        viewer_role=viewer_role,
        p1_name=p1_name,
        p2_name=p2_name,
        revealed_meta=revealed_meta,
        events=events if events is not None else [],
    )

    pending = battle.get("pending_actions") or {}
    p1_submitted = pending.get("p1") is not None
    p2_submitted = pending.get("p2") is not None
    raw_bstatus = battle.get("battle_status", "in_progress")

    # Traducir battle_status a la perspectiva del viewer
    if raw_bstatus == "waiting_player_switch":
        viewer_bstatus = (
            "waiting_my_switch" if viewer_role == "p1"
            else ("waiting_opp_switch" if viewer_role == "p2" else "waiting_p1_switch")
        )
    elif raw_bstatus == "waiting_ai_switch":
        viewer_bstatus = (
            "waiting_my_switch" if viewer_role == "p2"
            else ("waiting_opp_switch" if viewer_role == "p1" else "waiting_p2_switch")
        )
    elif raw_bstatus == "waiting_both_switches":
        viewer_bstatus = (
            "waiting_my_switch" if viewer_role in ("p1", "p2")
            else "waiting_both_switches"
        )
    elif raw_bstatus in ("won", "lost"):
        winner = match.get("winner") or (p1_name if raw_bstatus == "won" else p2_name)
        if viewer_role in ("p1", "p2"):
            viewer_name = p1_name if viewer_role == "p1" else p2_name
            viewer_bstatus = "won" if winner == viewer_name else "lost"
        else:
            viewer_bstatus = "completed"
    else:
        viewer_bstatus = "in_progress"

    my_action_submitted = (
        p1_submitted if viewer_role == "p1"
        else (p2_submitted if viewer_role == "p2" else False)
    )
    opp_action_submitted = (
        p2_submitted if viewer_role == "p1"
        else (p1_submitted if viewer_role == "p2" else False)
    )

    return {
        "match_id": match["match_id"],
        "year": year,
        "phase_status": status,
        "viewer_role": viewer_role,
        "p1_name": p1_name,
        "p2_name": p2_name,
        "winner": match.get("winner"),
        "finish_reason": match.get("finish_reason"),
        "battle_status": viewer_bstatus,
        "my_action_submitted": my_action_submitted,
        "opp_action_submitted": opp_action_submitted,
        "p1_submitted": p1_submitted,
        "p2_submitted": p2_submitted,
        "state": projected["state"],
        "events": projected["events"],
    }


def open_match_for_user(
    subasta_state: Dict[str, Any],
    match_id: str,
    username: str,
) -> Tuple[bool, str, Optional[Dict[str, Any]], bool]:
    """
    Abre un cruce para un participante o espectador.
    Retorna (ok, error_msg, match_dict, newly_initialized_preview).
    """
    tournament = ensure_tournament_phase(subasta_state)
    if not tournament:
        return False, "No hay torneo PvP activo.", None, False

    match = find_match(tournament, match_id)
    if not match:
        return False, "Combate no encontrado.", None, False

    mode = tournament.get("mode", "parallel")
    if mode == "sequential" and match.get("status") != "completed":
        if tournament.get("current_match_id") != match_id:
            return False, "El torneo está configurado por orden. Espera a que finalice el combate actual.", None, False

    role = get_viewer_role(match, username)
    newly_started_preview = False

    if match.get("status") == "pending":
        locked = tournament.get("locked_teams", {})
        if match["p1"] not in locked or match["p2"] not in locked:
            return False, "Ambos jugadores deben confirmar su equipo de 6 antes de iniciar este combate.", None, False

        year = int(tournament.get("year", 1))
        p1_data = subasta_state["players"][match["p1"]]
        p2_data = subasta_state["players"][match["p2"]]

        p1_team = _build_adapted_team(p1_data, locked[match["p1"]], year)
        p2_team = _build_adapted_team(p2_data, locked[match["p2"]], year)

        match["status"] = "team_preview"
        match["team_preview"] = {
            "p1_team": p1_team,
            "p2_team": p2_team,
            "p1_lead": None,
            "p2_lead": None,
        }
        if tournament.get("status") == "team_setup":
            tournament["status"] = "in_progress"
        newly_started_preview = True

    if role == "spectator":
        spectators = match.setdefault("spectators", [])
        if username not in spectators:
            spectators.append(username)

    return True, "", match, newly_started_preview


def remove_spectator(subasta_state: Dict[str, Any], match_id: str, username: str) -> None:
    tournament = subasta_state.get("tournament_phase")
    if not tournament:
        return
    match = find_match(tournament, match_id)
    if not match:
        return
    spectators = match.get("spectators")
    if isinstance(spectators, list) and username in spectators:
        spectators.remove(username)


def select_lead_for_match(
    subasta_state: Dict[str, Any],
    match_id: str,
    username: str,
    slot_index: int,
) -> Tuple[bool, str, Optional[Dict[str, Any]], bool]:
    """
    Registra el Pokémon Líder elegido en secreto durante Team Preview.
    Cuando ambos confirmaron, inicializa el BattleSnapshot del combate.
    Retorna (ok, error_msg, match, battle_started).
    """
    tournament = ensure_tournament_phase(subasta_state)
    if not tournament:
        return False, "No hay torneo PvP activo.", None, False

    match = find_match(tournament, match_id)
    if not match:
        return False, "Combate no encontrado.", None, False

    if match.get("status") != "team_preview":
        return False, "Este combate no está en fase de Team Preview.", None, False

    role = get_viewer_role(match, username)
    if role not in ("p1", "p2"):
        return False, "Solo los participantes pueden elegir Líder.", None, False

    tp = match.get("team_preview") or {}
    team_key = "p1_team" if role == "p1" else "p2_team"
    lead_key = "p1_lead" if role == "p1" else "p2_lead"
    team = tp.get(team_key) or []

    if not 0 <= int(slot_index) < len(team):
        return False, "Slot de Pokémon líder inválido.", None, False

    tp[lead_key] = int(slot_index)

    if tp.get("p1_lead") is None or tp.get("p2_lead") is None:
        return True, "", match, False

    # Ambos confirmaron su Líder: reordenar equipos y crear BattleSnapshot inicial
    def _reorder(raw_team: List[Dict[str, Any]], lead_idx: int):
        ordered = [copy.deepcopy(raw_team[lead_idx])] + [
            copy.deepcopy(p) for i, p in enumerate(raw_team) if i != lead_idx
        ]
        from backend.engine.pkmn_ai_engine.core.models import PokemonState
        states = []
        for idx, p_dict in enumerate(ordered):
            ps = PokemonState.from_dict(p_dict)
            ps.slot_index = idx
            ps.revealed = (idx == 0)
            states.append(ps)
        return states

    p1_states = _reorder(tp["p1_team"], int(tp["p1_lead"]))
    p2_states = _reorder(tp["p2_team"], int(tp["p2_lead"]))

    snapshot = BattleSnapshot(
        turn=1,
        player_active=p1_states[0],
        player_bench=p1_states[1:],
        ai_active=p2_states[0],
        ai_bench=p2_states[1:],
    )

    match["status"] = "in_progress"
    match["active_battle"] = {
        "snapshot": snapshot.to_dict(),
        "revealed_meta": {"p1": {}, "p2": {}},
        "pending_actions": {"p1": None, "p2": None},
        "battle_status": "in_progress",
        "last_events": [],
    }
    return True, "", match, True


def submit_pvp_action(
    subasta_state: Dict[str, Any],
    match_id: str,
    username: str,
    action_type: str,
    choice: str,
    mega: bool = False,
) -> Tuple[bool, str, Optional[Dict[str, Any]], Optional[List[Dict[str, Any]]], bool]:
    """
    Registra la jugada de un jugador y resuelve el turno cuando corresponda.
    Retorna (ok, error_msg, match, raw_events_if_resolved, turn_resolved).
    """
    tournament = ensure_tournament_phase(subasta_state)
    if not tournament:
        return False, "No hay torneo PvP activo.", None, None, False

    match = find_match(tournament, match_id)
    if not match:
        return False, "Combate no encontrado.", None, None, False

    if match.get("status") != "in_progress":
        return False, "El combate no está en curso.", None, None, False

    role = get_viewer_role(match, username)
    if role not in ("p1", "p2"):
        return False, "Solo los participantes pueden enviar acciones.", None, None, False

    battle = match.get("active_battle") or {}
    bstatus = battle.get("battle_status", "in_progress")
    if bstatus in ("won", "lost"):
        return False, "El combate ya ha finalizado.", None, None, False

    act_type = str(action_type or "").upper()
    if act_type not in ("MOVE", "SWITCH") or not str(choice or "").strip():
        return False, "Acción de combate inválida.", None, None, False

    snapshot = BattleSnapshot.from_dict(battle.get("snapshot") or {})
    pending = battle.setdefault("pending_actions", {"p1": None, "p2": None})
    engine = CombatEngine()

    # Validación de fase de cambio obligatorio
    if bstatus == "waiting_player_switch":
        if role != "p1" or act_type != "SWITCH":
            return False, "Se espera que el Jugador 1 elija un reemplazo.", None, None, False
        turn_res = engine.resolve_turn(
            snapshot=snapshot,
            player_action=Action(type="SWITCH", choice=str(choice), mega=False),
            ai_action=Action(type="WAIT", choice="none"),
        )
        return _commit_turn_resolution(subasta_state, tournament, match, battle, turn_res)

    if bstatus == "waiting_ai_switch":
        if role != "p2" or act_type != "SWITCH":
            return False, "Se espera que el Jugador 2 elija un reemplazo.", None, None, False
        turn_res = engine.resolve_turn(
            snapshot=snapshot,
            player_action=Action(type="WAIT", choice="none"),
            ai_action=Action(type="SWITCH", choice=str(choice), mega=False),
        )
        return _commit_turn_resolution(subasta_state, tournament, match, battle, turn_res)

    if bstatus == "waiting_both_switches":
        if act_type != "SWITCH":
            return False, "Tu Pokémon cayó: debes elegir un Pokémon de reemplazo.", None, None, False
        pending[role] = {"type": "SWITCH", "choice": str(choice), "mega": False}
    else:
        # Turno normal simultáneo
        pending[role] = {"type": act_type, "choice": str(choice), "mega": bool(mega) if act_type == "MOVE" else False}

    # ¿Ya enviaron ambos?
    if pending.get("p1") is None or pending.get("p2") is None:
        return True, "", match, None, False

    p1_raw = pending["p1"]
    p2_raw = pending["p2"]
    turn_res = engine.resolve_turn(
        snapshot=snapshot,
        player_action=Action(type=p1_raw["type"], choice=p1_raw["choice"], mega=bool(p1_raw.get("mega", False))),
        ai_action=Action(type=p2_raw["type"], choice=p2_raw["choice"], mega=bool(p2_raw.get("mega", False))),
    )
    return _commit_turn_resolution(subasta_state, tournament, match, battle, turn_res)


def _commit_turn_resolution(
    subasta_state: Dict[str, Any],
    tournament: Dict[str, Any],
    match: Dict[str, Any],
    battle: Dict[str, Any],
    turn_res: Any,
) -> Tuple[bool, str, Dict[str, Any], List[Dict[str, Any]], bool]:
    new_snap_dict = turn_res.new_snapshot.to_dict()
    battle["snapshot"] = new_snap_dict
    battle["pending_actions"] = {"p1": None, "p2": None}
    battle["battle_status"] = turn_res.battle_status
    battle["last_events"] = turn_res.events
    battle["revealed_meta"] = update_revealed_meta_from_events(
        battle.get("revealed_meta"),
        new_snap_dict,
        turn_res.events,
    )

    if turn_res.battle_status in ("won", "lost"):
        winner = match["p1"] if turn_res.battle_status == "won" else match["p2"]
        finalize_pvp_match(subasta_state, tournament, match, winner, reason="ko")

    return True, "", match, turn_res.events, True


def cancel_pvp_action(
    subasta_state: Dict[str, Any],
    match_id: str,
    username: str,
) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    tournament = ensure_tournament_phase(subasta_state)
    if not tournament:
        return False, "No hay torneo PvP activo.", None
    match = find_match(tournament, match_id)
    if not match or match.get("status") != "in_progress":
        return False, "Combate no disponible.", None
    role = get_viewer_role(match, username)
    if role not in ("p1", "p2"):
        return False, "Solo los participantes pueden cancelar su acción.", None
    battle = match.get("active_battle") or {}
    pending = battle.setdefault("pending_actions", {"p1": None, "p2": None})
    pending[role] = None
    return True, "", match


def surrender_pvp_match(
    subasta_state: Dict[str, Any],
    match_id: str,
    username: str,
) -> Tuple[bool, str, Optional[Dict[str, Any]], List[Dict[str, Any]]]:
    tournament = ensure_tournament_phase(subasta_state)
    if not tournament:
        return False, "No hay torneo PvP activo.", None, []
    match = find_match(tournament, match_id)
    if not match or match.get("status") not in ("team_preview", "in_progress"):
        return False, "El combate no está activo.", None, []
    role = get_viewer_role(match, username)
    if role not in ("p1", "p2"):
        return False, "Solo un participante puede rendirse.", None, []

    winner = match["p2"] if role == "p1" else match["p1"]
    battle = match.get("active_battle")
    if battle is not None:
        battle["battle_status"] = "won" if winner == match["p1"] else "lost"
        battle["pending_actions"] = {"p1": None, "p2": None}

    ev = [{"type": "MESSAGE", "text": f"🏳️ {username} se ha rendido. ¡{winner} gana el combate!"}]
    finalize_pvp_match(subasta_state, tournament, match, winner, reason="surrender")
    return True, "", match, ev


def admin_resolve_pvp_match(
    subasta_state: Dict[str, Any],
    match_id: str,
    winner_username: str,
) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    tournament = ensure_tournament_phase(subasta_state)
    if not tournament:
        return False, "No hay torneo PvP activo.", None
    match = find_match(tournament, match_id)
    if not match:
        return False, "Combate no encontrado.", None
    if match.get("status") == "completed":
        return False, "Este combate ya fue completado.", None
    if winner_username not in (match["p1"], match["p2"]):
        return False, "El ganador debe ser uno de los dos jugadores del cruce.", None

    battle = match.get("active_battle")
    if battle is not None:
        battle["battle_status"] = "won" if winner_username == match["p1"] else "lost"
        battle["pending_actions"] = {"p1": None, "p2": None}

    finalize_pvp_match(subasta_state, tournament, match, winner_username, reason="admin")
    return True, "", match


def _count_alive_from_snapshot(snap_dict: Dict[str, Any], is_p1: bool) -> int:
    act = snap_dict.get("player_active" if is_p1 else "ai_active")
    bench = snap_dict.get("player_bench" if is_p1 else "ai_bench") or []
    all_p = ([act] if act else []) + list(bench)
    return sum(1 for p in all_p if p and not p.get("is_fainted") and int(p.get("current_hp", 0)) > 0)


def _get_locked_pokemon_names(subasta_state: Dict[str, Any], tournament: Dict[str, Any], username: str) -> List[str]:
    owned = subasta_state.get("players", {}).get(username, {}).get("pokemon", [])
    locked_idxs = tournament.get("locked_teams", {}).get(username)
    if isinstance(locked_idxs, list) and locked_idxs:
        return [
            owned[idx].get("name")
            for idx in locked_idxs
            if 0 <= idx < len(owned) and owned[idx].get("name")
        ]
    return [p.get("name") for p in owned if p.get("name")]


def finalize_pvp_match(
    subasta_state: Dict[str, Any],
    tournament: Dict[str, Any],
    match: Dict[str, Any],
    winner_username: str,
    reason: str = "ko",
) -> None:
    """
    Aplica puntuación oficial (+3 ganador / 0 perdedor), actualiza standings,
    registra historial y dispara hooks de Órdenes V2.0 (Ira / Lujuria).
    """
    if match.get("status") == "completed":
        return

    p1 = match["p1"]
    p2 = match["p2"]
    loser_username = p2 if winner_username == p1 else p1

    p1_pts = 3 if winner_username == p1 else 0
    p2_pts = 3 if winner_username == p2 else 0

    players = subasta_state.get("players", {})
    if p1 in players:
        players[p1]["points"] = int(players[p1].get("points", 0)) + p1_pts
    if p2 in players:
        players[p2]["points"] = int(players[p2].get("points", 0)) + p2_pts

    battle = match.get("active_battle") or {}
    snap_dict = battle.get("snapshot") or {}
    if snap_dict:
        p1_alive = _count_alive_from_snapshot(snap_dict, True)
        p2_alive = _count_alive_from_snapshot(snap_dict, False)
    else:
        p1_alive = len(tournament.get("locked_teams", {}).get(p1) or []) if winner_username == p1 else 0
        p2_alive = len(tournament.get("locked_teams", {}).get(p2) or []) if winner_username == p2 else 0

    match["status"] = "completed"
    match["winner"] = winner_username
    match["loser"] = loser_username
    match["p1_points"] = p1_pts
    match["p2_points"] = p2_pts
    match["p1_alive"] = p1_alive
    match["p2_alive"] = p2_alive
    match["finish_reason"] = reason

    year = int(tournament.get("year", subasta_state.get("current_year", 1)))
    subasta_state.setdefault("match_history", []).append({
        "year": year,
        "match_id": match["match_id"],
        "player_one": p1,
        "points_one": p1_pts,
        "player_two": p2,
        "points_two": p2_pts,
        "winner": winner_username,
        "reason": reason,
    })

    subasta_state["standings"] = sorted(
        [{"username": u, "points": int(p.get("points", 0))} for u, p in players.items()],
        key=lambda x: x["points"],
        reverse=True,
    )

    # Hooks V2.0: Ira (combats_won y Espíritu de Revancha) + Lujuria (Quimera Viviente)
    w_ord = orders_engine.get_player_order_state(subasta_state, winner_username)
    if w_ord and w_ord.get("confirmed"):
        w_ord.setdefault("metrics", {})["combats_won"] = int(w_ord.get("metrics", {}).get("combats_won", 0)) + 1
        winner_team_names = _get_locked_pokemon_names(subasta_state, tournament, winner_username)
        w_ord["last_combat_won_pokemon_names"] = list(winner_team_names)

    l_ord = orders_engine.get_player_order_state(subasta_state, loser_username)
    if l_ord and l_ord.get("confirmed"):
        loser_team_names = _get_locked_pokemon_names(subasta_state, tournament, loser_username)
        l_ord["last_combat_lost_pokemon_names"] = list(loser_team_names)

    if year in (1, 2):
        for participant in (p1, p2):
            p_ord = orders_engine.get_player_order_state(subasta_state, participant)
            if p_ord and p_ord.get("order_key") == "lujuria":
                played_years = p_ord.setdefault("chimera_pvp_played_years", [])
                if year not in played_years:
                    played_years.append(year)
                failed_years = p_ord.setdefault("chimera_pvp_failed_years", [])
                chimera_name = p_ord.get("chimera_fusion_name")
                team_names = _get_locked_pokemon_names(subasta_state, tournament, participant)
                if not chimera_name or chimera_name not in team_names:
                    p_ord["chimera_pvp_failed"] = True
                    if year not in failed_years:
                        failed_years.append(year)

    orders_engine.evaluate_all_players_missions(subasta_state)

    # Avanzar siguiente cruce en modo secuencial o completar torneo
    matches = tournament.get("matches", [])
    next_pending = next((m["match_id"] for m in matches if m.get("status") != "completed"), None)
    if tournament.get("mode") == "sequential":
        tournament["current_match_id"] = next_pending

    if next_pending is None:
        tournament["status"] = "completed"


def build_client_tournament_payload(
    subasta_state: Dict[str, Any],
    username: str,
) -> Optional[Dict[str, Any]]:
    """
    Devuelve la vista pública del torneo para el usuario (sin datos privados de batallas).
    """
    tournament = ensure_tournament_phase(subasta_state)
    if not tournament:
        return None

    locked_teams = tournament.get("locked_teams", {})
    matches_out = []
    for m in tournament.get("matches", []):
        battle = m.get("active_battle") or {}
        snap = battle.get("snapshot") or {}
        matches_out.append({
            "match_id": m.get("match_id"),
            "round": m.get("round", 1),
            "p1": m.get("p1"),
            "p2": m.get("p2"),
            "status": m.get("status", "pending"),
            "winner": m.get("winner"),
            "p1_points": m.get("p1_points", 0),
            "p2_points": m.get("p2_points", 0),
            "p1_alive": m.get("p1_alive", 0),
            "p2_alive": m.get("p2_alive", 0),
            "finish_reason": m.get("finish_reason"),
            "turn": int(snap.get("turn", 1)) if snap else 1,
            "spectator_count": len(m.get("spectators") or []),
            "both_locked": (m.get("p1") in locked_teams and m.get("p2") in locked_teams),
        })

    return {
        "year": tournament.get("year", 1),
        "mode": tournament.get("mode", "parallel"),
        "status": tournament.get("status", "team_setup"),
        "current_match_id": tournament.get("current_match_id"),
        "locked_players": list(locked_teams.keys()),
        "my_locked_team_indices": list(locked_teams.get(username) or []),
        "is_my_team_locked": username in locked_teams,
        "matches": matches_out,
    }
