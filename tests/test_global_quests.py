import random
import unittest

from backend.modes.subasta_pokemon import handler as subasta_handler
from backend.modes.subasta_pokemon import quests_data, quests_engine


class TestGlobalQuests(unittest.TestCase):
    def _make_state(self):
        state = {
            "current_year": 2,
            "player_order": ["alice", "bob"],
            "players": {
                "alice": {
                    "money": 100000,
                    "pokemon": [],
                    "pokemon_boxes": [{"id": "box-1", "name": "Caja 1"}],
                    "items": [],
                },
                "bob": {
                    "money": 100000,
                    "pokemon": [],
                    "pokemon_boxes": [{"id": "box-1", "name": "Caja 1"}],
                    "items": [],
                },
            },
        }
        quests_engine.init_global_quests_state(state, ["alice", "bob"])
        return state

    def test_quest_hidden_until_discovered_or_completed(self):
        state = self._make_state()

        # Oculta para ambos al inicio
        self.assertFalse(quests_engine.build_client_quests_payload(state, "alice")["has_visible_quests"])
        self.assertFalse(quests_engine.build_client_quests_payload(state, "bob")["has_visible_quests"])

        # Alice encuentra 1 Unown -> visible para Alice, sigue oculta para Bob
        letter = quests_engine.roll_farming_unown_drop(state, "alice", rng=random.Random(1), drop_chance=1.0)
        self.assertIn(letter, quests_data.LLAMADA_DIVINA_LETTERS)

        alice_payload = quests_engine.build_client_quests_payload(state, "alice")
        bob_payload = quests_engine.build_client_quests_payload(state, "bob")
        self.assertTrue(alice_payload["has_visible_quests"])
        self.assertEqual(alice_payload["quests"][0]["progress_count"], 1)
        self.assertFalse(bob_payload["has_visible_quests"])

    def test_llamada_divina_no_duplicates_and_first_winner_only(self):
        state = self._make_state()
        rng = random.Random(42)

        found = []
        for _ in range(6):
            letter = quests_engine.roll_farming_unown_drop(state, "alice", rng=rng, drop_chance=1.0)
            self.assertIsNotNone(letter)
            found.append(letter)

        # Las 6 letras exactas de ARCEUS sin repetidos
        self.assertEqual(set(found), set(quests_data.LLAMADA_DIVINA_LETTERS))

        # Completar quest para Alice
        evt = quests_engine.try_complete_llamada_divina(
            subasta_state=state,
            username="alice",
            plate_items=subasta_handler.PLATE_ITEMS,
            add_item_fn=subasta_handler.add_item_to_inventory,
            fetch_pokemon_fn=lambda name, lvl: {
                "name": name,
                "level": lvl,
                "types": ["Normal"],
                "ability": "Multitype",
                "nature": "Hardy",
                "image_url": "https://play.pokemonshowdown.com/sprites/gen5/arceus.png",
            },
            level_cap=40,
            ensure_boxes_fn=subasta_handler.ensure_player_pokemon_boxes,
            rng=rng,
        )
        self.assertIsNotNone(evt)
        self.assertEqual(evt["winner"], "alice")
        self.assertEqual(len(evt["plates"]), 6)
        self.assertEqual(len(set(evt["plates"])), 6)

        # Arceus está en el equipo de Alice y las 6 tablas en su inventario
        self.assertEqual(len(state["players"]["alice"]["pokemon"]), 1)
        self.assertEqual(state["players"]["alice"]["pokemon"][0]["name"], "Arceus")
        self.assertEqual(state["players"]["alice"]["pokemon"][0]["level"], 40)
        self.assertEqual(len(state["players"]["alice"]["items"]), 6)

        # Bob ya NO puede dropear Unown ni reclamar la quest, pero ahora la ve como completada por Alice
        self.assertIsNone(quests_engine.roll_farming_unown_drop(state, "bob", rng=rng, drop_chance=1.0))
        bob_payload = quests_engine.build_client_quests_payload(state, "bob")
        self.assertTrue(bob_payload["has_visible_quests"])
        self.assertEqual(bob_payload["quests"][0]["completed_by"], "alice")
        self.assertFalse(bob_payload["quests"][0]["completed_by_me"])
        self.assertEqual(len(bob_payload["recent_completions"]), 1)

    def test_llamada_divina_tie_records_tied_players_and_message(self):
        state = self._make_state()
        rng = random.Random(7)
        for user in ("alice", "bob"):
            for _ in range(6):
                quests_engine.roll_farming_unown_drop(state, user, rng=rng, drop_chance=1.0)

        evt = quests_engine.try_complete_llamada_divina(
            subasta_state=state,
            username="bob",
            plate_items=subasta_handler.PLATE_ITEMS,
            add_item_fn=subasta_handler.add_item_to_inventory,
            fetch_pokemon_fn=lambda name, lvl: {"name": name, "level": lvl, "types": ["Normal"]},
            level_cap=40,
            ensure_boxes_fn=subasta_handler.ensure_player_pokemon_boxes,
            rng=rng,
            tied_players=["alice", "bob"],
        )
        self.assertIsNotNone(evt)
        self.assertEqual(evt["winner"], "bob")
        self.assertEqual(evt["tied_players"], ["alice", "bob"])
        self.assertIn("Empate en Llamada Divina entre alice y bob", evt["message"])
        self.assertIn("Arceus eligió a bob", evt["message"])

    def test_proyecto_genesis_hidden_no_duplicates_and_first_winner_only(self):
        state = self._make_state()
        rng = random.Random(99)

        # Oculta para ambos al inicio
        self.assertFalse(quests_engine.build_client_quests_payload(state, "alice")["has_visible_quests"])
        self.assertFalse(quests_engine.build_client_quests_payload(state, "bob")["has_visible_quests"])

        # Alice rescata los 4 Módulos sin duplicados
        found = []
        for _ in range(4):
            drive = quests_engine.roll_recycle_genesect_drive(state, "alice", rng=rng, drop_chance=1.0)
            self.assertIsNotNone(drive)
            found.append(drive)
        self.assertEqual(set(found), set(quests_data.PROYECTO_GENESIS_DRIVES))

        # Bob aún no descubre la quest antes de completarse
        self.assertFalse(quests_engine.build_client_quests_payload(state, "bob")["has_visible_quests"])

        evt = quests_engine.try_complete_proyecto_genesis(
            subasta_state=state,
            username="alice",
            add_item_fn=subasta_handler.add_item_to_inventory,
            fetch_pokemon_fn=lambda name, lvl: {
                "name": name,
                "level": lvl,
                "types": ["Bug", "Steel"],
                "ability": "Download",
                "nature": "Hasty",
                "image_url": "https://play.pokemonshowdown.com/sprites/gen5/genesect.png",
            },
            level_cap=40,
            ensure_boxes_fn=subasta_handler.ensure_player_pokemon_boxes,
        )
        self.assertIsNotNone(evt)
        self.assertEqual(evt["quest_key"], quests_data.PROYECTO_GENESIS_KEY)
        self.assertEqual(evt["winner"], "alice")
        self.assertEqual(set(evt["drives"]), set(quests_data.PROYECTO_GENESIS_DRIVES))

        # Genesect está en el equipo de Alice y los 4 Módulos en su inventario
        self.assertEqual(len(state["players"]["alice"]["pokemon"]), 1)
        self.assertEqual(state["players"]["alice"]["pokemon"][0]["name"], "Genesect")
        self.assertEqual(state["players"]["alice"]["pokemon"][0]["level"], 40)
        for drive in quests_data.PROYECTO_GENESIS_DRIVES:
            self.assertEqual(state["players"]["alice"]["items"].get(drive), 1)

        # Bob ya no puede dropear Módulos pero ahora ve la quest como completada por Alice
        self.assertIsNone(quests_engine.roll_recycle_genesect_drive(state, "bob", rng=rng, drop_chance=1.0))
        bob_payload = quests_engine.build_client_quests_payload(state, "bob")
        self.assertTrue(bob_payload["has_visible_quests"])
        genesis_q = next(q for q in bob_payload["quests"] if q["key"] == quests_data.PROYECTO_GENESIS_KEY)
        self.assertEqual(genesis_q["completed_by"], "alice")
        self.assertFalse(genesis_q["completed_by_me"])


if __name__ == "__main__":
    unittest.main()
