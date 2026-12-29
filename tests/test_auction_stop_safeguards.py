import asyncio
from unittest.mock import AsyncMock, patch

from backend.modes.subasta_pokemon.handler import (
    SubastaPokemonMode,
    has_affordable_auction_bidder,
    init_subasta_round,
    setup_year_auction_phases,
)


def _make_fake_pokemon(name="Garchomp"):
    return {
        "name": name,
        "types": ["Dragon", "Ground"],
        "level": 15,
        "ability": "Rough Skin",
        "nature": "Jolly",
        "stats": {"hp": 108, "atk": 130, "def": 95, "spa": 80, "spd": 85, "spe": 102},
        "image_url": "https://example.com/garchomp.png",
        "moves": ["Earthquake", "Dragon Claw", "Swords Dance", "Protect"],
    }


def _make_session(money_by_player: dict, year_pools=None, extra_player_fields=None):
    players_meta = [
        {"username": u, "connected": True, "is_admin": i == 0}
        for i, u in enumerate(money_by_player.keys())
    ]
    subasta_players = {}
    for u, money in money_by_player.items():
        p = {
            "money": money,
            "pokemon": [],
            "items": {},
            "points": 0,
        }
        if extra_player_fields and u in extra_player_fields:
            p.update(extra_player_fields[u])
        subasta_players[u] = p

    subasta_state = {
        "current_stage": 2,
        "current_year": 1,
        "current_turn": 0,
        "starting_money": 200000,
        "year_starting_money": {1: 200000, 2: 200000, 3: 200000},
        "year_pools": year_pools or {1: {"normal": 4, "mega": 0, "legendary": 0}},
        "player_order": list(money_by_player.keys()),
        "players": subasta_players,
        "auction_turn_index": 0,
        "current_auction": {},
        "orders_system": {"enabled": False, "draft_active": False, "players": {}},
    }
    setup_year_auction_phases(subasta_state, 1)
    return {
        "id": "test-session-stop",
        "mode": "subasta_pokemon",
        "host": list(money_by_player.keys())[0],
        "players": players_meta,
        "subasta": subasta_state,
    }


def test_auto_closes_auction_and_advances_to_events_when_no_player_can_afford_base_price():
    mode = SubastaPokemonMode()
    session = _make_session({"alice": 45000, "bob": 10000})
    session["subasta"]["current_phase_rounds_completed"] = 2  # still 6 rounds left

    asyncio.run(mode._advance_auction_flow(session))

    subasta = session["subasta"]
    assert subasta["current_stage"] == 3  # Year 1 Events
    assert subasta["current_auction"] == {}
    assert "cerrada automáticamente" in (subasta.get("auction_closed_notice") or "")


def test_auto_skips_unaffordable_mega_phase_and_enters_events():
    mode = SubastaPokemonMode()
    session = _make_session(
        {"alice": 60000, "bob": 55000},
        year_pools={1: {"normal": 1, "mega": 1, "legendary": 0}},
    )
    # Mark Normal phase completed so flow advances to Mega ($80K base price)
    session["subasta"]["current_phase_rounds_completed"] = 2

    asyncio.run(mode._advance_auction_flow(session))

    subasta = session["subasta"]
    assert subasta["current_stage"] == 3
    assert subasta["current_auction"] == {}
    assert "cerrada automáticamente" in (subasta.get("auction_closed_notice") or "")


def test_a_deuda_active_is_accounted_for_in_affordability():
    session = _make_session(
        {"alice": 55000, "bob": 20000},
        extra_player_fields={"alice": {"a_deuda_active": True}},
    )
    # With A Deuda (+25%), $50K base costs $62.5K, so alice ($55K) cannot afford it.
    assert has_affordable_auction_bidder(session["subasta"], "normal") is False


def test_master_ball_holder_with_zero_money_not_auto_folded_when_someone_can_open():
    session = _make_session(
        {"alice": 100000, "bob": 0},
        extra_player_fields={"bob": {"items": {"Master Ball": 1}}},
    )

    with patch(
        "backend.modes.subasta_pokemon.poke_api.get_random_pokemon_from_tier",
        return_value=_make_fake_pokemon(),
    ):
        started = asyncio.run(init_subasta_round(session))

    assert started is True
    auction = session["subasta"]["current_auction"]
    assert auction["high_bidder"] == "alice"
    assert "bob" not in auction["folded_players"]
    assert auction["winner"] is None
    assert auction["awaiting_secret_choice"] is False


def test_host_manual_next_stage_from_auction_advances_cleanly_to_events():
    mode = SubastaPokemonMode()
    session = _make_session({"alice": 100000, "bob": 100000})
    session["subasta"]["current_auction"] = {
        "pokemon": _make_fake_pokemon(),
        "base_price": 50000,
        "current_bid": 50000,
        "high_bidder": "alice",
        "finished": False,
    }

    fake_manager = AsyncMock()
    fake_ws = AsyncMock()

    with patch("backend.modes.subasta_pokemon.handler.save_game_session"):
        handled = asyncio.run(
            mode.handle_action(
                session=session,
                username="alice",
                action="subasta_next_stage",
                message={"action": "subasta_next_stage"},
                websocket=fake_ws,
                manager=fake_manager,
            )
        )

    assert handled is True
    assert session["subasta"]["current_stage"] == 3
    assert session["subasta"]["current_auction"] == {}
