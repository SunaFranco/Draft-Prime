import asyncio
import unittest
from unittest.mock import patch

from backend.modes.cube_draft_yugioh import handler as ygo_handler
from backend.modes.cube_draft_yugioh.thematic_packs import EDISON_THEMATIC_PACKS


class FakeManager:
    def __init__(self):
        self.personal = []
        self.personal_to_user = []
        self.broadcasts = []

    async def send_personal(self, websocket, payload):
        self.personal.append((websocket, payload))

    async def send_personal_to_user(self, session_id, username, payload):
        self.personal_to_user.append((session_id, username, payload))

    async def broadcast(self, session_id, payload):
        self.broadcasts.append((session_id, payload))


def _fake_card(name: str) -> dict:
    return {
        "id": name,
        "name": name,
        "type": "Effect Monster",
        "desc": "Test card",
        "race": "Warrior",
        "attribute": "DARK",
        "level": 4,
        "atk": 1800,
        "def": 1200,
        "frameType": "effect",
        "archetype": "",
        "image_url": f"https://example.test/{name}.jpg",
        "image_url_cropped": f"https://example.test/cropped/{name}.jpg",
    }


class TestYugiohThematicPacks(unittest.TestCase):
    def test_edison_thematic_packs_integrity(self):
        self.assertEqual(len(EDISON_THEMATIC_PACKS), 8)
        for pack in EDISON_THEMATIC_PACKS:
            cards = pack["cards"]
            self.assertGreaterEqual(len(cards), 35)
            self.assertEqual(len(cards), len(set(cards)), f"Duplicados en {pack['name']}")
            self.assertIn(pack["cover_card"], cards)

    def test_validate_config_thematic_packs(self):
        mode = ygo_handler.CubeDraftYugiohMode()
        fake_cubes = {
            "edison-id": {"id": "edison-id", "title": "Edison Cube", "cards": ["Sangan"] * 20},
            "empty-packs-id": {"id": "empty-packs-id", "title": "Custom Cube", "cards": ["Sangan"] * 20},
        }
        with (
            patch.object(ygo_handler.database, "get_cube_by_id", side_effect=lambda cid: fake_cubes.get(cid)),
            patch.object(ygo_handler.database, "get_cube_packs_by_cube_id", return_value=[]),
        ):
            cfg = mode.validate_config({
                "cube_key": "edison-id",
                "pack_count": 2,
                "cards_per_pack": 5,
                "thematic_packs_count": 3,
                "cards_per_thematic_pack": 5,
            })
            self.assertEqual(cfg["thematic_packs_count"], 3)
            self.assertEqual(cfg["cards_per_thematic_pack"], 5)

            cfg_zero = mode.validate_config({
                "cube_key": "empty-packs-id",
                "pack_count": 1,
                "cards_per_pack": 3,
                "thematic_packs_count": 0,
                "cards_per_thematic_pack": 5,
            })
            self.assertEqual(cfg_zero["thematic_packs_count"], 0)

            with self.assertRaisesRegex(ValueError, "no tiene sobres temáticos"):
                mode.validate_config({
                    "cube_key": "empty-packs-id",
                    "pack_count": 1,
                    "cards_per_pack": 3,
                    "thematic_packs_count": 2,
                    "cards_per_thematic_pack": 5,
                })

            with self.assertRaisesRegex(ValueError, "sobres temáticos inválida"):
                mode.validate_config({
                    "cube_key": "edison-id",
                    "pack_count": 1,
                    "cards_per_pack": 3,
                    "thematic_packs_count": 11,
                    "cards_per_thematic_pack": 5,
                })

    def test_full_draft_to_thematic_packs_and_complete(self):
        mode = ygo_handler.CubeDraftYugiohMode()
        manager = FakeManager()

        with (
            patch.object(ygo_handler, "build_card_from_name", side_effect=_fake_card),
            patch("backend.modes.cube_draft_yugioh.thematic_packs.build_card_from_name", side_effect=_fake_card),
            patch.object(ygo_handler.database, "get_cube_packs_by_cube_id", return_value=[]),
            patch.object(
                ygo_handler,
                "get_cube_card_pool",
                return_value=[
                    "Sangan", "Book of Moon", "Stardust Dragon",
                    "Ryko, Lightsworn Hunter", "Krebons", "Dandylion",
                ],
            ),
        ):
            session = {
                "id": "room-1",
                "host": "alice",
                "players": [
                    {"username": "alice", "connected": True, "is_admin": True},
                    {"username": "bob", "connected": True, "is_admin": False},
                ],
                "started": True,
                "mode": "cube_draft_yugioh",
                "mode_config": {
                    "cube_key": "edison-id",
                    "cube_title": "Edison Cube",
                    "pack_count": 1,
                    "cards_per_pack": 3,
                    "thematic_packs_count": 2,
                    "cards_per_thematic_pack": 4,
                },
            }

            mode.start_game(session)
            draft = session["draft"]
            self.assertEqual(draft["phase"], "draft")

            async def run_flow():
                # Completar los 3 pasos de la ronda 1
                for _ in range(3):
                    for user in ("alice", "bob"):
                        card_name = draft["current_packs"][user]["cards"][0]["name"]
                        await mode.handle_action(
                            session, user, "draft_pick_card", {"card_name": card_name}, f"ws-{user}", manager
                        )

                self.assertEqual(draft["phase"], "thematic_packs")
                self.assertFalse(draft["finished"])
                self.assertTrue(any(evt["event"] == "draft_thematic_phase_start" for _, evt in manager.broadcasts))

                # Reconexión durante fase temática
                sync_alice = mode.get_player_sync_state(session, "alice")
                self.assertEqual(sync_alice["phase"], "thematic_packs")
                self.assertEqual(sync_alice["thematic_packs_remaining"], 2)
                self.assertEqual(len(sync_alice["thematic_pack_catalog"]), 8)
                first_pack = sync_alice["thematic_pack_catalog"][0]
                self.assertIn("/cropped/", first_pack["cover_image_url"])
                self.assertEqual(len(first_pack["cards"]), first_pack["card_count"])

                # Alice abre el MISMO sobre 2 veces seguidas (permitido)
                await mode.handle_action(
                    session, "alice", "draft_open_thematic_pack", {"pack_id": "edison-furia-salvaje"}, "ws-alice", manager
                )
                self.assertEqual(draft["thematic_packs_remaining"]["alice"], 1)
                self.assertEqual(len(draft["collections"]["alice"]), 3 + 4)

                await mode.handle_action(
                    session, "alice", "draft_open_thematic_pack", {"pack_id": "edison-furia-salvaje"}, "ws-alice", manager
                )
                self.assertEqual(draft["thematic_packs_remaining"]["alice"], 0)
                self.assertEqual(len(draft["collections"]["alice"]), 3 + 8)
                self.assertFalse(draft["finished"])

                # Intento extra de Alice debe dar error
                await mode.handle_action(
                    session, "alice", "draft_open_thematic_pack", {"pack_id": "edison-arsenal-edison"}, "ws-alice", manager
                )
                self.assertEqual(manager.personal[-1][1]["event"], "error")

                # Bob abre sus 2 sobres -> finaliza la partida
                await mode.handle_action(
                    session, "bob", "draft_open_thematic_pack", {"pack_id": "edison-sombra-ultratumba"}, "ws-bob", manager
                )
                await mode.handle_action(
                    session, "bob", "draft_open_thematic_pack", {"pack_id": "edison-arsenal-edison"}, "ws-bob", manager
                )

                self.assertEqual(draft["phase"], "complete")
                self.assertTrue(draft["finished"])
                self.assertEqual(len(draft["collections"]["bob"]), 3 + 8)
                self.assertEqual(manager.broadcasts[-1][1]["event"], "draft_complete")

            asyncio.run(run_flow())

    def test_draft_without_thematic_packs_finishes_directly(self):
        mode = ygo_handler.CubeDraftYugiohMode()
        manager = FakeManager()

        with (
            patch.object(ygo_handler, "build_card_from_name", side_effect=_fake_card),
            patch.object(
                ygo_handler,
                "get_cube_card_pool",
                return_value=["Sangan", "Book of Moon", "Stardust Dragon"],
            ),
        ):
            session = {
                "id": "room-2",
                "host": "alice",
                "players": [{"username": "alice", "connected": True, "is_admin": True}],
                "started": True,
                "mode": "cube_draft_yugioh",
                "mode_config": {
                    "cube_key": "edison-id",
                    "cube_title": "Edison Cube",
                    "pack_count": 1,
                    "cards_per_pack": 3,
                    "thematic_packs_count": 0,
                    "cards_per_thematic_pack": 5,
                },
            }

            mode.start_game(session)
            draft = session["draft"]

            async def run_flow():
                for _ in range(3):
                    card_name = draft["current_packs"]["alice"]["cards"][0]["name"]
                    await mode.handle_action(
                        session, "alice", "draft_pick_card", {"card_name": card_name}, "ws-alice", manager
                    )

            asyncio.run(run_flow())
            self.assertEqual(draft["phase"], "complete")
            self.assertTrue(draft["finished"])
            self.assertEqual(manager.broadcasts[-1][1]["event"], "draft_complete")


if __name__ == "__main__":
    unittest.main()
