import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.engine.pkmn_ai_engine.core.adapter import (
    MAX_EV_PER_STAT,
    MAX_EV_TOTAL_CAP,
    adapt_draft_pokemon,
    get_ev_cap_for_year,
    normalize_evs,
)
from backend.engine.pkmn_ai_engine.core.megas import trigger_mega_evolution
from backend.engine.pkmn_ai_engine.core.models import PokemonState
from backend.engine.pkmn_ai_engine.presets import PVE_PRESETS, resolve_preset_pokemon_evs
from backend.modes.subasta_pokemon.handler import SubastaPokemonMode
from backend.modes.subasta_pokemon.showdown import export_team_to_showdown


class TestEvsSystem(unittest.TestCase):
    def test_year_ev_caps(self):
        self.assertEqual(get_ev_cap_for_year(1), 100)
        self.assertEqual(get_ev_cap_for_year(2), 300)
        self.assertEqual(get_ev_cap_for_year(3), MAX_EV_TOTAL_CAP)
        self.assertEqual(get_ev_cap_for_year(None), MAX_EV_TOTAL_CAP)

    def test_normalize_evs_clamps_per_stat_and_total(self):
        evs_y1 = normalize_evs({"atk": 252, "spe": 252}, max_total=100)
        self.assertLessEqual(sum(evs_y1.values()), 100)
        self.assertTrue(all(0 <= v <= MAX_EV_PER_STAT for v in evs_y1.values()))

        evs_overflow = normalize_evs({"hp": 999, "atk": -10, "spe": 400}, max_total=510)
        self.assertEqual(evs_overflow["hp"], 252)
        self.assertEqual(evs_overflow["atk"], 0)
        self.assertEqual(evs_overflow["spe"], 252)
        self.assertLessEqual(sum(evs_overflow.values()), 510)

    def test_adapt_draft_pokemon_applies_evs_and_roundtrips(self):
        base_poke = {
            "name": "Garchomp",
            "types": ["Dragon", "Ground"],
            "level": 100,
            "nature": "Jolly",
            "stats": {"hp": 108, "atk": 130, "def": 95, "spa": 80, "spd": 85, "spe": 102},
        }
        no_ev = adapt_draft_pokemon(base_poke, max_ev_total=510)
        with_ev = adapt_draft_pokemon(
            {**base_poke, "evs": {"hp": 4, "atk": 252, "spe": 252}},
            max_ev_total=510,
        )
        self.assertEqual(with_ev.stats.atk, no_ev.stats.atk + 63)
        self.assertGreater(with_ev.stats.spe, no_ev.stats.spe)
        self.assertEqual(with_ev.max_hp, no_ev.max_hp + 1)

        serialized = with_ev.to_dict()
        self.assertEqual(serialized["evs"]["atk"], 252)
        self.assertEqual(serialized["evs"]["spe"], 252)

        restored = PokemonState.from_dict(serialized)
        self.assertEqual(restored.evs["atk"], 252)
        self.assertEqual(restored.evs["spe"], 252)

    def test_mega_evolution_preserves_evs(self):
        charizard = adapt_draft_pokemon(
            {
                "name": "Charizard",
                "types": ["Fire", "Flying"],
                "level": 100,
                "nature": "Adamant",
                "item": "Charizardite X",
                "mega_stone": "Charizardite X",
                "can_mega": True,
                "stats": {"hp": 78, "atk": 84, "def": 78, "spa": 109, "spd": 85, "spe": 100},
                "evs": {"atk": 252, "spe": 252, "hp": 4},
            },
            max_ev_total=510,
        )
        charizard_zero = adapt_draft_pokemon(
            {
                "name": "Charizard",
                "types": ["Fire", "Flying"],
                "level": 100,
                "nature": "Adamant",
                "item": "Charizardite X",
                "mega_stone": "Charizardite X",
                "can_mega": True,
                "stats": {"hp": 78, "atk": 84, "def": 78, "spa": 109, "spd": 85, "spe": 100},
                "evs": {},
            },
            max_ev_total=510,
        )
        self.assertTrue(trigger_mega_evolution(charizard, "charizardite x"))
        self.assertTrue(trigger_mega_evolution(charizard_zero, "charizardite x"))
        self.assertGreater(charizard.stats.atk, charizard_zero.stats.atk)
        self.assertGreater(charizard.stats.spe, charizard_zero.stats.spe)

    def test_all_ai_presets_comply_with_year_ev_caps(self):
        for preset in PVE_PRESETS:
            self.assertEqual(len(preset["team"]), 6)
            for poke in preset["team"]:
                for year, expected_cap in ((1, 100), (2, 300), (3, 510)):
                    evs = resolve_preset_pokemon_evs(poke, year)
                    total = sum(evs.values())
                    self.assertGreater(total, 0, f"{preset['id']} {poke['species']} Y{year} must have EVs")
                    self.assertLessEqual(
                        total,
                        expected_cap,
                        f"{preset['id']} {poke['species']} Y{year} exceeds cap {expected_cap}: {total}",
                    )
                    for stat_k, val in evs.items():
                        self.assertGreaterEqual(val, 0)
                        self.assertLessEqual(val, MAX_EV_PER_STAT)

    def test_showdown_export_includes_evs(self):
        exported = export_team_to_showdown(
            "Red",
            [
                {
                    "name": "Garchomp",
                    "level": 100,
                    "ability": "Rough Skin",
                    "nature": "Jolly",
                    "primary_type": "Dragon",
                    "item": "Yache Berry",
                    "selected_moves": ["Earthquake", "Dragon Claw"],
                    "evs": {"hp": 4, "atk": 252, "def": 0, "spa": 0, "spd": 0, "spe": 252},
                }
            ],
        )
        self.assertIn("EVs: 4 HP / 252 Atk / 252 Spe", exported)


class TestSetPokemonEvsHandler(unittest.IsolatedAsyncioTestCase):
    async def test_handler_saves_valid_evs_and_rejects_over_cap(self):
        mode = SubastaPokemonMode()
        session = {
            "id": "sess-ev-test",
            "host_username": "Ash",
            "subasta": {
                "current_year": 1,
                "current_stage": 4,
                "players": {
                    "Ash": {
                        "money": 100000,
                        "pokemon": [
                            {
                                "name": "Pikachu",
                                "level": 20,
                                "stats": {"hp": 35, "attack": 55, "defense": 40, "special-attack": 50, "special-defense": 50, "speed": 90},
                            }
                        ],
                    }
                },
            },
        }
        manager = MagicMock()
        manager.send_personal = AsyncMock()
        websocket = MagicMock()

        with patch("backend.modes.subasta_pokemon.handler.save_game_session") as mock_save, \
             patch.object(mode, "_send_subasta_state_to_user", new=AsyncMock()) as mock_send_state:
            # 1) Exceder tope de Año 1 (100) debe ser rechazado
            await mode.handle_action(
                session=session,
                username="Ash",
                websocket=websocket,
                action="subasta_set_pokemon_evs",
                message={"poke_index": 0, "evs": {"atk": 60, "spe": 60}},
                manager=manager,
            )
            self.assertNotIn("evs", session["subasta"]["players"]["Ash"]["pokemon"][0])
            manager.send_personal.assert_awaited()
            mock_save.assert_not_called()

            # 2) Distribución válida en Año 1 (100 EVs exactos) se guarda
            await mode.handle_action(
                session=session,
                username="Ash",
                websocket=websocket,
                action="subasta_set_pokemon_evs",
                message={"poke_index": 0, "evs": {"atk": 52, "spe": 48}},
                manager=manager,
            )
            saved_evs = session["subasta"]["players"]["Ash"]["pokemon"][0]["evs"]
            self.assertEqual(saved_evs, {"hp": 0, "atk": 52, "def": 0, "spa": 0, "spd": 0, "spe": 48})
            mock_save.assert_called_once()
            mock_send_state.assert_awaited_once()

            # 3) Año 2 permite hasta 300 EVs
            session["subasta"]["current_year"] = 2
            await mode.handle_action(
                session=session,
                username="Ash",
                websocket=websocket,
                action="subasta_set_pokemon_evs",
                message={"poke_index": 0, "evs": {"hp": 4, "atk": 148, "spe": 148}},
                manager=manager,
            )
            self.assertEqual(
                session["subasta"]["players"]["Ash"]["pokemon"][0]["evs"],
                {"hp": 4, "atk": 148, "def": 0, "spa": 0, "spd": 0, "spe": 148},
            )


if __name__ == "__main__":
    unittest.main()
