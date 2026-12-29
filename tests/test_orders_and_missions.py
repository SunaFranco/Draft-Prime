import unittest
from unittest.mock import patch

from backend.modes.subasta_pokemon import orders_data, orders_engine, events_data
from backend.modes.subasta_pokemon.handler import (
    SubastaPokemonMode,
    get_player_shop_item_price,
    resolve_farming_phase,
)


class DummyManager:
    def __init__(self):
        self.sent_personal = []
        self.broadcasts = []

    async def send_personal(self, websocket, data):
        self.sent_personal.append((websocket, data))

    async def send_personal_to_user(self, session_id, username, data):
        self.sent_personal.append((username, data))

    async def broadcast(self, session_id, data):
        self.broadcasts.append((session_id, data))


def fake_fetch_pokemon(name_or_id: str, level_cap: int = 20) -> dict:
    clean = str(name_or_id).replace("-disguised", "").replace("-incarnate", "").title()
    return {
        "id": 999,
        "name": clean,
        "types": ["Dragon", "Flying"] if "rayquaza" in str(name_or_id).lower() else ["Grass"],
        "ability": "MockAbility",
        "nature": "Adamant",
        "level": level_cap,
        "stats": {"hp": 100, "attack": 100, "defense": 100, "special-attack": 100, "special-defense": 100, "speed": 100},
        "moves": ["Tackle"],
        "image_url": "",
    }


class TestOrdersAndMissionsV2(unittest.IsolatedAsyncioTestCase):

    def _build_session(self, players=("Ash", "Gary", "Misty")):
        session = {
            "id": "sess_v2_test",
            "host": players[0],
            "mode": "subasta_pokemon",
            "players": [{"username": u, "connected": True} for u in players],
            "mode_config": {
                "starting_money": 1000000,
                "year_starting_money": {1: 1000000, 2: 1000000, 3: 1000000},
                "year_pools": {
                    1: {"normal": 4, "mega": 0, "legendary": 0},
                    2: {"normal": 2, "mega": 1, "legendary": 0},
                    3: {"normal": 2, "mega": 1, "legendary": 1},
                },
                "year_event_counts": {
                    1: {"positive": 2, "neutral": 1, "negative": 1},
                    2: {"positive": 2, "neutral": 1, "negative": 1},
                    3: {"positive": 1, "neutral": 1, "negative": 1},
                },
            },
        }
        mode = SubastaPokemonMode()
        mode.start_game(session)
        return mode, session

    def _assign_order(self, subasta_state, username, order_key, mission_id, marked_rival=None):
        p_ord = subasta_state["orders_system"]["players"][username]
        if order_key not in p_ord["draft_offers"]:
            p_ord["draft_offers"][0] = order_key
        ok, msg = orders_engine.select_order_and_mission(
            subasta_state, username, order_key, mission_id, marked_rival=marked_rival
        )
        self.assertTrue(ok, msg)

    def test_draft_offers_and_selection_rules(self):
        _, session = self._build_session(("Ash", "Gary"))
        subasta = session["subasta"]
        self.assertTrue(subasta["orders_system"]["enabled"])
        self.assertTrue(subasta["orders_system"]["draft_active"])

        ash_offers = subasta["orders_system"]["players"]["Ash"]["draft_offers"]
        self.assertEqual(len(ash_offers), 3)
        self.assertEqual(len(set(ash_offers)), 3)

        # Envidia sin Rival Marcado debe fallar
        subasta["orders_system"]["players"]["Ash"]["draft_offers"] = ["envidia", "soberbia", "ira"]
        ok, _ = orders_engine.select_order_and_mission(subasta, "Ash", "envidia", "envidia_hurto_maestro", None)
        self.assertFalse(ok)

        # Con Rival Marcado debe pasar
        ok, _ = orders_engine.select_order_and_mission(subasta, "Ash", "envidia", "envidia_hurto_maestro", "Gary")
        self.assertTrue(ok)
        # Todavía falta Gary -> draft_active sigue True
        self.assertTrue(subasta["orders_system"]["draft_active"])

        self._assign_order(subasta, "Gary", "soberbia", "soberbia_ojo_clinico")
        # Ambos confirmaron -> draft_active pasa a False
        self.assertFalse(subasta["orders_system"]["draft_active"])

    def test_visibility_passives_soberbia_avaricia_envidia(self):
        mode, session = self._build_session(("Ash", "Gary", "Misty"))
        subasta = session["subasta"]
        self._assign_order(subasta, "Ash", "soberbia", "soberbia_ojo_clinico")
        self._assign_order(subasta, "Gary", "avaricia", "avaricia_derrochador")
        self._assign_order(subasta, "Misty", "envidia", "envidia_espejo_tipos", marked_rival="Gary")

        # Gary tiene un Pokémon oculto y un objeto en mochila
        subasta["players"]["Gary"]["pokemon"].append({"name": "Garchomp", "types": ["Dragon", "Ground"], "is_hidden": True})
        subasta["players"]["Gary"]["items"] = {"Leftovers": 1}
        subasta["current_auction"] = {
            "pokemon": {"name": "Charizard", "types": ["Fire", "Flying"]},
            "base_price": 50000,
            "current_bid": 50000,
            "buyout_price": 250000,
            "reveal_price": 125000,
            "hints": {"primary_type": "Fire", "secondary_type": None, "ability": None, "nature": None},
            "folded_players": [],
            "no_touch_players": [],
        }

        # 1. Soberbia (Ash) ve el 2do tipo de inmediato Y ve el Pokémon oculto de Gary, pero NO el dinero de Gary
        ash_view = mode.get_player_sync_state(session, "Ash")
        self.assertEqual(ash_view["current_auction"]["hints"]["secondary_type"], "Flying")
        self.assertEqual(ash_view["all_players"]["Gary"]["pokemon"][0]["name"], "Garchomp")
        self.assertTrue(ash_view["all_players"]["Gary"]["money_hidden"])
        self.assertIsNone(ash_view["all_players"]["Gary"]["money"])

        # 2. Avaricia (Gary) ve el dinero de TODOS los jugadores, pero NO ve Pokémon ocultos ajenos
        gary_view = mode.get_player_sync_state(session, "Gary")
        self.assertFalse(gary_view["all_players"]["Ash"]["money_hidden"])
        self.assertEqual(gary_view["all_players"]["Ash"]["money"], 1000000)
        self.assertIsNone(gary_view["current_auction"]["hints"]["secondary_type"])

        # 3. Envidia (Misty) ve la mochila de su Rival Marcado (Gary) y recibe 20% descuento en Leftovers
        misty_view = mode.get_player_sync_state(session, "Misty")
        self.assertEqual(misty_view["all_players"]["Gary"]["items"], {"Leftovers": 1})
        self.assertTrue(misty_view["all_players"]["Ash"]["items_hidden"])
        discounted = get_player_shop_item_price(subasta["players"]["Misty"], "Leftovers", 2, subasta, "Misty")
        self.assertEqual(discounted, 160000)  # 200K * 0.80 = 160K

    def test_ira_dynamic_buyout_pricing(self):
        _, session = self._build_session(("Ash", "Gary", "Misty"))
        subasta = session["subasta"]
        self._assign_order(subasta, "Ash", "ira", "ira_furia_compulsiva")
        self._assign_order(subasta, "Gary", "soberbia", "soberbia_ojo_clinico")
        self._assign_order(subasta, "Misty", "gula", "gula_ludopatia")

        # Ash último -> -30%
        subasta["standings"] = [
            {"username": "Gary", "points": 9},
            {"username": "Misty", "points": 6},
            {"username": "Ash", "points": 1},
        ]
        price_last, _ = orders_engine.calculate_player_buyout_price(subasta, "Ash", 200000)
        self.assertEqual(price_last, 140000)

        # Ash media tabla -> -15%
        subasta["standings"] = [
            {"username": "Gary", "points": 9},
            {"username": "Ash", "points": 5},
            {"username": "Misty", "points": 1},
        ]
        price_mid, _ = orders_engine.calculate_player_buyout_price(subasta, "Ash", 200000)
        self.assertEqual(price_mid, 170000)

        # Ash primero -> +15%
        subasta["standings"] = [
            {"username": "Ash", "points": 9},
            {"username": "Gary", "points": 5},
            {"username": "Misty", "points": 1},
        ]
        price_first, _ = orders_engine.calculate_player_buyout_price(subasta, "Ash", 200000)
        self.assertEqual(price_first, 230000)

    def test_lujuria_splicer_discount_and_gula_roulette_discount(self):
        _, session = self._build_session(("Ash", "Gary"))
        subasta = session["subasta"]
        self._assign_order(subasta, "Ash", "lujuria", "lujuria_variedad")
        self._assign_order(subasta, "Gary", "gula", "gula_ludopatia")

        # Lujuria: DNA Splicers ya reclamado gratis en Año 1 -> cuesta 25K en vez de 50K (-50%)
        subasta["players"]["Ash"]["free_dna_splicers_claimed_years"] = [1]
        splicer_price = get_player_shop_item_price(subasta["players"]["Ash"], "DNA Splicers", 1, subasta, "Ash")
        self.assertEqual(splicer_price, 25000)

        # Gula: Ruleta Choice base 150K -> -15% = 127500
        roulette_price = get_player_shop_item_price(subasta["players"]["Gary"], "Ruleta Choice", 2, subasta, "Gary")
        self.assertEqual(roulette_price, 127500)

    @patch("backend.modes.subasta_pokemon.orders_engine.poke_api.fetch_pokemon_data", side_effect=fake_fetch_pokemon)
    @patch("backend.modes.subasta_pokemon.handler.save_game_session")
    async def test_1_of_3_events_exclusive_guarantee_and_consumption(self, mock_save, mock_fetch):
        mode, session = self._build_session(("Ash", "Gary"))
        manager = DummyManager()
        subasta = session["subasta"]
        self._assign_order(subasta, "Ash", "avaricia", "avaricia_derrochador")
        self._assign_order(subasta, "Gary", "pereza", "pereza_apatia")

        # Iniciar eventos Año 1 (2 positivos, 1 neutral, 1 negativo)
        subasta["event_category_schedules"] = {
            1: {
                "Ash": ["positive", "positive", "neutral", "negative"],
                "Gary": ["positive", "positive", "neutral", "negative"],
            }
        }
        mode._start_year_events(subasta, 3)

        # Turno 1 (positive): Ash DEBE ver "ev_avaricia_pos" entre sus 3 opciones
        ash_choices_t1 = subasta["current_turn_event_choices"]["Ash"]
        self.assertEqual(len(ash_choices_t1), 3)
        self.assertTrue(any(ev["id"] == "ev_avaricia_pos" for ev in ash_choices_t1))

        # Ash elige su evento exclusivo positivo (Fiebre del Oro)
        await mode.handle_action(
            session, "Ash", "subasta_choose_turn_event", {"event_id": "ev_avaricia_pos"}, "ws_ash", manager
        )
        self.assertTrue(subasta["orders_system"]["players"]["Ash"]["exclusive_events_used"]["positive"])
        await mode.handle_action(
            session, "Ash", "subasta_resolve_order_event", {}, "ws_ash", manager
        )
        self.assertEqual(subasta["players"]["Ash"]["money"], 1080000)

        # Gary (Pereza) salta el evento positivo y cobra +$25K
        await mode.handle_action(
            session, "Gary", "subasta_skip_turn_event", {}, "ws_gary", manager
        )
        self.assertEqual(subasta["players"]["Gary"]["money"], 1025000)
        self.assertEqual(subasta["orders_system"]["players"]["Gary"]["metrics"]["positive_events_skipped"], 1)

        # Ahora estamos en Turno 2 (positive):
        # Ash YA consumió su exclusivo positivo -> NO debe volver a salirle ev_avaricia_pos
        ash_choices_t2 = subasta["current_turn_event_choices"]["Ash"]
        self.assertFalse(any(ev["id"] == "ev_avaricia_pos" for ev in ash_choices_t2))

        # Gary saltó sin elegir su exclusivo -> SÍ debe seguir saliendo ev_pereza_pos
        gary_choices_t2 = subasta["current_turn_event_choices"]["Gary"]
        self.assertTrue(any(ev["id"] == "ev_pereza_pos" for ev in gary_choices_t2))

    @patch("backend.modes.subasta_pokemon.orders_engine.poke_api.fetch_pokemon_data", side_effect=fake_fetch_pokemon)
    @patch("backend.modes.subasta_pokemon.handler.save_game_session")
    @patch("backend.modes.subasta_pokemon.handler.get_items_by_zone_from_db", return_value=["Leftovers"])
    async def test_pereza_farming_and_dual_reward_mascot_then_legendary_year3(self, mock_db, mock_save, mock_fetch):
        mode, session = self._build_session(("Ash", "Gary"))
        subasta = session["subasta"]
        self._assign_order(subasta, "Ash", "pereza", "pereza_total")
        self._assign_order(subasta, "Gary", "soberbia", "soberbia_ojo_clinico")

        # Ash tiene 3 Pokémon y decide NO mandar ninguno a farmear (Pereza Total en Año 1)
        subasta["players"]["Ash"]["pokemon"] = [
            {"name": "Pikachu", "types": ["Electric"], "level": 20},
            {"name": "Charmander", "types": ["Fire"], "level": 20},
            {"name": "Squirtle", "types": ["Water"], "level": 20},
        ]
        subasta["current_stage"] = 5
        subasta["farming_phase"] = {
            "year": 1,
            "status": "planning",
            "assignments": {"Ash": {}, "Gary": {}},
            "confirmed": ["Ash", "Gary"],
            "results": {},
        }

        resolve_farming_phase(subasta)

        # Pereza gana 3 * $15K ($45K) + Bono Pereza Total Año 1 ($40K) = +$85K
        self.assertEqual(subasta["players"]["Ash"]["money"], 1085000)

        # Como completó la misión "pereza_total" en Año 1:
        # 1. Recibe INMEDIATAMENTE a la Mascota (Slaking)
        # 2. NO recibe todavía al Legendario (Darkrai) porque estamos en Año 1
        ash_order = subasta["orders_system"]["players"]["Ash"]
        self.assertTrue(ash_order["mission_completed"])
        self.assertTrue(ash_order["mascot_claimed"])
        self.assertFalse(ash_order["legendary_claimed"])
        poke_names = [p["name"] for p in subasta["players"]["Ash"]["pokemon"]]
        self.assertIn("Slaking", poke_names)
        self.assertNotIn("Darkrai", poke_names)

        # Al avanzar al Año 3 (desde etapa 9), recibe automáticamente a Darkrai (Lv. 100)
        subasta["current_stage"] = 9
        subasta["current_year"] = 2
        with patch("backend.modes.subasta_pokemon.handler.init_subasta_round", return_value=None):
            await mode._advance_year_from_farming(session, subasta)

        self.assertTrue(ash_order["legendary_claimed"])
        poke_names_y3 = [p["name"] for p in subasta["players"]["Ash"]["pokemon"]]
        self.assertIn("Darkrai", poke_names_y3)
        darkrai = next(p for p in subasta["players"]["Ash"]["pokemon"] if p["name"] == "Darkrai")
        self.assertEqual(darkrai["level"], 100)

    @patch("backend.modes.subasta_pokemon.orders_engine.poke_api.fetch_pokemon_data", side_effect=fake_fetch_pokemon)
    @patch("backend.modes.subasta_pokemon.handler.save_game_session")
    async def test_master_ball_free_buyout_and_negative_auction_constraints(self, mock_save, mock_fetch):
        mode, session = self._build_session(("Ash", "Gary", "Misty"))
        manager = DummyManager()
        subasta = session["subasta"]
        self._assign_order(subasta, "Ash", "envidia", "envidia_hurto_maestro", marked_rival="Gary")
        self._assign_order(subasta, "Gary", "pereza", "pereza_inercia")
        self._assign_order(subasta, "Misty", "gula", "gula_ludopatia")

        subasta["current_auction"] = {
            "pokemon": {"name": "Dragonite", "types": ["Dragon", "Flying"], "level": 20},
            "base_price": 50000,
            "current_bid": 50000,
            "high_bidder": "Gary",
            "assigned_player": "Gary",
            "previous_bidder": None,
            "bid_history": [{"username": "Gary", "amount": 50000}],
            "player_last_bid_index": {},
            "folded_players": [],
            "no_touch_players": [],
            "huelga_blocked_players": [],
            "buyout_price": 250000,
            "reveal_price": 125000,
            "hint_thresholds": {"primary_type": 50000, "secondary_type": 85000, "reveal": 125000, "ability": 165000, "nature": 205000},
            "hints": {},
            "finished": False,
            "winner": None,
            "awaiting_secret_choice": False,
            "phase_tier": "normal",
        }

        # 1. Envidia Negativo (Complejo de Inferioridad): Ash no puede contrapujar a Gary (Rival Marcado)
        subasta["orders_system"]["players"]["Ash"]["no_counterbid_rival_year"] = 1
        subasta["current_auction"]["no_counterbid_rival_players"] = ["Ash"]
        err = orders_engine.validate_order_bid_rules(subasta, "Ash", subasta["current_auction"], 55000)
        self.assertIsNotNone(err)
        self.assertIn("Complejo de Inferioridad", err)

        # 2. Pereza Negativo (Apatía Extrema): Gary puja -> no puede volver a pujar hasta que Ash y Misty pujen
        subasta["orders_system"]["players"]["Gary"]["apatia_extrema_year"] = 1
        subasta["current_auction"]["player_last_bid_index"]["Gary"] = 0
        # Misty puja -> todavía falta Ash
        orders_engine.on_auction_lot_bid_placed(subasta, "Misty", subasta["current_auction"], 55000)
        subasta["current_auction"]["high_bidder"] = "Misty"
        err_apatia = orders_engine.validate_order_bid_rules(subasta, "Gary", subasta["current_auction"], 60000)
        self.assertIsNotNone(err_apatia)
        self.assertIn("Apatía Extrema", err_apatia)

        # 3. Master Ball compra directa GRATIS para Misty
        subasta["players"]["Misty"]["items"] = {"Master Ball": 1}
        money_before = subasta["players"]["Misty"]["money"]
        await mode.handle_action(
            session, "Misty", "subasta_buyout", {"use_master_ball": True}, "ws_misty", manager
        )
        self.assertEqual(subasta["current_auction"]["winner"], "Misty")
        self.assertEqual(subasta["current_auction"]["current_bid"], 0)
        self.assertTrue(subasta["current_auction"]["used_master_ball"])
        self.assertEqual(subasta["players"]["Misty"]["items"].get("Master Ball", 0), 0)

        with patch.object(mode, "_advance_auction_flow", return_value=None):
            await mode.handle_action(
                session, "Misty", "subasta_secret_choice", {"keep_secret": True}, "ws_misty", manager
            )
        self.assertEqual(subasta["players"]["Misty"]["money"], money_before)

    def test_exact_dual_type_mirror_and_18_types_helpers(self):
        rival_box = [
            {"name": "Charizard", "types": ["Fire", "Flying"]},
            {"name": "Garchomp", "types": ["Dragon", "Ground"]},
        ]
        # Solo compartir 1 tipo (Fire/Water vs Fire/Flying) NO cuenta
        my_box = [
            {"name": "Volcanion", "types": ["Fire", "Water"]},
            {"name": "Talonflame", "types": ["Flying", "Fire"]},  # Ambos tipos exactos!
            {"name": "Flygon", "types": ["Ground", "Dragon"]},     # Ambos tipos exactos!
        ]
        self.assertEqual(orders_data.count_exact_dual_type_mirrors(my_box, rival_box), 2)

        # Verificar conteo de los 18 tipos
        full_box = [
            {"types": ["Normal", "Fire"]}, {"types": ["Water", "Grass"]},
            {"types": ["Electric", "Ice"]}, {"types": ["Fighting", "Poison"]},
            {"types": ["Ground", "Flying"]}, {"types": ["Psychic", "Bug"]},
            {"types": ["Rock", "Ghost"]}, {"types": ["Dragon", "Steel"]},
            {"types": ["Dark", "Fairy"]},
        ]
        self.assertEqual(orders_data.count_unique_types_in_box(full_box), 18)

    @patch("backend.modes.subasta_pokemon.handler.save_game_session")
    async def test_gula_reroll_gloton(self, mock_save):
        mode, session = self._build_session(("Ash", "Gary"))
        manager = DummyManager()
        subasta = session["subasta"]
        self._assign_order(subasta, "Ash", "gula", "gula_ludopatia")
        self._assign_order(subasta, "Gary", "ira", "ira_furia_compulsiva")

        subasta["current_stage"] = 12
        subasta["current_year"] = 3
        with patch("backend.modes.subasta_pokemon.handler.random.random", return_value=0.99):
            await mode.handle_action(
                session, "Ash", "subasta_shop_buy", {"item_name": "Ruleta Choice"}, "ws_ash", manager
            )
        pending = subasta["orders_system"]["players"]["Ash"]["pending_roulette_reroll"]
        self.assertIsNotNone(pending)
        first_item = pending["reward_name"]
        self.assertEqual(subasta["players"]["Ash"]["items"].get(first_item, 0), 1)

        # Ejecutar Re-roll Glotón (uso 1/2 en Año 3) -> devuelve 1er ítem y da otro distinto gratis
        await mode.handle_action(
            session, "Ash", "subasta_reroll_roulette", {}, "ws_ash", manager
        )
        self.assertIsNone(subasta["orders_system"]["players"]["Ash"]["pending_roulette_reroll"])
        self.assertEqual(subasta["players"]["Ash"]["items"].get(first_item, 0), 0)
        remaining_items = [k for k, v in subasta["players"]["Ash"]["items"].items() if v > 0]
        self.assertEqual(len(remaining_items), 1)
        self.assertNotEqual(remaining_items[0], first_item)
        self.assertEqual(orders_engine.get_gula_rerolls_remaining(subasta, "Ash"), 1)

        # Segundo Re-roll Glotón (uso 2/2 en Año 3)
        with patch("backend.modes.subasta_pokemon.handler.random.random", return_value=0.99):
            await mode.handle_action(
                session, "Ash", "subasta_shop_buy", {"item_name": "Ruleta Choice"}, "ws_ash", manager
            )
        self.assertIsNotNone(subasta["orders_system"]["players"]["Ash"]["pending_roulette_reroll"])
        await mode.handle_action(
            session, "Ash", "subasta_reroll_roulette", {}, "ws_ash", manager
        )
        self.assertEqual(orders_engine.get_gula_rerolls_remaining(subasta, "Ash"), 0)

        # Tercera compra en el mismo año -> ya NO habilita Re-roll Glotón
        with patch("backend.modes.subasta_pokemon.handler.random.random", return_value=0.99):
            await mode.handle_action(
                session, "Ash", "subasta_shop_buy", {"item_name": "Ruleta Choice"}, "ws_ash", manager
            )
        self.assertIsNone(subasta["orders_system"]["players"]["Ash"]["pending_roulette_reroll"])

    def test_avaricia_usury_debt_embargo_and_interest(self):
        _, session = self._build_session(("Ash", "Gary"))
        subasta = session["subasta"]
        self._assign_order(subasta, "Ash", "avaricia", "avaricia_ahorrador")
        self._assign_order(subasta, "Gary", "soberbia", "soberbia_ojo_clinico")

        # Ash acepta Préstamo Usurero (+$200K ahora, debe $250K en Año 2)
        ev = orders_data.get_order_exclusive_event("avaricia", "neutral")
        ok, _ = orders_engine.apply_order_exclusive_event(subasta, "Ash", ev, {"accept": True})
        self.assertTrue(ok)
        self.assertEqual(subasta["players"]["Ash"]["money"], 1200000)

        # Ash gasta casi todo y queda con $50K y 2 Leftovers ($200K c/u -> embargados a $100K c/u = $200K)
        subasta["players"]["Ash"]["money"] = 50000
        subasta["players"]["Ash"]["items"] = {"Leftovers": 2}

        orders_engine.on_year_transition(subasta, 1, 2, shop_prices={"Leftovers": 200000})
        # 7% de interés sobre 50K = +3500 -> $53500 en efectivo + embargo de 2 Leftovers ($200K) cubre $250K sin quedar en deuda
        self.assertGreaterEqual(subasta["players"]["Ash"]["money"], 0)
        self.assertEqual(len(subasta["players"]["Ash"]["items"]), 0)

    @patch("backend.modes.subasta_pokemon.handler.save_game_session")
    async def test_gula_bufe_gambling_emits_visual_roulette(self, mock_save):
        mode, session = self._build_session(("Ash", "Gary"))
        manager = DummyManager()
        subasta = session["subasta"]
        self._assign_order(subasta, "Ash", "gula", "gula_ludopatia")
        self._assign_order(subasta, "Gary", "soberbia", "soberbia_ojo_clinico")

        subasta["current_stage"] = 3
        subasta["current_turn_events"]["Ash"] = orders_data.get_order_exclusive_event("gula", "neutral")

        with patch("backend.modes.subasta_pokemon.orders_engine.random.random", return_value=0.70):
            await mode.handle_action(
                session, "Ash", "subasta_resolve_order_event", {}, "ws_ash", manager
            )

        roulette_msgs = [
            payload["data"]
            for target, payload in manager.sent_personal
            if target == "ws_ash" and payload.get("event") == "subasta_mystery_box_result"
        ]
        self.assertEqual(len(roulette_msgs), 1)
        data = roulette_msgs[0]
        self.assertEqual(data["box_name"], "🍔 Todo o Nada en el Bufé")
        self.assertEqual(len(data["pool"]), 4)
        self.assertEqual(data["reward"]["name"], "Master Ball")
        self.assertEqual(subasta["players"]["Ash"]["items"].get("Master Ball"), 1)

    @patch("backend.modes.subasta_pokemon.handler.save_game_session")
    async def test_pereza_free_ticket_consumed_on_paid_dna_splicer_and_year3_exclusive_filter(self, mock_save):
        mode, session = self._build_session(("Ash", "Gary"))
        manager = DummyManager()
        subasta = session["subasta"]
        self._assign_order(subasta, "Ash", "pereza", "pereza_total")
        self._assign_order(subasta, "Gary", "gula", "gula_ludopatia")

        # Ash ya reclamó el DNA Splicers gratis del Año 1 y tiene 1 cupón gratis de Pereza
        subasta["current_stage"] = 4
        subasta["current_year"] = 1
        subasta["players"]["Ash"]["free_dna_splicers_claimed_years"] = [1]
        subasta["orders_system"]["players"]["Ash"]["free_shop_item_tickets"] = 1

        await mode.handle_action(
            session, "Ash", "subasta_shop_buy", {"item_name": "DNA Splicers"}, "ws_ash", manager
        )
        # El cupón DEBE haberse consumido (no quedar infinito)
        self.assertEqual(subasta["orders_system"]["players"]["Ash"]["free_shop_item_tickets"], 0)
        self.assertEqual(subasta["players"]["Ash"]["items"].get("DNA Splicers"), 1)

        # Gula puede comprar Ruleta Inicial en Año 1 con descuento (-15% de 40K = 34K)
        with patch("backend.modes.subasta_pokemon.handler.random.random", return_value=0.99):
            await mode.handle_action(
                session, "Gary", "subasta_shop_buy", {"item_name": "Ruleta Inicial"}, "ws_gary", manager
            )
        self.assertEqual(subasta["players"]["Gary"]["money"], 1000000 - 34000)
        self.assertEqual(subasta["orders_system"]["players"]["Gary"]["metrics"]["roulettes_spun"], 1)

        # Eventos exclusivos que dependen de próximo año no se ofrecen en Año 3
        self.assertIsNone(orders_data.get_order_exclusive_event("avaricia", "neutral", year=3))
        self.assertIsNone(orders_data.get_order_exclusive_event("pereza", "neutral", year=3))
        self.assertIsNotNone(orders_data.get_order_exclusive_event("avaricia", "negative", year=3))
        self.assertIsNotNone(orders_data.get_order_exclusive_event("gula", "positive", year=3))


if __name__ == "__main__":
    unittest.main()
