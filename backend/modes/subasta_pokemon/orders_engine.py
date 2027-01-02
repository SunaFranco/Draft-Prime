"""
backend/modes/subasta_pokemon/orders_engine.py

Motor de lógica de negocio para el Sistema de Órdenes, Pasivas, Farmeo,
Eventos 1-de-3, Seguimiento de Misiones y Entrega de Recompensas (Mascota + Legendario).
"""

import copy
import math
import random
from typing import Dict, List, Any, Optional, Tuple

from backend.modes.subasta_pokemon import orders_data, poke_api


def _round_to_5k(amount: float, minimum: int = 5000) -> int:
    val = max(minimum, int(round(amount)))
    return ((val + 4999) // 5000) * 5000


def _get_year_level_cap(year: int) -> int:
    if year == 1:
        return 20
    if year == 2:
        return 40
    return 100


def ensure_orders_system(subasta_state: dict) -> dict:
    """Asegura que exista la estructura orders_system (compatible con partidas previas)."""
    orders_sys = subasta_state.get("orders_system")
    if isinstance(orders_sys, dict):
        return orders_sys
    players = list(subasta_state.get("players", {}).keys())
    orders_sys = {
        "enabled": False,
        "draft_active": False,
        "players": {u: orders_data.create_empty_player_order_state([]) for u in players},
        "notifications": {},
    }
    subasta_state["orders_system"] = orders_sys
    return orders_sys


def init_orders_draft(subasta_state: dict) -> dict:
    """Inicializa el draft secreto de 3 Órdenes por jugador al inicio del Año 1."""
    players = list(subasta_state.get("player_order") or subasta_state.get("players", {}).keys())
    offers = orders_data.generate_order_draft_offers(players, offers_per_player=3)
    orders_sys = {
        "enabled": True,
        "draft_active": True,
        "players": {
            u: orders_data.create_empty_player_order_state(offers.get(u, []))
            for u in players
        },
        "notifications": {u: [] for u in players},
    }
    subasta_state["orders_system"] = orders_sys
    return orders_sys


def get_player_order_state(subasta_state: dict, username: str) -> Optional[dict]:
    orders_sys = subasta_state.get("orders_system")
    if not isinstance(orders_sys, dict):
        return None
    return orders_sys.get("players", {}).get(username)


def get_player_order_key(subasta_state: dict, username: str) -> Optional[str]:
    p_order = get_player_order_state(subasta_state, username)
    if not p_order or not p_order.get("confirmed"):
        return None
    return p_order.get("order_key")


def get_gula_rerolls_remaining(subasta_state: dict, username: str) -> int:
    """Devuelve cuántos Re-rolls Glotones le quedan a Gula en el año actual."""
    p_order = get_player_order_state(subasta_state, username)
    if not p_order or not p_order.get("confirmed") or p_order.get("order_key") != "gula":
        return 0
    current_year = str(int(subasta_state.get("current_year", 1)))
    used_map = p_order.get("gula_rerolls_used_by_year") or {}
    used = int(used_map.get(current_year, used_map.get(int(current_year), 0)) or 0)
    return max(0, orders_data.GULA_REROLLS_PER_YEAR - used)


def all_orders_confirmed(subasta_state: dict) -> bool:
    orders_sys = subasta_state.get("orders_system")
    if not isinstance(orders_sys, dict) or not orders_sys.get("enabled"):
        return True
    players = subasta_state.get("player_order") or list(subasta_state.get("players", {}).keys())
    if not players:
        return True
    p_states = orders_sys.get("players", {})
    return all(bool(p_states.get(u, {}).get("confirmed")) for u in players)


def select_order_and_mission(
    subasta_state: dict,
    username: str,
    order_key: str,
    mission_id: str,
    marked_rival: Optional[str] = None,
) -> Tuple[bool, str]:
    """Valida y registra la selección secreta de Orden y Misión de un jugador."""
    orders_sys = ensure_orders_system(subasta_state)
    p_state = orders_sys.get("players", {}).get(username)
    if not p_state:
        return False, "Jugador no encontrado en el sistema de Órdenes."
    if p_state.get("confirmed"):
        return False, "Ya confirmaste tu Orden y Misión."

    order_key = str(order_key or "").strip().lower()
    if order_key not in p_state.get("draft_offers", []):
        return False, "La Orden seleccionada no está entre tus 3 opciones ofrecidas."

    order_info = orders_data.get_order_info(order_key)
    mission_info = orders_data.get_order_mission(order_key, mission_id)
    if not order_info or not mission_info:
        return False, "La Misión seleccionada no corresponde a esa Orden."

    other_players = [u for u in subasta_state.get("players", {}) if u != username]
    if order_info.get("requires_marked_rival") and other_players:
        if not marked_rival or marked_rival not in other_players:
            return False, "La Orden de Envidia requiere elegir a un Rival Marcado válido."
        p_state["marked_rival"] = marked_rival
    else:
        p_state["marked_rival"] = None

    p_state["order_key"] = order_key
    p_state["mission_id"] = mission_id
    p_state["mission_target"] = int(mission_info.get("target", 1))
    p_state["mission_progress"] = 0
    p_state["confirmed"] = True

    if all_orders_confirmed(subasta_state):
        orders_sys["draft_active"] = False

    return True, f"Orden {order_info['sin']} y misión '{mission_info['name']}' confirmadas en secreto."


def add_order_notification(subasta_state: dict, username: str, message: str, kind: str = "info") -> None:
    orders_sys = ensure_orders_system(subasta_state)
    notifs = orders_sys.setdefault("notifications", {}).setdefault(username, [])
    notifs.append({"message": message, "kind": kind})
    if len(notifs) > 25:
        del notifs[:-25]


# ==============================================================================
# POSICIONES Y COMPRA DIRECTA (IRA)
# ==============================================================================

def get_player_standing_position(subasta_state: dict, username: str) -> Tuple[int, int]:
    """Devuelve (posición_1based, total_jugadores) según standings actuales."""
    standings = subasta_state.get("standings") or []
    if not standings:
        players = list(subasta_state.get("players", {}).keys())
        return (1, max(1, len(players)))

    sorted_rows = sorted(
        standings,
        key=lambda row: (-int(row.get("points", 0)), str(row.get("username", ""))),
    )
    total = len(sorted_rows)
    points_list = [int(r.get("points", 0)) for r in sorted_rows]

    # Si todos están empatados en puntos (ej. inicio Año 1), se considera media tabla
    if len(set(points_list)) == 1 and total >= 2:
        mid_rank = max(2, (total + 1) // 2) if total > 2 else 2
        return (mid_rank, total)

    for idx, row in enumerate(sorted_rows):
        if row.get("username") == username:
            # Manejar empates por puntaje
            my_pts = int(row.get("points", 0))
            if my_pts == max(points_list):
                return (1, total)
            if my_pts == min(points_list):
                return (total, total)
            return (idx + 1, total)
    return (1, total)


def calculate_player_buyout_price(
    subasta_state: dict,
    username: str,
    base_buyout_price: int,
) -> Tuple[int, Optional[str]]:
    """Calcula el precio de compra directa ajustado por la pasiva de Ira."""
    order_key = get_player_order_key(subasta_state, username)
    if order_key != "ira":
        return base_buyout_price, None

    rank, total = get_player_standing_position(subasta_state, username)
    if total <= 1:
        return base_buyout_price, None

    standings = subasta_state.get("standings") or []
    points_set = {int(r.get("points", 0)) for r in standings}
    if len(points_set) <= 1:
        # Empate total -> media tabla (-15%)
        return _round_to_5k(base_buyout_price * 0.85), "Ira (Media tabla: -15%)"

    if rank == 1:
        return _round_to_5k(base_buyout_price * 1.15), "Ira (1° lugar: +15%)"
    if rank == total:
        return _round_to_5k(base_buyout_price * 0.70), "Ira (Último lugar: -30%)"
    return _round_to_5k(base_buyout_price * 0.85), "Ira (Media tabla: -15%)"


# ==============================================================================
# MODIFICADORES DE TIENDA (LUJURIA, GULA, ENVIDIA, IMPUESTOS, PEREZA)
# ==============================================================================

def _player_has_item(player: dict, item_name: str) -> bool:
    items = player.get("items")
    if isinstance(items, dict) and int(items.get(item_name, 0)) > 0:
        return True
    if isinstance(items, list) and item_name in items:
        return True
    for poke in player.get("pokemon", []):
        if isinstance(poke, dict) and (poke.get("item") == item_name or poke.get("held_item") == item_name):
            return True
    return False


def calculate_order_shop_price(
    base_price: int,
    item_name: str,
    current_year: int,
    subasta_state: Optional[dict],
    username: Optional[str],
    is_roulette: bool = False,
) -> Tuple[int, List[str]]:
    """Aplica descuentos y recargos de Órdenes al precio de un objeto en la tienda."""
    if base_price <= 0 or not subasta_state or not username:
        return base_price, []

    p_order = get_player_order_state(subasta_state, username)
    if not p_order or not p_order.get("confirmed"):
        return base_price, []

    order_key = p_order.get("order_key")
    price = float(base_price)
    reasons: List[str] = []

    # Cupón gratuito de Pereza (Golpe de Suerte del Flojo) en objetos comunes no-ruleta
    if not is_roulette and int(p_order.get("free_shop_item_tickets", 0)) > 0:
        return 0, ["Cupón gratis de Pereza"]

    # Cupón de ruleta gratis de Gula (Banquete Pantagruélico)
    if is_roulette and int(p_order.get("free_roulette_tickets", 0)) > 0:
        return 0, ["Tirada gratis de Banquete"]

    # Lujuria: DNA Splicers 50% descuento
    if order_key == "lujuria" and item_name == "DNA Splicers":
        price *= (1.0 - orders_data.LUJURIA_SPLICER_DISCOUNT)
        reasons.append("Lujuria (-50% DNA Splicers)")

    # Gula: 15% descuento en Ruletas
    if order_key == "gula" and is_roulette:
        price *= (1.0 - orders_data.GULA_ROULETTE_DISCOUNT)
        reasons.append("Gula (-15% Ruletas)")

    # Envidia: 20% descuento en ítems que posea el Rival Marcado
    if order_key == "envidia":
        rival_name = p_order.get("marked_rival")
        rival_data = subasta_state.get("players", {}).get(rival_name) if rival_name else None
        if rival_data and _player_has_item(rival_data, item_name):
            price *= (1.0 - orders_data.ENVIA_RIVAL_SHOP_DISCOUNT)
            reasons.append(f"Envidia (-20% copia de {rival_name})")

    # Impuestos de eventos negativos (Avaricia Auditoría +10%, Gula Indigestión +25%)
    tax_year = p_order.get("shop_tax_multiplier_year")
    tax_mult = float(p_order.get("shop_tax_multiplier") or 1.0)
    if tax_year == int(current_year) and tax_mult > 1.0:
        price *= tax_mult
        pct = int(round((tax_mult - 1.0) * 100))
        reasons.append(f"Recargo de evento (+{pct}%)")

    final_price = max(0, int(round(price)))
    return final_price, reasons


# ==============================================================================
# VALIDACIONES Y HOOKS DE SUBASTA
# ==============================================================================

def validate_order_bid_rules(
    subasta_state: dict,
    username: str,
    auction: dict,
    bid_amount: int,
) -> Optional[str]:
    """Retorna mensaje de error si alguna restricción de Orden/Evento bloquea la puja."""
    p_order = get_player_order_state(subasta_state, username)
    if not p_order:
        return None
    current_year = int(subasta_state.get("current_year", 1))

    # 1. Envidia Negativo: Complejo de Inferioridad (primeras 4 rondas del próximo año sin contrapujar al Rival Marcado)
    if (
        username in (auction.get("no_counterbid_rival_players") or [])
        and p_order.get("marked_rival")
        and auction.get("high_bidder") == p_order.get("marked_rival")
    ):
        return (
            f"Complejo de Inferioridad: en esta ronda tienes prohibido contrapujar a tu "
            f"Rival Marcado ({p_order['marked_rival']})."
        )

    # 2. Pereza Neutral: Huelga de Brazos Caídos
    if username in auction.get("huelga_blocked_players", []):
        return "Huelga de Brazos Caídos: estás durmiendo durante la primera mitad de esta subasta."

    # 3. Pereza Negativo: Apatía Extrema (no volver a pujar hasta que todos los activos pujen 1 vez)
    if p_order.get("apatia_extrema_year") == current_year:
        last_bid_idx_map = auction.get("player_last_bid_index") or {}
        if username in last_bid_idx_map:
            last_idx = last_bid_idx_map[username]
            bid_history = auction.get("bid_history") or []
            bidders_since = {entry["username"] for entry in bid_history[last_idx + 1:]}
            folded = set(auction.get("folded_players") or [])
            no_touch = set(auction.get("no_touch_players") or [])
            other_active = [
                u for u in subasta_state.get("player_order", [])
                if u != username and u not in folded and u not in no_touch
            ]
            missing = [u for u in other_active if u not in bidders_since]
            if missing:
                return (
                    f"Apatía Extrema: no puedes volver a pujar hasta que todos los jugadores activos "
                    f"pujen al menos una vez desde tu última oferta (faltan: {', '.join(missing)})."
                )

    # 4. Ira Negativo: Furia Descontrolada (incremento mínimo $20K en la 1ª subasta que pujes)
    if p_order.get("furia_descontrolada_year") == current_year:
        diff = bid_amount - int(auction.get("current_bid", 0))
        if diff < 20000:
            return "Furia Descontrolada: en esta subasta tu incremento mínimo de puja es de $20K."

    return None


def validate_order_fold_rules(subasta_state: dict, username: str, auction: dict) -> Optional[str]:
    """Valida si el jugador tiene prohibido retirarse (Furia Descontrolada)."""
    p_order = get_player_order_state(subasta_state, username)
    if not p_order:
        return None
    current_year = int(subasta_state.get("current_year", 1))
    if (
        p_order.get("furia_descontrolada_year") == current_year
        and p_order.get("furia_descontrolada_lot_active")
    ):
        reveal_price = int(auction.get("reveal_price") or 0)
        current_bid = int(auction.get("current_bid") or 0)
        if current_bid < reveal_price:
            return (
                f"Furia Descontrolada: no puedes retirarte hasta que la puja alcance al menos "
                f"el precio de revelación (${reveal_price // 1000}K)."
            )
    return None


def on_auction_lot_bid_placed(subasta_state: dict, username: str, auction: dict, bid_amount: int) -> None:
    """Registra historial de pujas para Duelo a Muerte, Apatía Extrema y Furia Descontrolada."""
    prev_bidder = auction.get("high_bidder")
    if prev_bidder and prev_bidder != username:
        auction["previous_bidder"] = prev_bidder

    history = auction.setdefault("bid_history", [])
    history.append({"username": username, "amount": bid_amount})
    idx_map = auction.setdefault("player_last_bid_index", {})
    idx_map[username] = len(history) - 1

    p_order = get_player_order_state(subasta_state, username)
    current_year = int(subasta_state.get("current_year", 1))
    if p_order and p_order.get("furia_descontrolada_year") == current_year:
        p_order["furia_descontrolada_lot_active"] = True


def on_auction_lot_won(
    subasta_state: dict,
    winner: str,
    auction: dict,
    won_pokemon: dict,
    was_buyout: bool = False,
    used_master_ball: bool = False,
) -> List[str]:
    """Aplica efectos de Órdenes/Eventos al adjudicarse un lote de subasta y actualiza métricas."""
    logs: List[str] = []
    current_year = int(subasta_state.get("current_year", 1))
    winner_player = subasta_state["players"].get(winner)
    winner_order = get_player_order_state(subasta_state, winner)

    final_bid = int(auction.get("current_bid") or 0)
    reveal_price = int(auction.get("reveal_price") or 0)
    was_unrevealed = (final_bid < reveal_price) and not was_buyout

    # Rastrear el lote más caro del año (para Soberbia: El Lote de Oro)
    year_max = subasta_state.setdefault("year_max_lot_record", {})
    prev_record = year_max.get(str(current_year))
    if not prev_record or final_bid > int(prev_record.get("bid", 0)):
        year_max[str(current_year)] = {"winner": winner, "bid": final_bid, "pokemon": won_pokemon.get("name")}

    if winner_order and winner_order.get("confirmed"):
        metrics = winner_order.setdefault("metrics", {})

        # Soberbia M1: Ojo Clínico (ganar sin revelar identidad)
        if was_unrevealed:
            metrics["unrevealed_auction_wins"] = int(metrics.get("unrevealed_auction_wins", 0)) + 1

        # Ira M1: Furia Compulsiva (comprar por Buyout)
        if was_buyout:
            metrics["buyout_purchases"] = int(metrics.get("buyout_purchases", 0)) + 1

        # Ira Positivo: Puño Furia -> equipa objeto ofensivo Tier S automáticamente
        if winner_order.get("puno_furia_pending"):
            winner_order["puno_furia_pending"] = False
            gift_item = random.choice(orders_data.IRA_OFFENSIVE_ITEMS)
            if not won_pokemon.get("item"):
                won_pokemon["item"] = gift_item
            else:
                inv = winner_player.setdefault("items", {})
                if isinstance(inv, dict):
                    inv[gift_item] = inv.get(gift_item, 0) + 1
                elif isinstance(inv, list):
                    inv.append(gift_item)
            msg = f"💥 Puño Furia: {won_pokemon.get('name', 'Pokémon')} recibió {gift_item} automáticamente."
            logs.append(msg)
            add_order_notification(subasta_state, winner, msg, "reward")

        # Lujuria Negativo: Fascinación Tóxica (multa $35K si no comparte tipo con caja previa)
        if winner_order.get("fascinacion_toxica_year") == current_year:
            existing_box = [p for p in winner_player.get("pokemon", []) if p is not won_pokemon]
            if existing_box:
                existing_types = {
                    str(t).strip().lower()
                    for p in existing_box
                    for t in (p.get("types") or [])
                    if t
                }
                won_types = {str(t).strip().lower() for t in (won_pokemon.get("types") or []) if t}
                if not existing_types.intersection(won_types):
                    winner_player["money"] = winner_player.get("money", 0) - 35000
                    msg = f"💋 Fascinación Tóxica: {won_pokemon.get('name')} no comparte tipo con tu caja (-$35K)."
                    logs.append(msg)
                    add_order_notification(subasta_state, winner, msg, "warning")

        # Ira Negativo: Furia Descontrolada se limpia tras terminar la primera subasta donde pujó
        if winner_order.get("furia_descontrolada_lot_active"):
            winner_order["furia_descontrolada_lot_active"] = False
            winner_order["furia_descontrolada_year"] = None

    # Limpiar Furia Descontrolada para cualquier jugador que haya participado en este lote
    orders_sys = subasta_state.get("orders_system") or {}
    for uname, p_ord in orders_sys.get("players", {}).items():
        if p_ord.get("furia_descontrolada_lot_active"):
            p_ord["furia_descontrolada_lot_active"] = False
            p_ord["furia_descontrolada_year"] = None

    # Ira Neutral: Duelo a Muerte ($50K del penúltimo postor al ganador)
    runner_up = auction.get("previous_bidder")
    if runner_up and runner_up != winner and runner_up in subasta_state.get("players", {}):
        runner_order = get_player_order_state(subasta_state, runner_up)
        duel_triggered = False
        if winner_order and winner_order.get("duelo_muerte_active"):
            winner_order["duelo_muerte_active"] = False
            duel_triggered = True
        elif runner_order and runner_order.get("duelo_muerte_active"):
            runner_order["duelo_muerte_active"] = False
            duel_triggered = True

        if duel_triggered:
            paid = min(50000, max(0, int(subasta_state["players"][runner_up].get("money", 0))))
            subasta_state["players"][runner_up]["money"] -= paid
            subasta_state["players"][winner]["money"] += paid
            msg = f"💥 Duelo a Muerte: {runner_up} perdió el duelo ante {winner} y pagó ${paid // 1000}K."
            logs.append(msg)
            add_order_notification(subasta_state, winner, msg, "reward")
            add_order_notification(subasta_state, runner_up, msg, "warning")

    # Evaluar misiones en tiempo real para todos los jugadores que pudieron actualizarse (ej. Espejo de Tipos, Variedad)
    evaluate_all_players_missions(subasta_state)
    return logs


def on_auction_phase_completed(subasta_state: dict) -> None:
    """Se ejecuta al finalizar una sub-fase de subasta (evaluar Ladrón de Cuotas, Inercia y Lote de Oro)."""
    tier = subasta_state.get("current_phase_tier", "normal")
    quota = int(subasta_state.get("current_phase_quota", 1) or 1)
    phase_won = subasta_state.get("phase_pokemon_won") or {}

    orders_sys = subasta_state.get("orders_system")
    if not isinstance(orders_sys, dict) or not orders_sys.get("enabled"):
        return

    for username, p_ord in orders_sys.get("players", {}).items():
        if not p_ord.get("confirmed"):
            continue
        won_count = int(phase_won.get(username, 0))
        metrics = p_ord.setdefault("metrics", {})

        # Envidia M3: El Ladrón de Cuotas (+3 Pokémon por encima de la cuota estándar)
        if won_count >= quota + 3:
            metrics["quota_overachieve_3"] = 1

        # Pereza M1: Inercia en la Subasta (mitad o menos de la cuota estándar, excluyendo megas/legendarios)
        if tier == "normal" and quota >= 2 and won_count <= (quota // 2):
            metrics["auction_half_or_less_quota"] = 1

    # Soberbia M3: El Lote de Oro (si ya concluyó la fase principal o año de subasta)
    current_year = int(subasta_state.get("current_year", 1))
    record = (subasta_state.get("year_max_lot_record") or {}).get(str(current_year))
    if record and record.get("winner"):
        w_ord = get_player_order_state(subasta_state, record["winner"])
        if w_ord and w_ord.get("confirmed") and w_ord.get("mission_id") == "soberbia_lote_oro":
            w_ord.setdefault("metrics", {})["most_expensive_lot_won"] = 1

    evaluate_all_players_missions(subasta_state)


# ==============================================================================
# FASE DE FARMEO: MINI-EFECTOS DE LAS 7 ÓRDENES
# ==============================================================================

def compute_farming_order_modifiers(
    subasta_state: dict,
    username: str,
    poke: dict,
    zone_key: str,
    affinity_count: int,
    success_chance: float,
    zone_poke_count: int,
    all_assignments: dict,
) -> Tuple[int, float, List[str]]:
    """Aplica los mini-efectos temáticos de Órdenes al cálculo de éxito en farmeo."""
    p_order = get_player_order_state(subasta_state, username)
    if not p_order or not p_order.get("confirmed"):
        return affinity_count, success_chance, []

    order_key = p_order.get("order_key")
    notes: List[str] = []

    # Soberbia: +1 afinidad garantizada en el Templo
    if order_key == "soberbia" and zone_key == "templo":
        new_aff = min(2, affinity_count + 1)
        if new_aff != affinity_count:
            affinity_count = new_aff
            success_chance = 1.0 if affinity_count >= 2 else 0.75
            notes.append("👑 Soberbia (+1 Afinidad en Templo)")

    # Envidia: +15% éxito si farmeas en la misma zona que tu Rival Marcado
    if order_key == "envidia":
        rival = p_order.get("marked_rival")
        rival_zones = all_assignments.get(rival, {}) if rival else {}
        if rival_zones.get(zone_key):
            success_chance = min(1.0, success_chance + 0.15)
            notes.append(f"🎭 Envidia (+15% copia zona de {rival})")

    # Ira: +25% éxito si el Pokémon participó en el último combate perdido, +10% si participó en el último ganado
    if order_key == "ira":
        lost_names = {str(n).lower() for n in (p_order.get("last_combat_lost_pokemon_names") or [])}
        won_names = {str(n).lower() for n in (p_order.get("last_combat_won_pokemon_names") or [])}
        poke_name = str(poke.get("name", "")).lower()
        if poke_name and poke_name in lost_names:
            success_chance = min(1.0, success_chance + 0.25)
            notes.append("💥 Ira (+25% Espíritu de Revancha)")
        elif poke_name and poke_name in won_names:
            success_chance = min(1.0, success_chance + 0.10)
            notes.append("💥 Ira (+10% Inercia Ganadora)")

    # Lujuria: +15% éxito mutuo si mandas 2 o más Pokémon a la misma zona
    if order_key == "lujuria" and zone_poke_count >= 2:
        success_chance = min(1.0, success_chance + 0.15)
        notes.append("💋 Lujuria (+15% Afinidad Seductora)")

    return affinity_count, success_chance, notes


# ==============================================================================
# EVENTOS EXCLUSIVOS DE ORDEN (RESOLUCIÓN)
# ==============================================================================

def apply_order_exclusive_event(
    subasta_state: dict,
    username: str,
    event: dict,
    payload: Optional[dict] = None,
    shop_prices: Optional[dict] = None,
) -> Tuple[bool, str]:
    """Ejecuta los efectos de los 21 Eventos Exclusivos de Orden."""
    payload = payload or {}
    player = subasta_state["players"].get(username)
    p_order = get_player_order_state(subasta_state, username)
    if not player or not p_order:
        return False, "Jugador u Orden no encontrados."

    ev_type = event.get("type")
    current_year = int(subasta_state.get("current_year", 1))
    next_year = current_year + 1
    metrics = p_order.setdefault("metrics", {})

    def _add_item(target_player: dict, item_name: str, qty: int = 1) -> None:
        inv = target_player.get("items")
        if isinstance(inv, list):
            normalized = {}
            for it in inv:
                if it:
                    normalized[str(it)] = normalized.get(str(it), 0) + 1
            inv = normalized
            target_player["items"] = inv
        elif not isinstance(inv, dict):
            inv = {}
            target_player["items"] = inv
        inv[item_name] = int(inv.get(item_name, 0)) + qty

    # --- SOBERBIA ---
    if ev_type == "order_vision_monarca":
        player["money"] = player.get("money", 0) + 75000
        metrics["events_and_farm_earned"] = int(metrics.get("events_and_farm_earned", 0)) + 75000
        # Pre-sortear el primer Pokémon del próximo año para revelarlo
        next_tier = "normal"
        seen_pokemon = list(subasta_state.get("seen_auction_pokemon") or [])
        preview_poke = poke_api.get_random_pokemon_from_tier(
            next_tier,
            next_year,
            _get_year_level_cap(next_year),
            excluded_names=seen_pokemon,
        )
        preview_key = poke_api.normalize_pool_exclusion_key(preview_poke, tier=next_tier)
        if preview_key:
            seen_list = subasta_state.setdefault("seen_auction_pokemon", [])
            if preview_key not in seen_list:
                seen_list.append(preview_key)
        subasta_state.setdefault("monarch_previews", {})[str(next_year)] = preview_poke
        p_order["monarch_vision_preview"] = preview_poke
        msg = (
            f"👑 Visión del Monarca: +$75K obtenidos. Primer Pokémon del Año {next_year}: "
            f"{preview_poke.get('name')} ({'/'.join(preview_poke.get('types', []))}, "
            f"Hab: {preview_poke.get('ability')}, Nat: {preview_poke.get('nature')})."
        )
        add_order_notification(subasta_state, username, msg, "reward")
        return True, msg

    if ev_type == "order_desafio_sangre_azul":
        rival = payload.get("target_username")
        rivals = [u for u in subasta_state.get("players", {}) if u != username]
        if not rival or rival not in rivals:
            rival = rivals[0] if rivals else None
        if rival:
            p_order["blood_challenge_rival"] = rival
            p_order["blood_challenge_year"] = next_year
            return True, f"👑 Desafío de Sangre Azul pactado contra {rival} para el inicio del Año {next_year}."
        return True, "👑 No había rivales disponibles para el desafío."

    if ev_type == "order_orgullo_cegador":
        p_order["blind_bidders_rounds_left"] = 3
        return True, "👑 Orgullo Cegador: durante las próximas 3 subastas no verás las identidades de quienes pujan."

    # --- AVARICIA ---
    if ev_type == "order_fiebre_oro":
        player["money"] = player.get("money", 0) + 80000
        metrics["events_and_farm_earned"] = int(metrics.get("events_and_farm_earned", 0)) + 80000
        p_order["interest_rate_override"] = orders_data.AVARICIA_GOLD_RUSH_INTEREST_RATE
        return True, "💰 Fiebre del Oro: +$80K recibidos y tu interés bancario sube al 20% para el próximo cambio de año."

    if ev_type == "order_prestamo_usurero":
        accept = payload.get("accept", True)
        if not accept:
            return True, "💰 Rechazaste el Préstamo Usurero."
        player["money"] = player.get("money", 0) + 200000
        p_order["pending_usury_debt"] = 250000
        p_order["usury_debt_year"] = next_year
        return True, f"💰 Préstamo Usurero: +$200K recibidos. Deberás devolver $250K al inicio del Año {next_year}."

    if ev_type == "order_auditoria_fiscal":
        loss = max(30000, int(round(max(0, player.get("money", 0)) * 0.15)))
        player["money"] = player.get("money", 0) - loss
        tax_target_year = current_year if current_year >= 3 else next_year
        p_order["shop_tax_multiplier_year"] = tax_target_year
        p_order["shop_tax_multiplier"] = 1.10
        return True, f"💰 Auditoría Fiscal: perdiste ${loss // 1000}K y tendrás +10% de recargo en la tienda del Año {tax_target_year}."

    # --- ENVIDIA ---
    if ev_type == "order_disfraz_imitador":
        target_user = payload.get("target_username")
        chosen_item = payload.get("item_name")
        if not chosen_item:
            # Buscar un ítem disponible de algún rival automáticamente si no se especificó
            for u, rp in subasta_state.get("players", {}).items():
                if u == username:
                    continue
                inv = rp.get("items")
                if isinstance(inv, dict) and inv:
                    chosen_item = next((k for k, v in inv.items() if int(v) > 0), None)
                elif isinstance(inv, list) and inv:
                    chosen_item = inv[0]
                if chosen_item:
                    target_user = u
                    break
        if chosen_item:
            _add_item(player, chosen_item, 1)
            metrics["successful_steals"] = int(metrics.get("successful_steals", 0)) + 1
            return True, f"🎭 Disfraz Imitador: copiaste gratis '{chosen_item}' de {target_user or 'un rival'}."
        # Si ningún rival tiene ítems, dar un objeto competitivo aleatorio
        fallback = random.choice(["Leftovers", "Life Orb", "Focus Sash"])
        _add_item(player, fallback, 1)
        metrics["successful_steals"] = int(metrics.get("successful_steals", 0)) + 1
        return True, f"🎭 Disfraz Imitador: los rivales no tenían objetos, encontraste '{fallback}'."

    if ev_type == "order_hurto_envidioso":
        rivals = [u for u in subasta_state.get("players", {}) if u != username]
        target_user = payload.get("target_username")
        if not target_user or target_user not in rivals:
            target_user = max(rivals, key=lambda u: subasta_state["players"][u].get("money", 0)) if rivals else None
        if not target_user:
            return True, "🎭 No hay rivales disponibles para el hurto."
        rival_player = subasta_state["players"][target_user]
        if rival_player.get("money", 0) > player.get("money", 0):
            stolen = min(50000, max(0, rival_player.get("money", 0)))
            rival_player["money"] -= stolen
            player["money"] += stolen
            metrics["successful_steals"] = int(metrics.get("successful_steals", 0)) + 1
            metrics["events_and_farm_earned"] = int(metrics.get("events_and_farm_earned", 0)) + stolen
            return True, f"🎭 ¡Hurto Envidioso exitoso! Robaste ${stolen // 1000}K a {target_user}."
        else:
            paid = min(35000, max(0, int(player.get("money", 0))))
            player["money"] -= paid
            rival_player["money"] += paid
            return True, f"🎭 ¡Te descubrieron! {target_user} no tenía más dinero que tú: pagaste ${paid // 1000}K."

    if ev_type == "order_complejo_inferioridad":
        p_order["no_counterbid_rival_year"] = next_year
        p_order["no_counterbid_rival_rounds_left"] = 4
        return True, f"🎭 Complejo de Inferioridad: durante las primeras 4 rondas de subasta del Año {next_year} tienes prohibido contrapujar a tu Rival Marcado."

    # --- IRA ---
    if ev_type == "order_puno_furia":
        p_order["puno_furia_pending"] = True
        return True, "💥 Puño Furia activado: tu próximo Pokémon ganado en subasta recibirá Choice Band, Life Orb o Choice Specs."

    if ev_type == "order_duelo_muerte":
        accept = payload.get("accept", True)
        if not accept:
            return True, "💥 Rechazaste iniciar el Duelo a Muerte."
        p_order["duelo_muerte_active"] = True
        return True, "💥 Duelo a Muerte activado: en tu próxima subasta disputada, el penúltimo postor pagará $50K al ganador."

    if ev_type == "order_furia_descontrolada":
        p_order["furia_descontrolada_year"] = next_year
        p_order["furia_descontrolada_lot_active"] = False
        return True, f"💥 Furia Descontrolada: en la primera subasta donde pujes en el Año {next_year}, tu incremento mínimo será $20K y no podrás retirarte antes del reveal price."

    # --- LUJURIA ---
    if ev_type == "order_feromonas_irresistibles":
        _add_item(player, "DNA Splicers", 1)
        _add_item(player, "Capsula Habilidad", 1)
        _add_item(player, random.choice(["Adamant Mint", "Jolly Mint", "Modest Mint", "Timid Mint"]), 1)
        return True, "💋 Feromonas Irresistibles: recibiste 1 DNA Splicers, 1 Cápsula Habilidad y 1 Menta de Naturaleza."

    if ev_type == "order_alquimia_prohibida":
        accept = payload.get("accept", False)
        if not accept:
            return True, "💋 Rechazaste el Pacto de Alquimia Prohibida."
        # Si acepta con 2 índices válidos, la fusión se resuelve en handler.py (porque requiere acceso async a DB)
        return True, "💋 Pacto de Alquimia Prohibida aceptado."

    if ev_type == "order_fascinacion_toxica":
        p_order["fascinacion_toxica_year"] = next_year
        return True, f"💋 Fascinación Tóxica: en la subasta del Año {next_year}, pagarás $35K de multa si ganas un Pokémon sin tipos compartidos con tu caja."

    # --- GULA ---
    if ev_type == "order_banquete_pantagruelico":
        from backend.modes.subasta_pokemon import events_data
        berries = random.sample(events_data.BERRIES_POOL, 2)
        for b in berries:
            _add_item(player, b, 1)
        p_order["free_roulette_tickets"] = int(p_order.get("free_roulette_tickets", 0)) + 1
        return True, f"🍔 Banquete Pantagruélico: recibiste {', '.join(berries)} y 1 tirada de ruleta gratis."

    if ev_type == "order_bufe_gambling":
        bufe_pool = [
            {
                "name": "Empacho (-$50K)",
                "display": "🤢 ¡Empacho en el Bufé! Perdiste $50K",
                "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/black-sludge.png",
                "is_negative": True,
            },
            {
                "name": "+$150K",
                "display": "💰 ¡Premio Mayor en el Bufé! Ganaste +$150K",
                "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/big-nugget.png",
                "is_negative": False,
            },
            {
                "name": "Master Ball",
                "display": "🟣 ¡Master Ball! (Compra Directa gratis en subasta)",
                "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/master-ball.png",
                "is_negative": False,
            },
            {
                "name": "Restos",
                "display": "🍎 ¡Manjar Supremo! Conseguiste Restos",
                "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/leftovers.png",
                "is_negative": False,
            },
        ]
        roll = random.random()
        if roll < 0.45:
            player["money"] = player.get("money", 0) - 50000
            chosen_slot = bufe_pool[0]
            msg = "🍔 ¡Empacho en el Bufé! Perdiste $50K."
        elif roll < 0.65:
            player["money"] = player.get("money", 0) + 150000
            metrics["events_and_farm_earned"] = int(metrics.get("events_and_farm_earned", 0)) + 150000
            chosen_slot = bufe_pool[1]
            msg = "🍔 ¡Premio Mayor en el Bufé! Ganaste +$150K."
        elif roll < 0.825:
            _add_item(player, orders_data.MASTER_BALL_ITEM, 1)
            chosen_slot = bufe_pool[2]
            msg = "🍔 ¡INCREÍBLE! Conseguiste una 🟣 Master Ball (Compra Directa gratis en subasta)."
        else:
            _add_item(player, "Leftovers", 1)
            chosen_slot = bufe_pool[3]
            msg = "🍔 ¡Manjar Supremo! Conseguiste Leftovers."

        event["roulette_data"] = {
            "box_name": "🍔 Todo o Nada en el Bufé",
            "store_title": "EVENTO EXCLUSIVO DE GULA",
            "reward": chosen_slot,
            "pool": bufe_pool,
            "can_reroll": False,
        }
        return True, msg

    if ev_type == "order_indigestion_glotona":
        p_order["shop_tax_multiplier_year"] = current_year
        p_order["shop_tax_multiplier"] = 1.25
        return True, "🍔 Indigestión Glotona: todos los objetos de tu próxima visita a la tienda costarán +25% más."

    # --- PEREZA ---
    if ev_type == "order_golpe_suerte_flojo":
        player["money"] = player.get("money", 0) + 75000
        metrics["events_and_farm_earned"] = int(metrics.get("events_and_farm_earned", 0)) + 75000
        p_order["free_shop_item_tickets"] = int(p_order.get("free_shop_item_tickets", 0)) + 1
        return True, "💤 Golpe de Suerte del Flojo: encontraste +$75K y 1 cupón de objeto gratis para la tienda."

    if ev_type == "order_huelga_brazos":
        accept = payload.get("accept", True)
        if not accept:
            return True, "💤 Rechazaste la Huelga de Brazos Caídos."
        player["money"] = player.get("money", 0) + 100000
        metrics["events_and_farm_earned"] = int(metrics.get("events_and_farm_earned", 0)) + 100000
        p_order["huelga_skip_year"] = next_year
        return True, f"💤 Huelga de Brazos Caídos: +$100K recibidos. Te dormirás durante la primera mitad de la subasta del Año {next_year}."

    if ev_type == "order_apatia_extrema":
        p_order["apatia_extrema_year"] = next_year
        return True, f"💤 Apatía Extrema: en la subasta del Año {next_year} no podrás volver a pujar hasta que todos los jugadores activos pujen al menos una vez."

    return False, f"Tipo de evento exclusivo desconocido: {ev_type}"


# ==============================================================================
# EVALUACIÓN DE MISIONES Y ENTREGA DE RECOMPENSAS (MASCOTA + LEGENDARIO)
# ==============================================================================

def _sync_dynamic_metrics(subasta_state: dict, username: str, p_order: dict) -> None:
    """Actualiza métricas derivadas del estado actual de la caja de Pokémon."""
    player = subasta_state.get("players", {}).get(username)
    if not player:
        return
    metrics = p_order.setdefault("metrics", {})
    pokemon_list = player.get("pokemon", [])

    # Lujuria M2: 18 tipos únicos en la caja
    metrics["unique_types_in_box"] = orders_data.count_unique_types_in_box(pokemon_list)

    # Envidia M2: Espejo de ambos tipos exactos con el Rival Marcado
    rival_name = p_order.get("marked_rival")
    if rival_name and rival_name in subasta_state.get("players", {}):
        rival_pokes = subasta_state["players"][rival_name].get("pokemon", [])
        metrics["exact_dual_type_mirrors"] = orders_data.count_exact_dual_type_mirrors(pokemon_list, rival_pokes)


def evaluate_and_grant_mission_rewards(
    subasta_state: dict,
    username: str,
) -> List[Dict[str, Any]]:
    """Evalúa el progreso de la misión del jugador y entrega:
      1. Mascota de la Orden INMEDIATAMENTE al completar la misión.
      2. Legendario Exclusivo (Lv. 100) al estar en Año 3 con misión completada.
    """
    p_order = get_player_order_state(subasta_state, username)
    player = subasta_state.get("players", {}).get(username)
    if not p_order or not player or not p_order.get("confirmed"):
        return []

    order_key = p_order.get("order_key")
    mission_id = p_order.get("mission_id")
    order_info = orders_data.get_order_info(order_key)
    mission_info = orders_data.get_order_mission(order_key, mission_id)
    if not order_info or not mission_info:
        return []

    _sync_dynamic_metrics(subasta_state, username, p_order)
    metric_key = mission_info["metric"]
    target = int(mission_info["target"])
    current_val = int(p_order.get("metrics", {}).get(metric_key, 0))

    p_order["mission_progress"] = min(current_val, target)
    p_order["mission_target"] = target

    if current_val >= target and not p_order.get("mission_completed"):
        p_order["mission_completed"] = True

    granted: List[Dict[str, Any]] = []
    current_year = int(subasta_state.get("current_year", 1))

    # 1. Recompensa Inmediata: Mascota de la Orden
    if p_order.get("mission_completed") and not p_order.get("mascot_claimed"):
        level_cap = _get_year_level_cap(current_year)
        mascot_poke = poke_api.fetch_pokemon_data(order_info["mascot_slug"], level_cap=level_cap)
        mascot_poke["acquisition_year"] = current_year
        mascot_poke["acquisition_tier"] = "order_mascot"
        mascot_poke["is_order_reward"] = True
        mascot_poke["order_reward_type"] = "mascot"
        player.setdefault("pokemon", []).append(mascot_poke)
        p_order["mascot_claimed"] = True
        msg = (
            f"{order_info['icon']} ¡Misión '{mission_info['name']}' completada! "
            f"Recibiste a la Mascota de tu Orden: {mascot_poke.get('name', order_info['mascot'])}."
        )
        add_order_notification(subasta_state, username, msg, "mission_complete")
        granted.append({"type": "mascot", "pokemon": mascot_poke, "message": msg})

    # 2. Recompensa Año 3: Legendario Exclusivo (Lv. 100)
    if p_order.get("mission_completed") and current_year >= 3 and not p_order.get("legendary_claimed"):
        legendary_poke = poke_api.fetch_pokemon_data(order_info["legendary_slug"], level_cap=100)
        legendary_poke["acquisition_year"] = 3
        legendary_poke["acquisition_tier"] = "order_legendary"
        legendary_poke["is_order_reward"] = True
        legendary_poke["order_reward_type"] = "legendary"
        player.setdefault("pokemon", []).append(legendary_poke)
        p_order["legendary_claimed"] = True
        msg = (
            f"🌟 ¡CLÍMAX AÑO 3! Tu Orden ({order_info['sin']}) te entrega al Legendario Exclusivo: "
            f"{legendary_poke.get('name', order_info['legendary'])} (Nv. 100)."
        )
        add_order_notification(subasta_state, username, msg, "legendary_reward")
        granted.append({"type": "legendary", "pokemon": legendary_poke, "message": msg})

    return granted


def evaluate_all_players_missions(subasta_state: dict) -> Dict[str, List[Dict[str, Any]]]:
    orders_sys = subasta_state.get("orders_system")
    if not isinstance(orders_sys, dict) or not orders_sys.get("enabled"):
        return {}
    out = {}
    for username in list(subasta_state.get("players", {}).keys()):
        res = evaluate_and_grant_mission_rewards(subasta_state, username)
        if res:
            out[username] = res
    return out


# ==============================================================================
# TRANSICIÓN DE AÑO (INTERÉS, DEUDAS, DESAFÍOS, RANKINGS, LEGENDARIOS AÑO 3)
# ==============================================================================

def _seize_items_for_debt(player: dict, remaining_debt: int, shop_prices: dict) -> Tuple[int, List[str]]:
    """Embarga ítems al azar tasados al 50% de su precio de tienda hasta cubrir la deuda."""
    inv = player.get("items")
    if isinstance(inv, list):
        norm = {}
        for it in inv:
            if it:
                norm[str(it)] = norm.get(str(it), 0) + 1
        inv = norm
        player["items"] = inv
    if not isinstance(inv, dict) or not inv:
        return remaining_debt, []

    seized = []
    while remaining_debt > 0:
        available = [k for k, v in inv.items() if int(v) > 0]
        if not available:
            break
        item_name = random.choice(available)
        inv[item_name] = int(inv[item_name]) - 1
        if inv[item_name] <= 0:
            inv.pop(item_name, None)
        orig_price = int(shop_prices.get(item_name, 50000))
        half_val = max(5000, orig_price // 2)
        remaining_debt = max(0, remaining_debt - half_val)
        seized.append(f"{item_name} (${half_val // 1000}K)")
    return remaining_debt, seized


def on_year_transition(
    subasta_state: dict,
    old_year: int,
    new_year: int,
    shop_prices: Optional[dict] = None,
) -> None:
    """Ejecuta todos los hooks de Órdenes al avanzar de año (antes de sumar el presupuesto del nuevo año)."""
    orders_sys = subasta_state.get("orders_system")
    if not isinstance(orders_sys, dict) or not orders_sys.get("enabled"):
        return

    shop_prices = shop_prices or {}
    players = subasta_state.get("players", {})
    year_starting_money_map = subasta_state.get("year_starting_money", {})
    prev_year_start = int(
        year_starting_money_map.get(
            old_year,
            year_starting_money_map.get(str(old_year), subasta_state.get("starting_money", 1000000)),
        )
    )

    # Captura de saldos antes de modificar para resolver Desafíos de Sangre Azul de forma justa
    pre_money_snapshot = {u: int(p.get("money", 0)) for u, p in players.items()}

    for username, player in players.items():
        p_order = get_player_order_state(subasta_state, username)
        if not p_order or not p_order.get("confirmed"):
            continue
        order_key = p_order.get("order_key")
        metrics = p_order.setdefault("metrics", {})
        current_money = pre_money_snapshot[username]

        # 1. Avaricia M2: Ahorrador (>= 50% del dinero del año anterior)
        if prev_year_start > 0 and current_money >= (prev_year_start * 0.5):
            metrics["saved_half_year_money"] = 1

        # 2. Avaricia Pasiva: Interés bancario (7% base o 15% por Fiebre del Oro)
        if order_key == "avaricia" and current_money > 0:
            rate = float(p_order.get("interest_rate_override") or orders_data.AVARICIA_BASE_INTEREST_RATE)
            interest = int(round(current_money * rate))
            if interest > 0:
                player["money"] = player.get("money", 0) + interest
                metrics["events_and_farm_earned"] = int(metrics.get("events_and_farm_earned", 0)) + interest
                add_order_notification(
                    subasta_state,
                    username,
                    f"💰 Interés Bancario ({int(rate * 100)}%): +${interest // 1000}K acreditados.",
                    "reward",
                )
            p_order["interest_rate_override"] = None

        # 3. Avaricia Neutral: Cobro de Préstamo Usurero ($250K o embargo al 50%)
        if int(p_order.get("pending_usury_debt", 0)) > 0 and p_order.get("usury_debt_year") == new_year:
            debt = int(p_order["pending_usury_debt"])
            p_order["pending_usury_debt"] = 0
            p_order["usury_debt_year"] = None
            if player.get("money", 0) >= debt:
                player["money"] -= debt
                add_order_notification(
                    subasta_state,
                    username,
                    f"💰 Préstamo Usurero saldado: -${debt // 1000}K.",
                    "warning",
                )
            else:
                paid_cash = max(0, player.get("money", 0))
                player["money"] -= paid_cash
                rem = debt - paid_cash
                _rem_after, seized = _seize_items_for_debt(player, rem, shop_prices)
                seized_str = ", ".join(seized) if seized else "sin objetos"
                add_order_notification(
                    subasta_state,
                    username,
                    f"💰 Embargo Usurero: pagaste ${paid_cash // 1000}K y te embargaron [{seized_str}].",
                    "warning",
                )

        # 4. Soberbia Neutral: Desafío de Sangre Azul
        if p_order.get("blood_challenge_rival") and p_order.get("blood_challenge_year") == new_year:
            rival = p_order["blood_challenge_rival"]
            p_order["blood_challenge_rival"] = None
            p_order["blood_challenge_year"] = None
            if rival in players:
                if current_money > pre_money_snapshot.get(rival, 0):
                    player["money"] += 75000
                    metrics["events_and_farm_earned"] = int(metrics.get("events_and_farm_earned", 0)) + 75000
                    add_order_notification(
                        subasta_state,
                        username,
                        f"👑 ¡Ganaste el Desafío de Sangre Azul contra {rival}! +$75K.",
                        "reward",
                    )
                else:
                    paid = min(40000, max(0, int(player.get("money", 0))))
                    player["money"] -= paid
                    players[rival]["money"] += paid
                    add_order_notification(
                        subasta_state,
                        username,
                        f"👑 Perdiste el Desafío de Sangre Azul contra {rival}: -${paid // 1000}K.",
                        "warning",
                    )

        # 5. Ira M2: Remontada Furiosa (guardar puesto Año 1; evaluar subida o mantener 1° al cerrar Año 2)
        rank_now, _ = get_player_standing_position(subasta_state, username)
        if old_year == 1 and new_year == 2:
            p_order["year1_rank"] = rank_now
        elif old_year == 2 and new_year == 3:
            y1_rank = p_order.get("year1_rank")
            if y1_rank is not None and (rank_now < int(y1_rank) or (int(y1_rank) == 1 and rank_now == 1)):
                metrics["rank_climbed_year2"] = 1

        # 6. Lujuria M1: Quimera Viviente (sobrevivió todos los PvP de 1 año completo: Año 1 o Año 2)
        if old_year in (1, 2) and new_year == old_year + 1:
            played_years = p_order.get("chimera_pvp_played_years") or []
            failed_years = p_order.get("chimera_pvp_failed_years") or []
            if p_order.get("chimera_fusion_name"):
                if old_year in played_years and old_year not in failed_years:
                    metrics["chimera_all_pvp_y1_y2"] = 1
                elif not played_years and old_year == 2 and not p_order.get("chimera_pvp_failed"):
                    metrics["chimera_all_pvp_y1_y2"] = 1

        # 7. Pereza Neutral: Huelga de Brazos Caídos (calcular mitad de la subasta del nuevo año)
        if p_order.get("huelga_skip_year") == new_year:
            p_order["huelga_skip_year"] = None
            yp = subasta_state.get("year_pools", {})
            year_pool = yp.get(new_year) or yp.get(str(new_year)) or {}
            total_year_lots = sum(int(c) for c in year_pool.values() if isinstance(c, (int, float, str)) and int(c) > 0) * max(1, len(players))
            p_order["huelga_skip_lots_remaining"] = max(1, total_year_lots // 2)

    # 8. Soberbia M2: Superioridad Absoluta (Mayor BST de la sala al iniciar Año 2 o Año 3)
    if new_year in (2, 3) and players:
        bst_by_player = {u: orders_data.calculate_box_bst(p.get("pokemon", [])) for u, p in players.items()}
        max_bst = max(bst_by_player.values(), default=0)
        if max_bst > 0:
            for u, bst in bst_by_player.items():
                if bst == max_bst:
                    u_ord = get_player_order_state(subasta_state, u)
                    if u_ord and u_ord.get("confirmed"):
                        u_ord.setdefault("metrics", {})["highest_bst_year3"] = 1


def build_client_order_payload(subasta_state: dict, username: str) -> dict:
    """Construye el payload privado de Órdenes que recibe un jugador (respetando 100% el secreto)."""
    orders_sys = subasta_state.get("orders_system")
    if not isinstance(orders_sys, dict) or not orders_sys.get("enabled"):
        return {"enabled": False}

    p_state = orders_sys.get("players", {}).get(username)
    if not p_state:
        return {"enabled": True, "draft_active": bool(orders_sys.get("draft_active"))}

    offer_cards = [
        orders_data.get_order_info(k)
        for k in p_state.get("draft_offers", [])
        if orders_data.get_order_info(k)
    ]
    chosen_order = orders_data.get_order_info(p_state.get("order_key"))
    chosen_mission = orders_data.get_order_mission(p_state.get("order_key"), p_state.get("mission_id"))

    # Contar cuántos jugadores ya confirmaron (sin revelar qué eligieron)
    all_p = orders_sys.get("players", {})
    confirmed_count = sum(1 for st in all_p.values() if st.get("confirmed"))
    total_count = len(all_p)

    # Envidia: inventario visible de su Rival Marcado
    marked_rival_inventory = None
    if p_state.get("order_key") == "envidia" and p_state.get("marked_rival"):
        r_name = p_state["marked_rival"]
        r_data = subasta_state.get("players", {}).get(r_name)
        if r_data:
            raw_inv = r_data.get("items") or {}
            if isinstance(raw_inv, list):
                norm = {}
                for it in raw_inv:
                    if it:
                        norm[str(it)] = norm.get(str(it), 0) + 1
                raw_inv = norm
            marked_rival_inventory = {
                "username": r_name,
                "items": copy.deepcopy(raw_inv),
                "pokemon_types": [
                    {"name": p.get("name"), "types": p.get("types", [])}
                    for p in r_data.get("pokemon", [])
                    if not p.get("is_hidden")
                ],
            }

    return {
        "enabled": True,
        "draft_active": bool(orders_sys.get("draft_active")),
        "confirmed": bool(p_state.get("confirmed")),
        "confirmed_count": confirmed_count,
        "total_count": total_count,
        "draft_offers": offer_cards,
        "order": chosen_order,
        "mission": chosen_mission,
        "marked_rival": p_state.get("marked_rival"),
        "marked_rival_inventory": marked_rival_inventory,
        "mission_progress": int(p_state.get("mission_progress", 0)),
        "mission_target": int(p_state.get("mission_target", 1)),
        "mission_completed": bool(p_state.get("mission_completed")),
        "mascot_claimed": bool(p_state.get("mascot_claimed")),
        "legendary_claimed": bool(p_state.get("legendary_claimed")),
        "exclusive_events_used": copy.deepcopy(p_state.get("exclusive_events_used", {})),
        "free_roulette_tickets": int(p_state.get("free_roulette_tickets", 0)),
        "free_shop_item_tickets": int(p_state.get("free_shop_item_tickets", 0)),
        "pending_usury_debt": int(p_state.get("pending_usury_debt", 0)),
        "pending_roulette_reroll": copy.deepcopy(p_state.get("pending_roulette_reroll")),
        "gula_rerolls_remaining": get_gula_rerolls_remaining(subasta_state, username),
        "gula_rerolls_per_year": orders_data.GULA_REROLLS_PER_YEAR,
        "monarch_vision_preview": copy.deepcopy(p_state.get("monarch_vision_preview")),
        "last_combat_lost_pokemon_names": list(p_state.get("last_combat_lost_pokemon_names") or []),
        "last_combat_won_pokemon_names": list(p_state.get("last_combat_won_pokemon_names") or []),
        "notifications": list(orders_sys.get("notifications", {}).get(username, [])),
        "rivals_list": [u for u in subasta_state.get("players", {}) if u != username],
    }
