import asyncio
from unittest.mock import AsyncMock, patch

from backend.modes.subasta_pokemon import poke_api
from backend.modes.subasta_pokemon.handler import (
    SubastaPokemonMode,
    maybe_trigger_ditto_impostor_reveal,
)


def _fake_ditto_fetch(name, level_cap=20):
    return {
        "id": 132,
        "name": "Ditto",
        "types": ["Normal"],
        "primary_type": "Normal",
        "abilities": ["Limber", "Imposter"],
        "ability_slots": [1, 3],
        "ability": "Limber",
        "ability_slot": 1,
        "nature": "Hardy",
        "stats": {"hp": 48, "attack": 48, "defense": 48, "special-attack": 48, "special-defense": 48, "speed": 48},
        "image_url": "https://img/ditto.png",
        "shiny_image_url": "https://img/ditto-shiny.png",
        "level": level_cap,
        "level_up_moves": [{"name": "Transform", "level": 1}],
        "tm_moves": [],
        "selected_moves": ["Transform"],
    }


def _make_ditto_session(year=2):
    level_cap = 20 if year == 1 else (40 if year == 2 else 100)
    return {
        "id": "ditto-test-room",
        "host": "alice",
        "mode": "subasta_pokemon",
        "players": [
            {"username": "alice", "ready": True, "connected": True},
            {"username": "bob", "ready": True, "connected": True},
        ],
        "subasta": {
            "current_stage": 6 if year == 2 else 2,
            "current_year": year,
            "current_turn": 1,
            "starting_money": 200000,
            "year_starting_money": {1: 200000, 2: 200000, 3: 200000},
            "year_pools": {
                1: {"normal": 2, "mega": 0, "legendary": 0},
                2: {"normal": 2, "mega": 1, "legendary": 0},
                3: {"normal": 2, "mega": 1, "legendary": 1},
            },
            "current_year_phases": [{"tier": "normal", "count": 2}],
            "current_pool_phase_index": 0,
            "current_phase_tier": "normal",
            "current_phase_quota": 2,
            "current_phase_total_rounds": 4,
            "current_phase_rounds_completed": 0,
            "phase_pokemon_won": {"alice": 0, "bob": 0},
            "player_order": ["alice", "bob"],
            "auction_turn_index": 0,
            "players": {
                "alice": {"money": 200000, "pokemon": [], "items": {}, "points": 0, "resolved_turn": False},
                "bob": {"money": 200000, "pokemon": [], "items": {}, "points": 0, "resolved_turn": False},
            },
            "current_auction": {
                "pokemon": {
                    "id": 6,
                    "name": "Charizard",
                    "base_species": "Charizard",
                    "types": ["Fire", "Flying"],
                    "primary_type": "Fire",
                    "ability": "Blaze",
                    "nature": "Adamant",
                    "level": level_cap,
                    "image_url": "https://img/charizard.png",
                    "is_shiny": False,
                },
                "base_price": 50000,
                "current_bid": 50000,
                "high_bidder": "alice",
                "assigned_player": "alice",
                "folded_players": [],
                "buyout_price": 200000,
                "reveal_price": 100000,
                "hint_thresholds": {"primary_type": 50000, "secondary_type": 75000, "ability": 100000, "nature": 125000},
                "hints": {"primary_type": "Fire"},
                "finished": False,
                "winner": None,
                "awaiting_secret_choice": False,
                "publicly_revealed": False,
                "pokemon_revealed": False,
                "phase_tier": "normal",
                "is_ditto_impostor": True,
                "ditto_revealed": False,
            },
            "current_turn_events": {},
            "current_turn_event_choices": {},
            "standings": [{"username": "alice", "points": 0}, {"username": "bob", "points": 0}],
            "match_history": [],
            "event_finished": False,
            "removed_pokemon": [],
            "seen_auction_pokemon": ["charizard"],
        },
    }


def test_ditto_impostor_hidden_during_bidding_and_revealed_to_winner_then_all():
    mode = SubastaPokemonMode()
    session = _make_ditto_session(year=2)

    # 1. Durante la puja nadie recibe is_ditto_impostor ni ditto_reveal
    alice_bidding = mode.get_player_sync_state(session, "alice")["current_auction"]
    bob_bidding = mode.get_player_sync_state(session, "bob")["current_auction"]
    assert "is_ditto_impostor" not in alice_bidding
    assert "ditto_reveal" not in alice_bidding
    assert alice_bidding["pokemon"]["name"] == "Charizard"
    assert bob_bidding["pokemon"]["name"] == "Charizard"

    # 2. Bob se retira -> Alice gana -> se dispara el plot twist de Ditto (Nv. 40 en Año 2)
    fake_manager = AsyncMock()
    with (
        patch.object(poke_api, "fetch_pokemon_data", side_effect=_fake_ditto_fetch),
        patch("backend.modes.subasta_pokemon.handler.save_game_session"),
        patch.object(mode, "_broadcast_subasta_state", new=AsyncMock()),
    ):
        asyncio.run(mode.handle_action(session, "bob", "subasta_fold", {"action": "subasta_fold"}, None, fake_manager))

    # Alice (ganadora) ve a Ditto con Imposter + Timid + Nv. 40 + ditto_reveal
    alice_won = mode.get_player_sync_state(session, "alice")["current_auction"]
    assert alice_won["ditto_revealed"] is True
    assert alice_won["pokemon"]["name"] == "Ditto"
    assert alice_won["pokemon"]["ability"] == "Imposter"
    assert alice_won["pokemon"]["ability_slot"] == 3
    assert alice_won["pokemon"]["nature"] == "Timid"
    assert alice_won["pokemon"]["level"] == 40
    assert alice_won["pokemon"]["selected_moves"] == ["Transform"]
    assert alice_won["ditto_reveal"]["disguised_name"] == "Charizard"
    assert alice_won["ditto_reveal"]["disguised_image_url"] == "https://img/charizard.png"

    # Bob (no ganador) NO recibe spoiler antes de que Alice elija Mostrar u Ocultar
    bob_waiting = mode.get_player_sync_state(session, "bob")["current_auction"]
    assert bob_waiting["ditto_revealed"] is False
    assert "ditto_reveal" not in bob_waiting
    assert bob_waiting["pokemon"]["name"] == "Charizard"

    # 3. Alice elige "Mostrar gratis" (keep_secret=False) -> ahora Bob TAMBIÉN ve el reveal de Ditto
    with (
        patch("backend.modes.subasta_pokemon.handler.save_game_session"),
        patch.object(mode, "_broadcast_subasta_state", new=AsyncMock()),
        patch.object(mode, "_advance_after_reveal_delay", new=AsyncMock()),
    ):
        asyncio.run(
            mode.handle_action(
                session,
                "alice",
                "subasta_secret_choice",
                {"action": "subasta_secret_choice", "keep_secret": False},
                None,
                fake_manager,
            )
        )

    bob_public = mode.get_player_sync_state(session, "bob")["current_auction"]
    assert bob_public["publicly_revealed"] is True
    assert bob_public["ditto_revealed"] is True
    assert bob_public["pokemon"]["name"] == "Ditto"
    assert bob_public["ditto_reveal"]["disguised_name"] == "Charizard"

    # Alice recibió a Ditto en su equipo
    alice_team = session["subasta"]["players"]["alice"]["pokemon"]
    assert len(alice_team) == 1
    assert alice_team[0]["name"] == "Ditto"
    assert alice_team[0]["ability"] == "Imposter"
    assert alice_team[0]["nature"] == "Timid"
    assert alice_team[0]["level"] == 40
    assert alice_team[0]["is_hidden"] is False


def test_ditto_impostor_respects_year_3_level_and_preserves_shiny():
    session = _make_ditto_session(year=3)
    auction = session["subasta"]["current_auction"]
    auction["pokemon"]["is_shiny"] = True

    with patch.object(poke_api, "fetch_pokemon_data", side_effect=_fake_ditto_fetch):
        triggered = asyncio.run(maybe_trigger_ditto_impostor_reveal(auction, level_cap=100))

    assert triggered is True
    assert auction["pokemon"]["name"] == "Ditto"
    assert auction["pokemon"]["level"] == 100
    assert auction["pokemon"]["ability"] == "Imposter"
    assert auction["pokemon"]["nature"] == "Timid"
    assert auction["pokemon"]["is_shiny"] is True
    assert auction["pokemon"]["image_url"] == "https://img/ditto-shiny.png"
