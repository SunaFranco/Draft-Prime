"""
backend/engine/pkmn_ai_engine/core/pvp_projector.py
Proyección de estado PvP con perspectiva por jugador y Fog of War (Anti-Spoilers).
Garantiza que ningún jugador ni espectador reciba movesets, stats, naturalezas,
habilidades/ítems ocultos ni Pokémon de banca no revelados del rival.
"""

import copy
from typing import Any, Dict, List, Optional


def _hp_to_percent_int(current_hp: int, max_hp: int) -> int:
    if current_hp <= 0 or max_hp <= 0:
        return 0
    pct = round((current_hp / max_hp) * 100)
    return max(1, min(100, pct))


def _register_reveal(
    revealed_meta: dict,
    side_key: str,
    poke_id: str,
    ability: bool = False,
    item: bool = False,
    move_name: Optional[str] = None,
) -> None:
    if not poke_id:
        return
    side_map = revealed_meta.setdefault(side_key, {})
    entry = side_map.setdefault(str(poke_id), {"ability": False, "item": False, "moves": []})
    entry.setdefault("moves", [])
    if ability:
        entry["ability"] = True
    if item:
        entry["item"] = True
    if move_name:
        clean_move = str(move_name).strip()
        if clean_move and clean_move not in entry["moves"]:
            entry["moves"].append(clean_move)


def _find_poke_id_by_species(snapshot_dict: dict, side: str, species: str) -> Optional[str]:
    if not species:
        return None
    active_key = "player_active" if side == "player" else "ai_active"
    bench_key = "player_bench" if side == "player" else "ai_bench"
    candidates = []
    if snapshot_dict.get(active_key):
        candidates.append(snapshot_dict[active_key])
    candidates.extend(snapshot_dict.get(bench_key) or [])
    sp_low = str(species).strip().lower()
    for p in candidates:
        if str(p.get("species") or "").strip().lower() == sp_low:
            return str(p.get("id") or "")
    return None


def update_revealed_meta_from_events(
    revealed_meta: Optional[Dict[str, Any]],
    snapshot_dict: Dict[str, Any],
    events: Optional[List[Dict[str, Any]]],
) -> Dict[str, Any]:
    """
    Actualiza el registro de habilidades e ítems revelados públicamente
    a partir de los eventos generados en el turno.
    """
    meta = copy.deepcopy(revealed_meta) if isinstance(revealed_meta, dict) else {"p1": {}, "p2": {}}
    meta.setdefault("p1", {})
    meta.setdefault("p2", {})

    # Si ya megaevolucionó, su Mega Piedra y habilidad Mega son públicas
    for side_key, act_key, bench_key in (
        ("p1", "player_active", "player_bench"),
        ("p2", "ai_active", "ai_bench"),
    ):
        all_pokes = []
        if snapshot_dict.get(act_key):
            all_pokes.append(snapshot_dict[act_key])
        all_pokes.extend(snapshot_dict.get(bench_key) or [])
        for p in all_pokes:
            pid = str(p.get("id") or "")
            if p.get("is_mega"):
                _register_reveal(meta, side_key, pid, ability=True, item=True)
            vols = p.get("volatiles") or {}
            if vols.get("choice_lock"):
                _register_reveal(meta, side_key, pid, item=True, move_name=vols.get("choice_lock"))
            if vols.get("encore_move"):
                _register_reveal(meta, side_key, pid, move_name=vols.get("encore_move"))

    for ev in events or []:
        ev_type = ev.get("type")
        ev_side = ev.get("side")
        if ev_side not in ("player", "ai"):
            continue
        side_key = "p1" if ev_side == "player" else "p2"
        poke_name = ev.get("pokemon") or ""
        poke_id = _find_poke_id_by_species(snapshot_dict, ev_side, poke_name)
        if not poke_id:
            continue

        if ev_type == "MOVE":
            mv = ev.get("move") or ev.get("move_name") or ""
            if mv:
                _register_reveal(meta, side_key, poke_id, move_name=mv)
        elif ev_type == "ABILITY":
            _register_reveal(meta, side_key, poke_id, ability=True)
        elif ev_type == "ITEM":
            _register_reveal(meta, side_key, poke_id, item=True)
        elif ev_type == "MEGA_EVOLVE":
            _register_reveal(meta, side_key, poke_id, ability=True, item=True)
        else:
            txt = str(ev.get("text") or "").lower()
            if any(k in txt for k in ("restos", "lodo negro", "vidasfera", "casco dentado", "banda focus", "globo helio", "baya")):
                _register_reveal(meta, side_key, poke_id, item=True)
            if any(k in txt for k in ("robustez", "absorbe", "absor.", "intimidación", "piel tosca", "punta acero", "levitación", "compensación", "disfraz")):
                _register_reveal(meta, side_key, poke_id, ability=True)

    return meta


def sanitize_pokemon_for_public(
    poke: Dict[str, Any],
    revealed_entry: Optional[Dict[str, bool]] = None,
    is_active: bool = False,
) -> Dict[str, Any]:
    """
    Aplica Fog of War a un Pokémon rival (o a ambos lados para un espectador).
    - Si está en banca y nunca salió al campo: placeholder minimalista ('???').
    - Si está activo o ya fue revelado: oculta moves, stats, naturaleza e info privada.
    """
    is_fainted = bool(poke.get("is_fainted") or int(poke.get("current_hp", 0)) <= 0)
    is_revealed = bool(is_active or poke.get("revealed") or is_fainted)
    slot_idx = int(poke.get("slot_index", 0))

    rev_entry = revealed_entry or {}
    revealed_moves = list(rev_entry.get("moves") or [])

    if not is_revealed:
        # El Team Preview ya muestra las 6 especies rivales, así que exponemos identidad pública
        # (especie, tipos, nivel, sprite) manteniendo ocultos stats, naturaleza, ítem, habilidad y moveset.
        return {
            "id": poke.get("id") or f"hidden-{slot_idx}",
            "species": poke.get("species") or "???",
            "types": list(poke.get("types") or []),
            "level": int(poke.get("level", 50)),
            "current_hp": 100,
            "max_hp": 100,
            "hp_percent": 1.0,
            "stats": {},
            "base_stats": copy.deepcopy(poke.get("base_stats")),
            "nature": None,
            "boosts": {"atk": 0, "def": 0, "spa": 0, "spd": 0, "spe": 0, "accuracy": 0, "evasion": 0},
            "status": None,
            "volatiles": {},
            "substitute_hp": 0,
            "item": None,
            "item_es": "",
            "item_desc": "",
            "ability": None,
            "ability_es": "",
            "ability_desc": "",
            "possible_abilities": copy.deepcopy(poke.get("possible_abilities") or []),
            "moves": [],
            "revealed_moves": revealed_moves,
            "is_fainted": False,
            "is_mega": False,
            "can_mega": False,
            "mega_stone": None,
            "image_url": poke.get("image_url"),
            "revealed": True,
            "slot_index": slot_idx,
            "is_sanitized": True,
        }

    hp_pct_int = _hp_to_percent_int(int(poke.get("current_hp", 0)), int(poke.get("max_hp", 100)))
    show_ability = bool(rev_entry.get("ability") or poke.get("is_mega"))
    show_item = bool(rev_entry.get("item") or poke.get("is_mega"))

    return {
        "id": poke.get("id"),
        "species": poke.get("species"),
        "types": list(poke.get("types") or []),
        "level": int(poke.get("level", 50)),
        "current_hp": hp_pct_int,
        "max_hp": 100,
        "hp_percent": round(hp_pct_int / 100.0, 3),
        "stats": {},
        "base_stats": copy.deepcopy(poke.get("base_stats")),
        "nature": None,
        "weight_kg": poke.get("weight_kg", 50.0),
        "boosts": copy.deepcopy(poke.get("boosts") or {}),
        "status": poke.get("status"),
        "volatiles": {
            k: v for k, v in (poke.get("volatiles") or {}).items()
            if k in ("confusion", "leech_seed", "taunt", "curse", "partially_trapped", "substitute", "focus_energy", "encore_move", "yawn")
        },
        "substitute_hp": 1 if int(poke.get("substitute_hp", 0)) > 0 else 0,
        "item": poke.get("item") if show_item else None,
        "item_es": poke.get("item_es", "") if show_item else "",
        "item_desc": poke.get("item_desc", "") if show_item else "",
        "ability": poke.get("ability") if show_ability else None,
        "ability_es": poke.get("ability_es", "") if show_ability else "",
        "ability_desc": poke.get("ability_desc", "") if show_ability else "",
        "possible_abilities": copy.deepcopy(poke.get("possible_abilities") or []),
        "moves": [],
        "revealed_moves": revealed_moves,
        "is_fainted": is_fainted,
        "is_mega": bool(poke.get("is_mega", False)),
        "can_mega": False,
        "mega_stone": None,
        "image_url": poke.get("image_url"),
        "revealed": True,
        "slot_index": slot_idx,
        "is_sanitized": True,
    }


def _rewrite_switch_text(ev: Dict[str, Any], viewer_role: str, p1_name: str, p2_name: str, internal_side: str) -> str:
    poke_name = ev.get("pokemon") or "Pokémon"
    if viewer_role == "p1":
        return f"¡Adelante, {poke_name}!" if internal_side == "player" else f"¡{p2_name} envió a {poke_name}!"
    if viewer_role == "p2":
        return f"¡Adelante, {poke_name}!" if internal_side == "ai" else f"¡{p1_name} envió a {poke_name}!"
    trainer = p1_name if internal_side == "player" else p2_name
    return f"¡{trainer} envió a {poke_name}!"


def _rewrite_mega_text(ev: Dict[str, Any], viewer_role: str, p1_name: str, p2_name: str, internal_side: str) -> str:
    poke_name = ev.get("pokemon") or "Pokémon"
    if viewer_role == "p1" and internal_side == "player":
        return f"¡La Mega Piedra de {poke_name} reacciona! ¡Ha Megaevolucionado!"
    if viewer_role == "p2" and internal_side == "ai":
        return f"¡La Mega Piedra de {poke_name} reacciona! ¡Ha Megaevolucionado!"
    trainer = p1_name if internal_side == "player" else p2_name
    return f"¡La Mega Piedra de {poke_name} ({trainer}) reacciona! ¡Ha Megaevolucionado!"


def project_battle_for_viewer(
    snapshot_dict: Dict[str, Any],
    viewer_role: str,
    p1_name: str,
    p2_name: str,
    revealed_meta: Optional[Dict[str, Any]] = None,
    events: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Proyecta una batalla PvP según la perspectiva del observador:
      - viewer_role == 'p1': P1 ve su equipo completo abajo y al de P2 sanitizado arriba.
      - viewer_role == 'p2': P2 ve su equipo completo abajo (invertido a player_*) y al de P1 sanitizado arriba.
      - viewer_role == 'spectator': Ve a P1 abajo y P2 arriba, ambos completamente sanitizados (sin moves/stats/banca oculta).
    """
    meta = revealed_meta or {"p1": {}, "p2": {}}
    p1_meta = meta.get("p1") or {}
    p2_meta = meta.get("p2") or {}

    p1_active_raw = copy.deepcopy(snapshot_dict.get("player_active"))
    p1_bench_raw = copy.deepcopy(snapshot_dict.get("player_bench") or [])
    p2_active_raw = copy.deepcopy(snapshot_dict.get("ai_active"))
    p2_bench_raw = copy.deepcopy(snapshot_dict.get("ai_bench") or [])

    def _sanitize_side(active_raw, bench_raw, side_meta):
        s_active = (
            sanitize_pokemon_for_public(active_raw, side_meta.get(str(active_raw.get("id") or "")), is_active=True)
            if active_raw else None
        )
        s_bench = [
            sanitize_pokemon_for_public(p, side_meta.get(str(p.get("id") or "")), is_active=False)
            for p in bench_raw
        ]
        return s_active, s_bench

    if viewer_role == "p1":
        out_p_active, out_p_bench = p1_active_raw, p1_bench_raw
        out_ai_active, out_ai_bench = _sanitize_side(p2_active_raw, p2_bench_raw, p2_meta)
        out_p_side = copy.deepcopy(snapshot_dict.get("player_side") or {})
        out_ai_side = copy.deepcopy(snapshot_dict.get("ai_side") or {})
        out_p_mega = bool(snapshot_dict.get("player_mega_used", False))
        out_ai_mega = bool(snapshot_dict.get("ai_mega_used", False))
        bottom_label, top_label = p1_name, p2_name
    elif viewer_role == "p2":
        out_p_active, out_p_bench = p2_active_raw, p2_bench_raw
        out_ai_active, out_ai_bench = _sanitize_side(p1_active_raw, p1_bench_raw, p1_meta)
        out_p_side = copy.deepcopy(snapshot_dict.get("ai_side") or {})
        out_ai_side = copy.deepcopy(snapshot_dict.get("player_side") or {})
        out_p_mega = bool(snapshot_dict.get("ai_mega_used", False))
        out_ai_mega = bool(snapshot_dict.get("player_mega_used", False))
        bottom_label, top_label = p2_name, p1_name
    else:  # spectator
        out_p_active, out_p_bench = _sanitize_side(p1_active_raw, p1_bench_raw, p1_meta)
        out_ai_active, out_ai_bench = _sanitize_side(p2_active_raw, p2_bench_raw, p2_meta)
        out_p_side = copy.deepcopy(snapshot_dict.get("player_side") or {})
        out_ai_side = copy.deepcopy(snapshot_dict.get("ai_side") or {})
        out_p_mega = bool(snapshot_dict.get("player_mega_used", False))
        out_ai_mega = bool(snapshot_dict.get("ai_mega_used", False))
        bottom_label, top_label = p1_name, p2_name

    projected_state = {
        "turn": int(snapshot_dict.get("turn", 1)),
        "weather": snapshot_dict.get("weather"),
        "weather_turns": int(snapshot_dict.get("weather_turns", 0)),
        "terrain": snapshot_dict.get("terrain"),
        "terrain_turns": int(snapshot_dict.get("terrain_turns", 0)),
        "trick_room_turns": int(snapshot_dict.get("trick_room_turns", 0)),
        "player_active": out_p_active,
        "player_bench": out_p_bench,
        "ai_active": out_ai_active,
        "ai_bench": out_ai_bench,
        "player_side": out_p_side,
        "ai_side": out_ai_side,
        "player_mega_used": out_p_mega,
        "ai_mega_used": out_ai_mega,
        "viewer_role": viewer_role,
        "p1_name": p1_name,
        "p2_name": p2_name,
        "bottom_label": bottom_label,
        "top_label": top_label,
    }

    projected_events: List[Dict[str, Any]] = []
    for raw_ev in events or []:
        ev = copy.deepcopy(raw_ev)
        internal_side = ev.get("side")

        # Determinar el side en perspectiva del viewer y si ese lado es oculto
        if viewer_role == "p2":
            if internal_side == "player":
                ev["side"] = "ai"
            elif internal_side == "ai":
                ev["side"] = "player"
            if ev.get("type") == "CLEAR_BOOST" and internal_side == "both":
                p_b = ev.get("player_boosts")
                a_b = ev.get("ai_boosts")
                ev["player_boosts"] = a_b
                ev["ai_boosts"] = p_b

        view_side = ev.get("side")
        is_hidden_side = (
            viewer_role == "spectator"
            or (viewer_role in ("p1", "p2") and view_side == "ai")
        )

        # Ajustar textos de SWITCH / MEGA para claridad de perspectiva
        if internal_side in ("player", "ai"):
            if ev.get("type") == "SWITCH":
                ev["text"] = _rewrite_switch_text(ev, viewer_role, p1_name, p2_name, internal_side)
            elif ev.get("type") == "MEGA_EVOLVE":
                ev["text"] = _rewrite_mega_text(ev, viewer_role, p1_name, p2_name, internal_side)

        # Sanitizar pokemon_state dentro de eventos SWITCH / MEGA_EVOLVE si el lado es oculto
        if ev.get("type") in ("SWITCH", "MEGA_EVOLVE") and isinstance(ev.get("pokemon_state"), dict) and is_hidden_side:
            side_meta = p1_meta if internal_side == "player" else p2_meta
            pid = str(ev["pokemon_state"].get("id") or "")
            ev["pokemon_state"] = sanitize_pokemon_for_public(
                ev["pokemon_state"],
                side_meta.get(pid),
                is_active=True,
            )

        # Normalizar HP en eventos de daño/curación para lados ocultos (solo porcentaje)
        if (
            is_hidden_side
            and ev.get("remaining_hp") is not None
            and ev.get("max_hp") is not None
        ):
            pct_int = _hp_to_percent_int(int(ev["remaining_hp"]), int(ev["max_hp"]))
            ev["remaining_hp"] = pct_int
            ev["max_hp"] = 100
            ev["hp_percent"] = round(pct_int / 100.0, 3)
            ev.pop("damage", None)
            ev.pop("heal_amount", None)

        projected_events.append(ev)

    return {
        "state": projected_state,
        "events": projected_events,
    }


def build_team_preview_for_viewer(
    p1_team_states: List[Dict[str, Any]],
    p2_team_states: List[Dict[str, Any]],
    viewer_role: str,
    p1_name: str,
    p2_name: str,
) -> Dict[str, Any]:
    """
    Construye el payload de Team Preview abierto:
    - Ambos ven las 6 especies (sprite, nombre, nivel) del rival, sin moves/stats/objetos.
    - Cada jugador ve sus propios 6 Pokémon completos para elegir su Líder.
    - Los espectadores ven las 6 especies de ambos lados sin detalles privados.
    """
    def _public_preview_card(p: Dict[str, Any], idx: int) -> Dict[str, Any]:
        return {
            "slot_index": idx,
            "species": p.get("species"),
            "level": int(p.get("level", 50)),
            "image_url": p.get("image_url"),
        }

    def _own_preview_card(p: Dict[str, Any], idx: int) -> Dict[str, Any]:
        return {
            "slot_index": idx,
            "id": p.get("id"),
            "species": p.get("species"),
            "types": list(p.get("types") or []),
            "level": int(p.get("level", 50)),
            "image_url": p.get("image_url"),
            "ability": p.get("ability"),
            "ability_es": p.get("ability_es", ""),
            "item": p.get("item"),
            "item_es": p.get("item_es", ""),
            "moves": [
                {
                    "id": m.get("id"),
                    "name": m.get("name"),
                    "name_es": m.get("name_es", ""),
                    "type": m.get("type"),
                }
                for m in (p.get("moves") or [])
            ],
        }

    if viewer_role == "p1":
        own_team = [_own_preview_card(p, i) for i, p in enumerate(p1_team_states)]
        opp_team = [_public_preview_card(p, i) for i, p in enumerate(p2_team_states)]
        bottom_label, top_label = p1_name, p2_name
    elif viewer_role == "p2":
        own_team = [_own_preview_card(p, i) for i, p in enumerate(p2_team_states)]
        opp_team = [_public_preview_card(p, i) for i, p in enumerate(p1_team_states)]
        bottom_label, top_label = p2_name, p1_name
    else:
        own_team = [_public_preview_card(p, i) for i, p in enumerate(p1_team_states)]
        opp_team = [_public_preview_card(p, i) for i, p in enumerate(p2_team_states)]
        bottom_label, top_label = p1_name, p2_name

    return {
        "viewer_role": viewer_role,
        "p1_name": p1_name,
        "p2_name": p2_name,
        "bottom_label": bottom_label,
        "top_label": top_label,
        "own_team": own_team,
        "opponent_team": opp_team,
    }
