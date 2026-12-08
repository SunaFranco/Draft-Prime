import random
import unittest
from unittest.mock import AsyncMock, patch

from backend.modes.subasta_pokemon import events_data, recycler
from backend.modes.subasta_pokemon.handler import SubastaPokemonMode, YEAR_SHOP_ITEMS


class DummyManager:
    def __init__(self):
        self.personal_messages = []

    async def send_personal(self, websocket, payload):
        self.personal_messages.append((websocket, payload))


class TestRecyclerLogic(unittest.TestCase):
    def test_exact_recipes_all_six_families(self):
        # 1. 3x Bayas -> Sitrus Berry
        ok, res = recycler.resolve_recycle(["Lum Berry", "Occa Berry", "Salac Berry"], year=1)
        self.assertTrue(ok)
        self.assertTrue(res["is_exact"])
        self.assertEqual(res["reward_item"], "Sitrus Berry")

        # 2. 3x Piedras -> OmniPiedra
        ok, res = recycler.resolve_recycle(["Fire Stone", "Water Stone", "Leaf Stone"], year=1)
        self.assertTrue(ok)
        self.assertEqual(res["reward_item"], "OmniPiedra")

        # 3. 3x Mentas -> Menta elegida
        ok, res = recycler.resolve_recycle(
            ["Hardy Mint", "Docile Mint", "Lax Mint"], year=2, choice_item="Timid Mint"
        )
        self.assertTrue(ok)
        self.assertEqual(res["reward_item"], "Timid Mint")

        # 3b. Sin elegir menta válida -> error
        ok_bad, _ = recycler.resolve_recycle(["Hardy Mint", "Docile Mint", "Lax Mint"], year=2)
        self.assertFalse(ok_bad)

        # 4. 3x Tablas -> Tabla elegida
        ok, res = recycler.resolve_recycle(
            ["Flame Plate", "Splash Plate", "Zap Plate"], year=2, choice_item="Draco Plate"
        )
        self.assertTrue(ok)
        self.assertEqual(res["reward_item"], "Draco Plate")

        # 5. 3x MTs -> MT OP
        ok, res = recycler.resolve_recycle(
            ["MT Fire Punch", "MT Ice Punch", "MT Protect"], year=1, rng=random.Random(7)
        )
        self.assertTrue(ok)
        self.assertIn(res["reward_item"], events_data.OP_TMS_POOL)

        # 6. 3x Objetos de Combate -> Tier S
        ok, res = recycler.resolve_recycle(
            ["Silk Scarf", "Hard Stone", "Soft Sand"], year=1, rng=random.Random(7)
        )
        self.assertTrue(ok)
        self.assertIn(res["reward_item"], recycler.TIER_S_HELD_ITEMS)

    def test_master_ball_cannot_be_recycled(self):
        ok, res = recycler.resolve_recycle(["Master Ball", "Sitrus Berry", "Lum Berry"], year=2)
        self.assertFalse(ok)
        self.assertIn("no se puede reciclar", res["error"].lower())

    def test_random_mix_scales_by_year_and_avoids_inputs(self):
        mixed = ["Lum Berry", "Flame Plate", "MT Protect"]
        for yr in (1, 2, 3):
            ok, res = recycler.resolve_recycle(mixed, year=yr, rng=random.Random(42))
            self.assertTrue(ok)
            self.assertFalse(res["is_exact"])
            self.assertNotIn(res["reward_item"], mixed)

    def test_year_2_shop_removed_plates_and_stones_roulettes(self):
        self.assertNotIn("Ruleta Plates", YEAR_SHOP_ITEMS[2])
        self.assertNotIn("Ruleta Piedras", YEAR_SHOP_ITEMS[2])
        self.assertIn("Ruleta de Utilidad", YEAR_SHOP_ITEMS[2])
        self.assertIn("Ruleta MT Táctica", YEAR_SHOP_ITEMS[2])
        self.assertIn("Ruleta Mentas", YEAR_SHOP_ITEMS[2])


class TestRecyclerHandler(unittest.IsolatedAsyncioTestCase):
    async def test_handler_only_allows_stages_4_8_12_and_consumes_items(self):
        mode = SubastaPokemonMode()
        manager = DummyManager()
        session = {
            "id": "sess-recycle",
            "players": [{"username": "Ash", "connected": True}],
            "subasta": {
                "current_stage": 3,
                "current_year": 1,
                "player_order": ["Ash"],
                "players": {
                    "Ash": {
                        "money": 100000,
                        "items": {"Lum Berry": 2, "Occa Berry": 1},
                        "pokemon": [],
                    }
                },
            },
        }

        # En etapa 3 debe bloquearse
        await mode.handle_action(
            session, "Ash", "subasta_recycle_items",
            {"items": ["Lum Berry", "Lum Berry", "Occa Berry"]},
            "ws_ash", manager,
        )
        self.assertTrue(any(m.get("event") == "error" for _, m in manager.personal_messages))
        self.assertEqual(session["subasta"]["players"]["Ash"]["items"]["Lum Berry"], 2)

        # En etapa 4 funciona sin límite y consume los 3 ítems (incluyendo repetidos)
        manager.personal_messages.clear()
        session["subasta"]["current_stage"] = 4
        with patch("backend.modes.subasta_pokemon.handler.save_game_session"), \
             patch.object(mode, "_send_subasta_state_to_user", new=AsyncMock()):
            await mode.handle_action(
                session, "Ash", "subasta_recycle_items",
                {"items": ["Lum Berry", "Lum Berry", "Occa Berry"]},
                "ws_ash", manager,
            )

        inv = session["subasta"]["players"]["Ash"]["items"]
        self.assertNotIn("Lum Berry", inv)
        self.assertNotIn("Occa Berry", inv)
        self.assertEqual(inv.get("Sitrus Berry"), 1)
        self.assertTrue(any(m.get("event") == "subasta_recycle_result" for _, m in manager.personal_messages))

    async def test_cannot_bid_or_buyout_without_sufficient_money(self):
        mode = SubastaPokemonMode()
        manager = DummyManager()
        session = {
            "id": "sess-no-debt",
            "players": [
                {"username": "Ash", "connected": True},
                {"username": "Gary", "connected": True},
            ],
            "subasta": {
                "current_stage": 2,
                "current_year": 1,
                "player_order": ["Ash", "Gary"],
                "players": {
                    "Ash": {"money": 50000, "items": {}, "pokemon": []},
                    "Gary": {"money": 500000, "items": {}, "pokemon": []},
                },
                "current_auction": {
                    "pokemon": {"name": "Pikachu", "types": ["Electric"], "level": 20},
                    "base_price": 50000,
                    "current_bid": 50000,
                    "high_bidder": "Gary",
                    "assigned_player": "Gary",
                    "folded_players": [],
                    "no_touch_players": [],
                    "huelga_blocked_players": [],
                    "buyout_price": 250000,
                    "reveal_price": 125000,
                    "finished": False,
                    "winner": None,
                },
            },
        }

        # Ash solo tiene $50K, no puede pujar $55K ni hacer buyout de $250K
        await mode.handle_action(session, "Ash", "subasta_bid", {"bid_amount": 55000}, "ws_ash", manager)
        self.assertEqual(session["subasta"]["current_auction"]["high_bidder"], "Gary")
        self.assertTrue(any("suficiente dinero" in m["data"]["message"].lower() for _, m in manager.personal_messages if m.get("event") == "error"))

        manager.personal_messages.clear()
        await mode.handle_action(session, "Ash", "subasta_buyout", {}, "ws_ash", manager)
        self.assertIsNone(session["subasta"]["current_auction"]["winner"])
        self.assertTrue(any("suficiente dinero" in m["data"]["message"].lower() for _, m in manager.personal_messages if m.get("event") == "error"))


if __name__ == "__main__":
    unittest.main()
