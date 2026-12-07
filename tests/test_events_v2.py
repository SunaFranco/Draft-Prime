import unittest
from unittest.mock import AsyncMock, patch

from backend.modes.subasta_pokemon import events_data
from backend.modes.subasta_pokemon.handler import (
    SubastaPokemonMode,
    calculate_auction_cost,
    get_player_ev_cap_for_year,
    get_player_shop_item_price,
    is_sticky_items_lock_active,
    resolve_farming_phase,
)


class DummyManager:
    def __init__(self):
        self.personal_messages = []
        self.broadcasts = []

    async def send_personal(self, websocket, payload):
        self.personal_messages.append((websocket, payload))

    async def broadcast_to_session(self, session_id, payload):
        self.broadcasts.append((session_id, payload))


class TestEventsPoolV2(unittest.TestCase):
    def test_pool_sizes_and_year3_has_no_future_auction_or_farming_events(self):
        for year in (1, 2, 3):
            pos = events_data.get_event_pool_for_year(year, "positive")
            neu = events_data.get_event_pool_for_year(year, "neutral")
            neg = events_data.get_event_pool_for_year(year, "negative")
            self.assertGreaterEqual(len(pos), 9, f"Año {year} positivos insuficientes")
            self.assertGreaterEqual(len(neu), 7, f"Año {year} neutrales insuficientes")
            self.assertGreaterEqual(len(neg), 6, f"Año {year} negativos insuficientes")

        # Ningún evento de Año 3 debe depender de subastas o farmeo futuros
        forbidden_y3_types = {
            "no_se_contar", "a_deuda", "se_mira_no_se_toca", "pokemon_blind",
            "pokeradar", "auction_informant", "farming_compass", "hostile_weather",
            "closed_zone", "risky_expedition", "gholdengo_usurer",
        }
        y3_types = {e["type"] for e in events_data.EVENTS_YEAR_3}
        self.assertTrue(y3_types.isdisjoint(forbidden_y3_types), f"Tipos inválidos en A3: {y3_types & forbidden_y3_types}")

        # Retirados globalmente
        all_types = {e["type"] for e in (events_data.EVENTS_YEAR_1 + events_data.EVENTS_YEAR_2 + events_data.EVENTS_YEAR_3)}
        self.assertNotIn("gholdengo_usurer", all_types)

    def test_pokeradar_cost_discount_and_penalty(self):
        self.assertEqual(calculate_auction_cost(100000, True, False, False), 60000)
        self.assertEqual(calculate_auction_cost(100000, False, False, True), 115000)
        self.assertEqual(calculate_auction_cost(100000, True, True, False), 75000)

    def test_ev_cap_modifiers(self):
        player = {"ev_cap_bonus_by_year": {"1": 60, "2": -60}}
        poke_boosted = {"name": "Garchomp", "ev_cap_bonus": 100, "ev_cap_bonus_year": 2}
        self.assertEqual(get_player_ev_cap_for_year(player, 1), 160)
        self.assertEqual(get_player_ev_cap_for_year(player, 2), 240)
        self.assertEqual(get_player_ev_cap_for_year(player, 2, poke_boosted), 340)
        self.assertEqual(get_player_ev_cap_for_year(player, 3), 510)

    def test_shop_vip_coupon_and_customs(self):
        player = {"vip_shop_coupons": 1, "shop_customs_year": 3}
        # Leftovers base = 200K -> +20% customs = 240K -> VIP 50% capped at 100K -> 140K
        price = get_player_shop_item_price(player, "Leftovers", 3)
        self.assertEqual(price, 140000)

        player2 = {"vip_shop_coupons": 1}
        # Life Orb base = 100K -> VIP 50% = 50K
        self.assertEqual(get_player_shop_item_price(player2, "Life Orb", 3), 50000)

    def test_risky_expedition_halves_probability_and_doubles_reward(self):
        subasta_state = {
            "current_year": 1,
            "players": {
                "Ash": {
                    "money": 100000,
                    "items": {},
                    "risky_expedition_year": 1,
                    "pokemon": [
                        {"name": "Rhydon", "id": 112, "types": ["Ground", "Rock"]},
                    ],
                }
            },
            "farming_phase": {
                "year": 1,
                "status": "planning",
                "assignments": {"Ash": {"minas": [0]}},
                "confirmed": ["Ash"],
            },
        }
        # Rhydon en Minas tiene afinidad 2 (100%) -> /2 = 50%. Con random=0.40 tiene éxito y saca x2.
        with patch("backend.modes.subasta_pokemon.handler.get_items_by_zone_from_db", return_value=["Fire Stone"]), \
             patch("backend.modes.subasta_pokemon.handler.random.random", return_value=0.40), \
             patch("backend.modes.subasta_pokemon.quests_engine.roll_farming_unown_drop", return_value=None):
            resolve_farming_phase(subasta_state)

        results = subasta_state["farming_phase"]["results"]["Ash"]
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["success_chance"], 50)
        self.assertTrue(results[0]["success"])
        self.assertEqual(results[0]["quantity"], 2)
        self.assertEqual(subasta_state["players"]["Ash"]["items"].get("Fire Stone"), 2)


class TestEventsV2AsyncHandlers(unittest.IsolatedAsyncioTestCase):
    async def test_sticky_items_locks_during_choice_and_permanently_on_resolve(self):
        mode = SubastaPokemonMode()
        manager = DummyManager()
        session = {
            "id": "sess-sticky",
            "players": [{"username": "Ash", "connected": True}],
            "subasta": {
                "current_stage": 7,
                "current_year": 2,
                "current_turn": 1,
                "turns_per_year": 1,
                "year_event_counts": {2: {"positive": 0, "neutral": 0, "negative": 1}},
                "player_order": ["Ash"],
                "players": {
                    "Ash": {
                        "money": 500000,
                        "items": {"Life Orb": 1},
                        "resolved_turn": False,
                        "pokemon": [
                            {"name": "Pikachu", "item": "Leftovers", "held_item": "Leftovers"},
                            {"name": "Snorlax", "item": None, "held_item": None},
                        ],
                    }
                },
                "current_turn_event_choices": {
                    "Ash": [
                        {"id": "e2_objetos_pegajosos", "type": "sticky_items", "category": "negative", "title": "🧲 Objetos Pegajosos", "description": "..."},
                    ]
                },
                "current_turn_events": {
                    "Ash": {"id": "e2_objetos_pegajosos", "type": "sticky_items", "category": "negative", "title": "🧲 Objetos Pegajosos", "description": "..."},
                },
            },
        }

        # Mientras está en las opciones, no puede desequipar Pikachu
        self.assertTrue(is_sticky_items_lock_active(session["subasta"], "Ash"))
        with patch("backend.modes.subasta_pokemon.handler.save_game_session"):
            await mode.handle_action(session, "Ash", "subasta_item_remove", {"poke_index": 0}, "ws_ash", manager)
        self.assertEqual(session["subasta"]["players"]["Ash"]["pokemon"][0]["item"], "Leftovers")
        self.assertTrue(any("Objetos Pegajosos" in msg["data"]["message"] for _, msg in manager.personal_messages if msg.get("event") == "error"))

        # Resolver sticky_items fija permanentemente a Pikachu, pero NO a Snorlax (vacío)
        with patch("backend.modes.subasta_pokemon.handler.save_game_session"), \
             patch.object(mode, "_broadcast_subasta_state", new=AsyncMock()):
            await mode.handle_action(session, "Ash", "subasta_resolve_event", {}, "ws_ash", manager)

        self.assertTrue(session["subasta"]["players"]["Ash"]["pokemon"][0].get("item_locked"))
        self.assertFalse(session["subasta"]["players"]["Ash"]["pokemon"][1].get("item_locked"))

        # Ya resuelto (en preparación), sigue sin poder quitar el ítem de Pikachu
        manager.personal_messages.clear()
        with patch("backend.modes.subasta_pokemon.handler.save_game_session"):
            await mode.handle_action(session, "Ash", "subasta_item_remove", {"poke_index": 0}, "ws_ash", manager)
        self.assertEqual(session["subasta"]["players"]["Ash"]["pokemon"][0]["item"], "Leftovers")

    async def test_unstable_nature_changes_six_pokemon(self):
        mode = SubastaPokemonMode()
        manager = DummyManager()
        pokes = [{"name": f"Poke{i}", "nature": "Adamant"} for i in range(8)]
        session = {
            "id": "sess-unstable",
            "players": [{"username": "Ash", "connected": True}],
            "subasta": {
                "current_stage": 11,
                "current_year": 3,
                "current_turn": 1,
                "turns_per_year": 1,
                "year_event_counts": {3: {"positive": 0, "neutral": 0, "negative": 1}},
                "player_order": ["Ash"],
                "players": {
                    "Ash": {
                        "money": 500000,
                        "items": {},
                        "resolved_turn": False,
                        "pokemon": pokes,
                    }
                },
                "current_turn_events": {
                    "Ash": {
                        "id": "e3_naturaleza_inestable",
                        "type": "unstable_nature",
                        "category": "negative",
                        "title": "🎲 Naturaleza Inestable",
                        "description": "...",
                        "affected_count": 6,
                    }
                },
            },
        }
        with patch("backend.modes.subasta_pokemon.handler.save_game_session"), \
             patch.object(mode, "_broadcast_subasta_state", new=AsyncMock()):
            await mode.handle_action(session, "Ash", "subasta_resolve_event", {}, "ws_ash", manager)

        changed = [p for p in session["subasta"]["players"]["Ash"]["pokemon"] if p["nature"] != "Adamant"]
        self.assertEqual(len(changed), 6)


if __name__ == "__main__":
    unittest.main()
