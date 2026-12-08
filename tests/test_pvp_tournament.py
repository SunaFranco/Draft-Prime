"""
tests/test_pvp_tournament.py
Tests unitarios e integración para el Torneo PvP nativo en Subasta Pokémon:
- Generación de fixture Round-Robin (paralelo y secuencial)
- Proyección de perspectiva (P1, P2) y Fog of War (Espectador y rival)
- Doble faint-switch simultáneo (waiting_both_switches)
- Flujo completo WebSocket: lock team -> open match -> team preview -> turnos -> victoria +3 pts -> hooks Ira/Lujuria
- Modo secuencial: bloqueo de cruces fuera de turno, avance automático y cierre de espectador
"""

import unittest
from unittest.mock import patch

from backend.engine.pkmn_ai_engine import (
    Action,
    BattleSnapshot,
    CombatEngine,
    MoveState,
    PokemonState,
    StatBlock,
    build_team_preview_for_viewer,
    project_battle_for_viewer,
)
from backend.engine.pkmn_ai_engine.core.pvp_projector import update_revealed_meta_from_events
from backend.modes.subasta_pokemon import orders_engine, pvp_tournament
from backend.modes.subasta_pokemon.handler import SubastaPokemonMode


class DummyManager:
    def __init__(self):
        self.sent_personal = []
        self.sent_to_user = []
        self.broadcasts = []

    async def send_personal(self, websocket, data):
        self.sent_personal.append((websocket, data))

    async def send_personal_to_user(self, session_id, username, data):
        self.sent_to_user.append((username, data))

    async def broadcast(self, session_id, data):
        self.broadcasts.append((session_id, data))


def _make_draft_poke(name: str, poke_id: int, ptype: str = "Fire", move: str = "Flamethrower", level: int = 20):
    return {
        "id": poke_id,
        "name": name,
        "types": [ptype],
        "primary_type": ptype,
        "abilities": ["Blaze", "Solar Power"],
        "ability_slots": [1, 3],
        "ability": "Blaze",
        "nature": "Modest",
        "level": level,
        "stats": {"hp": 80, "attack": 80, "defense": 80, "special-attack": 110, "special-defense": 80, "speed": 100},
        "selected_moves": [move],
        "moves": [move],
        "item": "Life Orb",
        "image_url": f"https://example.com/{poke_id}.png",
    }


class TestPvpProjectorAndDoubleSwitch(unittest.TestCase):
    def test_projector_fog_of_war_for_p1_p2_and_spectator(self):
        p1_act = PokemonState(
            id="p1-char", species="Charizard", types=("Fire", "Flying"), level=50,
            current_hp=120, max_hp=160, stats=StatBlock(hp=160, atk=90, def_=85, spa=130, spd=95, spe=120),
            nature="Timid", ability="Solar Power", item="Choice Specs",
            moves=[MoveState(id="flamethrower", name="Flamethrower", type="Fire", category="special", base_power=90)],
            revealed=True, slot_index=0,
        )
        p1_bench = PokemonState(
            id="p1-blas", species="Blastoise", types=("Water",), level=50,
            current_hp=150, max_hp=150, stats=StatBlock(hp=150, atk=80, def_=110, spa=100, spd=115, spe=85),
            nature="Bold", ability="Torrent", item="Leftovers",
            moves=[MoveState(id="scald", name="Scald", type="Water", category="special", base_power=80)],
            revealed=False, slot_index=1,
        )
        p2_act = PokemonState(
            id="p2-venu", species="Venusaur", types=("Grass", "Poison"), level=50,
            current_hp=75, max_hp=150, stats=StatBlock(hp=150, atk=85, def_=95, spa=115, spd=110, spe=90),
            base_stats=StatBlock(hp=80, atk=82, def_=83, spa=100, spd=100, spe=80),
            nature="Calm", ability="Chlorophyll", item="Black Sludge",
            possible_abilities=[
                {"name": "Overgrow", "name_es": "Espesura", "slot": 1, "is_hidden": False},
                {"name": "Chlorophyll", "name_es": "Clorofila", "slot": 3, "is_hidden": True},
            ],
            moves=[MoveState(id="giga-drain", name="Giga Drain", type="Grass", category="special", base_power=75)],
            revealed=True, slot_index=0,
        )
        p2_bench = PokemonState(
            id="p2-garch", species="Garchomp", types=("Dragon", "Ground"), level=50,
            current_hp=180, max_hp=180, stats=StatBlock(hp=180, atk=150, def_=105, spa=90, spd=95, spe=125),
            nature="Jolly", ability="Rough Skin", item="Rocky Helmet",
            moves=[MoveState(id="earthquake", name="Earthquake", type="Ground", category="physical", base_power=100)],
            revealed=False, slot_index=1,
        )
        snap = BattleSnapshot(
            turn=3,
            player_active=p1_act, player_bench=[p1_bench],
            ai_active=p2_act, ai_bench=[p2_bench],
        ).to_dict()

        events = [
            {"type": "DAMAGE", "side": "ai", "pokemon": "Venusaur", "damage": 75, "remaining_hp": 75, "max_hp": 150, "text": "¡Venusaur perdió PS!"},
            {"type": "SWITCH", "side": "player", "pokemon": "Blastoise", "pokemon_state": p1_bench.to_dict(), "text": "¡Adelante, Blastoise!"},
        ]

        # 1. Vista P1: ve todo su equipo; rival activo sin moves/stats/item/ability oculta; banca rival oculta
        proj_p1 = project_battle_for_viewer(snap, "p1", "Ash", "Gary", revealed_meta={"p1": {}, "p2": {}}, events=events)
        st_p1 = proj_p1["state"]
        self.assertEqual(st_p1["player_active"]["species"], "Charizard")
        self.assertEqual(len(st_p1["player_active"]["moves"]), 1)
        self.assertEqual(st_p1["player_active"]["item"], "Choice Specs")
        self.assertEqual(st_p1["ai_active"]["species"], "Venusaur")
        self.assertEqual(st_p1["ai_active"]["moves"], [])
        self.assertEqual(st_p1["ai_active"]["stats"], {})
        self.assertIsNone(st_p1["ai_active"]["ability"])
        self.assertIsNone(st_p1["ai_active"]["item"])
        # Fog of War conserva stats base y posibles habilidades públicas de la especie
        self.assertEqual(st_p1["ai_active"]["base_stats"]["spa"], 100)
        self.assertEqual(len(st_p1["ai_active"]["possible_abilities"]), 2)
        self.assertTrue(st_p1["ai_active"]["possible_abilities"][1]["is_hidden"])
        # Banca muestra la especie pública (ya visible desde Team Preview), pero mantiene ocultos moves/stats/item/ability
        self.assertEqual(st_p1["ai_bench"][0]["species"], "Garchomp")
        self.assertEqual(st_p1["ai_bench"][0]["moves"], [])
        self.assertEqual(st_p1["ai_bench"][0]["stats"], {})
        self.assertIsNone(st_p1["ai_bench"][0]["ability"])
        self.assertIsNone(st_p1["ai_bench"][0]["item"])
        self.assertEqual(st_p1["ai_active"]["current_hp"], 50)
        self.assertEqual(st_p1["ai_active"]["max_hp"], 100)
        self.assertNotIn("damage", proj_p1["events"][0])
        self.assertEqual(proj_p1["events"][0]["remaining_hp"], 50)

        # 1b. Ataques revelados en combate aparecen en revealed_moves sin filtrar moveset oculto
        move_events = [{"type": "MOVE", "side": "ai", "pokemon": "Venusaur", "move": "Giga Drain"}]
        meta_after_move = update_revealed_meta_from_events({"p1": {}, "p2": {}}, snap, move_events)
        proj_p1_after = project_battle_for_viewer(snap, "p1", "Ash", "Gary", revealed_meta=meta_after_move, events=[])
        self.assertEqual(proj_p1_after["state"]["ai_active"]["revealed_moves"], ["Giga Drain"])
        self.assertEqual(proj_p1_after["state"]["ai_active"]["moves"], [])

        # 2. Vista P2: lados invertidos (Venusaur abajo con datos completos, Charizard arriba sanitizado)
        proj_p2 = project_battle_for_viewer(snap, "p2", "Ash", "Gary", revealed_meta={"p1": {}, "p2": {}}, events=events)
        st_p2 = proj_p2["state"]
        self.assertEqual(st_p2["player_active"]["species"], "Venusaur")
        self.assertEqual(st_p2["player_active"]["item"], "Black Sludge")
        self.assertEqual(len(st_p2["player_active"]["moves"]), 1)
        self.assertEqual(st_p2["ai_active"]["species"], "Charizard")
        self.assertEqual(st_p2["ai_active"]["moves"], [])
        self.assertEqual(st_p2["ai_active"]["stats"], {})
        self.assertEqual(st_p2["ai_bench"][0]["species"], "Blastoise")
        self.assertEqual(st_p2["ai_bench"][0]["moves"], [])
        # Evento SWITCH de P1 (Ash) debe llegar como side="ai" y sanitizado para Gary
        sw_ev_p2 = proj_p2["events"][1]
        self.assertEqual(sw_ev_p2["side"], "ai")
        self.assertEqual(sw_ev_p2["pokemon_state"]["moves"], [])
        self.assertEqual(sw_ev_p2["pokemon_state"]["stats"], {})
        self.assertIn("Ash", sw_ev_p2["text"])

        # 3. Vista Espectador: AMBOS lados sanitizados (especies visibles, sin moves/stats/items/habilidades ocultas)
        proj_sp = project_battle_for_viewer(snap, "spectator", "Ash", "Gary", revealed_meta={"p1": {}, "p2": {}}, events=events)
        st_sp = proj_sp["state"]
        self.assertEqual(st_sp["player_active"]["moves"], [])
        self.assertEqual(st_sp["player_active"]["stats"], {})
        self.assertIsNone(st_sp["player_active"]["item"])
        self.assertEqual(st_sp["ai_active"]["moves"], [])
        self.assertEqual(st_sp["ai_active"]["stats"], {})
        self.assertEqual(st_sp["player_bench"][0]["species"], "Blastoise")
        self.assertEqual(st_sp["ai_bench"][0]["species"], "Garchomp")
        self.assertEqual(st_sp["player_bench"][0]["moves"], [])
        self.assertEqual(st_sp["ai_bench"][0]["moves"], [])
        self.assertEqual(proj_sp["events"][1]["pokemon_state"]["moves"], [])

    def test_double_faint_switch_both_sides(self):
        p1_a = PokemonState(
            id="p1-a", species="Electrode", types=("Electric",), level=50,
            current_hp=100, max_hp=100, stats=StatBlock(hp=100, atk=120, def_=70, spa=80, spd=80, spe=150),
            moves=[MoveState(id="explosion", name="Explosion", type="Normal", category="physical", base_power=250, self_faint=True)],
            revealed=True, slot_index=0,
        )
        p1_b = PokemonState(
            id="p1-b", species="Pikachu", types=("Electric",), level=50,
            current_hp=100, max_hp=100, stats=StatBlock(hp=100, atk=80, def_=60, spa=80, spd=70, spe=110),
            moves=[MoveState(id="thunderbolt", name="Thunderbolt", type="Electric", category="special", base_power=90)],
            slot_index=1,
        )
        p2_a = PokemonState(
            id="p2-a", species="Gengar", types=("Ghost", "Poison"), level=50,
            current_hp=10, max_hp=120, stats=StatBlock(hp=120, atk=70, def_=70, spa=130, spd=80, spe=130),
            moves=[MoveState(id="shadow-ball", name="Shadow Ball", type="Ghost", category="special", base_power=80)],
            revealed=True, slot_index=0,
        )
        p2_b = PokemonState(
            id="p2-b", species="Alakazam", types=("Psychic",), level=50,
            current_hp=110, max_hp=110, stats=StatBlock(hp=110, atk=60, def_=65, spa=140, spd=95, spe=135),
            moves=[MoveState(id="psychic", name="Psychic", type="Psychic", category="special", base_power=90)],
            slot_index=1,
        )
        # Usar movimiento que debilita a ambos por daño mutuo (Gengar ataca primero y deja a Electrode a 1 HP, o viceversa):
        # Aquí simulamos directamente que ambos quedaron debilitados tras el turno y resolvemos waiting_both_switches
        p1_a.is_fainted = True
        p1_a.current_hp = 0
        p2_a.is_fainted = True
        p2_a.current_hp = 0
        snap = BattleSnapshot(turn=2, player_active=p1_a, player_bench=[p1_b], ai_active=p2_a, ai_bench=[p2_b])

        engine = CombatEngine()
        self.assertEqual(engine._check_battle_status(snap), "waiting_both_switches")

        res = engine.resolve_turn(
            snap,
            Action(type="SWITCH", choice="p1-b"),
            Action(type="SWITCH", choice="p2-b"),
        )
        self.assertEqual(res.battle_status, "in_progress")
        self.assertEqual(res.new_snapshot.player_active.species, "Pikachu")
        self.assertEqual(res.new_snapshot.ai_active.species, "Alakazam")


class TestPvpTournamentFlow(unittest.IsolatedAsyncioTestCase):
    def _make_session(self, players=("Ash", "Gary", "Misty"), combat_schedule_mode="parallel"):
        mode = SubastaPokemonMode()
        session = {
            "id": "sess_pvp_test",
            "host": players[0],
            "mode": "subasta_pokemon",
            "players": [{"username": u, "connected": True, "is_admin": (u == players[0])} for u in players],
            "mode_config": {
                "starting_money": 1000000,
                "combat_schedule_mode": combat_schedule_mode,
                "year_pools": {
                    1: {"normal": 2, "mega": 0, "legendary": 0},
                    2: {"normal": 1, "mega": 1, "legendary": 0},
                    3: {"normal": 1, "mega": 0, "legendary": 1},
                },
                "year_event_counts": {
                    1: {"positive": 0, "neutral": 0, "negative": 0},
                    2: {"positive": 0, "neutral": 0, "negative": 0},
                    3: {"positive": 0, "neutral": 0, "legendary": 0},
                },
            },
        }
        # Construir config válida y arrancar
        session["mode_config"] = mode.validate_config({
            "starting_money": 1000000,
            "combat_schedule_mode": combat_schedule_mode,
            "year_pools": {
                1: {"normal": 2, "mega": 0, "legendary": 0},
                2: {"normal": 1, "mega": 1, "legendary": 0},
                3: {"normal": 1, "mega": 0, "legendary": 1},
            },
            "year_event_counts": {
                1: {"positive": 0, "neutral": 0, "negative": 0},
                2: {"positive": 0, "neutral": 0, "negative": 0},
                3: {"positive": 0, "neutral": 0, "negative": 0},
            },
        })
        mode.start_game(session)
        subasta = session["subasta"]
        subasta["current_stage"] = 4
        subasta["current_year"] = 1
        for u in players:
            subasta["players"][u]["pokemon"] = [
                _make_draft_poke("Charizard", 6, "Fire", "Flamethrower", 20),
                _make_draft_poke("Blastoise", 9, "Water", "Scald", 20),
                _make_draft_poke("Venusaur", 3, "Grass", "Giga Drain", 20),
            ]
        pvp_tournament.init_tournament_phase(subasta)
        return mode, session

    @patch("backend.modes.subasta_pokemon.handler.save_game_session")
    async def test_parallel_pvp_full_match_team_preview_turns_and_order_hooks(self, _mock_save):
        mode, session = self._make_session(("Ash", "Gary", "Misty"), combat_schedule_mode="parallel")
        subasta = session["subasta"]
        manager = DummyManager()

        # Configurar orden de Ira para Ash y Lujuria para Gary (sin quimera -> debe fallar hook)
        ash_ord = orders_engine.get_player_order_state(subasta, "Ash")
        ash_ord["order_key"] = "ira"
        ash_ord["confirmed"] = True
        gary_ord = orders_engine.get_player_order_state(subasta, "Gary")
        gary_ord["order_key"] = "lujuria"
        gary_ord["confirmed"] = True
        gary_ord["chimera_fusion_name"] = "CharizardX"

        # 3 jugadores -> 3 cruces en Round-Robin
        self.assertEqual(len(subasta["tournament_phase"]["matches"]), 3)

        # Ash y Gary fijan su equipo (3 Pokémon)
        for u in ("Ash", "Gary"):
            await mode.handle_action(session, u, "subasta_lock_pvp_team", {"pokemon_indices": [0, 1, 2]}, f"ws-{u}", manager)

        # Encontrar el cruce Ash vs Gary
        match = next(m for m in subasta["tournament_phase"]["matches"] if {m["p1"], m["p2"]} == {"Ash", "Gary"})
        mid = match["match_id"]

        # Verificar que get_player_sync_state nunca filtra active_battle ni team_preview
        sync_misty = mode.get_player_sync_state(session, "Misty")
        self.assertNotIn("active_battle", sync_misty["tournament_phase"]["matches"][0])
        self.assertNotIn("team_preview", sync_misty["tournament_phase"]["matches"][0])

        # Ambos abren el cruce -> Team Preview
        await mode.handle_action(session, "Ash", "subasta_pvp_open_match", {"match_id": mid}, "ws-Ash", manager)
        await mode.handle_action(session, "Gary", "subasta_pvp_open_match", {"match_id": mid}, "ws-Gary", manager)
        # Misty entra como espectadora
        await mode.handle_action(session, "Misty", "subasta_pvp_open_match", {"match_id": mid}, "ws-Misty", manager)

        self.assertEqual(match["status"], "team_preview")
        # Verificar que el Team Preview enviado a Gary oculta los movesets de Ash
        gary_tp = next(d for u, d in reversed(manager.sent_personal) if u == "ws-Gary" and d.get("event") == "pvp_battle_update")
        self.assertNotIn("moves", gary_tp["data"]["team_preview"]["opponent_team"][0])

        # Ambos eligen su líder en secreto
        await mode.handle_action(session, "Ash", "subasta_pvp_select_lead", {"match_id": mid, "slot_index": 1}, "ws-Ash", manager)
        self.assertEqual(match["status"], "team_preview")  # Espera a Gary
        await mode.handle_action(session, "Gary", "subasta_pvp_select_lead", {"match_id": mid, "slot_index": 2}, "ws-Gary", manager)
        self.assertEqual(match["status"], "in_progress")
        # Verificar que adapt_draft_pokemon propagó possible_abilities y base_stats al snapshot
        snap_p2_act = match["active_battle"]["snapshot"]["ai_active"]
        self.assertEqual(len(snap_p2_act["possible_abilities"]), 2)
        self.assertEqual(snap_p2_act["base_stats"]["spa"], 110)

        # Turno 1: Ash envía MOVE y puede cancelarlo antes de que Gary envíe
        await mode.handle_action(session, "Ash", "subasta_pvp_submit_action", {"match_id": mid, "action_type": "MOVE", "choice": "scald"}, "ws-Ash", manager)
        self.assertIsNotNone(match["active_battle"]["pending_actions"]["p1" if match["p1"] == "Ash" else "p2"])
        await mode.handle_action(session, "Ash", "subasta_pvp_cancel_action", {"match_id": mid}, "ws-Ash", manager)
        self.assertIsNone(match["active_battle"]["pending_actions"]["p1" if match["p1"] == "Ash" else "p2"])

        # Turno 1 real: ambos atacan -> resuelve turno y avanza a Turno 2
        await mode.handle_action(session, "Ash", "subasta_pvp_submit_action", {"match_id": mid, "action_type": "MOVE", "choice": "scald"}, "ws-Ash", manager)
        await mode.handle_action(session, "Gary", "subasta_pvp_submit_action", {"match_id": mid, "action_type": "MOVE", "choice": "giga-drain"}, "ws-Gary", manager)
        self.assertEqual(match["active_battle"]["snapshot"]["turn"], 2)

        # Misty (espectadora) recibió pvp_battle_update con ambos lados sanitizados
        misty_updates = [d for u, d in manager.sent_to_user if u == "Misty" and d.get("event") == "pvp_battle_update"]
        self.assertTrue(len(misty_updates) >= 1)
        last_misty = misty_updates[-1]["data"]
        self.assertEqual(last_misty["viewer_role"], "spectator")
        self.assertEqual(last_misty["state"]["player_active"]["moves"], [])
        self.assertEqual(last_misty["state"]["ai_active"]["moves"], [])

        # Gary se rinde -> Ash gana +3 pts y se disparan hooks de Ira/Lujuria
        await mode.handle_action(session, "Gary", "subasta_pvp_surrender", {"match_id": mid}, "ws-Gary", manager)
        self.assertEqual(match["status"], "completed")
        self.assertEqual(match["winner"], "Ash")
        self.assertEqual(subasta["players"]["Ash"]["points"], 3)
        self.assertEqual(subasta["players"]["Gary"]["points"], 0)
        self.assertEqual(ash_ord["metrics"]["combats_won"], 1)
        self.assertTrue(gary_ord.get("chimera_pvp_failed"))
        self.assertEqual(len(gary_ord.get("last_combat_lost_pokemon_names", [])), 3)

    @patch("backend.modes.subasta_pokemon.handler.save_game_session")
    async def test_sequential_mode_blocks_out_of_order_match_and_advances(self, _mock_save):
        mode, session = self._make_session(("Ash", "Gary", "Misty"), combat_schedule_mode="sequential")
        subasta = session["subasta"]
        manager = DummyManager()

        for u in ("Ash", "Gary", "Misty"):
            await mode.handle_action(session, u, "subasta_lock_pvp_team", {"pokemon_indices": [0, 1, 2]}, f"ws-{u}", manager)

        matches = subasta["tournament_phase"]["matches"]
        first_id = subasta["tournament_phase"]["current_match_id"]
        second_match = next(m for m in matches if m["match_id"] != first_id)

        # Intentar abrir el segundo cruce antes de que termine el primero -> error
        await mode.handle_action(
            session, second_match["p1"], "subasta_pvp_open_match",
            {"match_id": second_match["match_id"]}, "ws-blocked", manager,
        )
        last_err = manager.sent_personal[-1]
        self.assertEqual(last_err[1]["event"], "error")

        # El Admin adjudica el primer cruce -> debe avanzar current_match_id al siguiente
        first_match = next(m for m in matches if m["match_id"] == first_id)
        await mode.handle_action(
            session, "Ash", "subasta_admin_resolve_pvp_match",
            {"match_id": first_id, "winner": first_match["p1"]}, "ws-Ash", manager,
        )
        self.assertEqual(first_match["status"], "completed")
        self.assertNotEqual(subasta["tournament_phase"]["current_match_id"], first_id)
        self.assertEqual(subasta["tournament_phase"]["status"], "in_progress")

        # Adjudicar los restantes -> tournament status pasa a completed
        for m in matches:
            if m["status"] != "completed":
                await mode.handle_action(
                    session, "Ash", "subasta_admin_resolve_pvp_match",
                    {"match_id": m["match_id"], "winner": m["p1"]}, "ws-Ash", manager,
                )
        self.assertEqual(subasta["tournament_phase"]["status"], "completed")
        self.assertIsNone(subasta["tournament_phase"]["current_match_id"])

        # Host finaliza jornada -> avanza a Farmeo Año 1 (etapa 5)
        await mode.handle_action(session, "Ash", "subasta_finalize_event", {}, "ws-Ash", manager)
        self.assertEqual(subasta["current_stage"], 5)
        self.assertIsNone(subasta["tournament_phase"])


if __name__ == "__main__":
    unittest.main()
