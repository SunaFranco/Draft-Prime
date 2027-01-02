"""
backend/modes/subasta_pokemon/handler.py - Implementación completa del modo Subasta Pokémon
"""

import asyncio
import copy
import math
import random
import time
import uuid
from typing import Dict, List, Any, Optional
from backend.modes.base import BaseGameMode
from backend.modes.subasta_pokemon import poke_api, events_data, showdown, orders_data, orders_engine, quests_engine, pvp_tournament, recycler
from backend.database import save_game_session, save_full_session, get_game_session, get_fusion_pokemon_from_db, get_items_by_zone_from_db
from backend.services.session_manager import can_control_room, get_connected_player_order

_PENDING_BID_SAVES: dict[str, dict] = {}
_BID_SAVE_TASKS: dict[str, asyncio.Task] = {}


def queue_bid_session_save(session: dict) -> None:
    session_id = session["id"]
    _PENDING_BID_SAVES[session_id] = session
    task = _BID_SAVE_TASKS.get(session_id)
    if task is None or task.done():
        _BID_SAVE_TASKS[session_id] = asyncio.create_task(_flush_bid_session_saves(session_id))


async def _flush_bid_session_saves(session_id: str) -> None:
    while True:
        await asyncio.sleep(0.35)
        session = _PENDING_BID_SAVES.pop(session_id, None)
        if session is None:
            _BID_SAVE_TASKS.pop(session_id, None)
            return

        try:
            snapshot = copy.deepcopy(session)
            await asyncio.to_thread(save_full_session, snapshot)
        except Exception as error:
            print(f"[WARNING] No se pudo persistir la puja de la sesión {session_id}: {error}")

# Mapeo de etapas (1 a 13)
STAGE_NAMES = {
    1: "Lobby & Configuración",
    2: "Año 1: Subasta Inicial",
    3: "Año 1: Eventos de Turno",
    4: "Año 1: Torneo de Combates",
    5: "Año 1: Fase de Farmeo",
    6: "Año 2: Segunda Subasta",
    7: "Año 2: Eventos de Turno",
    8: "Año 2: Torneo de Combates",
    9: "Año 2: Fase de Farmeo",
    10: "Año 3: Última Subasta",
    11: "Año 3: Eventos de Turno",
    12: "Año 3: Torneo de Combates Definitivo",
    13: "Resultados Finales & Podio"
}

# Evoluciones simuladas para niveles 40 y 100
EVOLUTION_MAP_LVL_40 = {
    "Pikachu": "Raichu"
}

EVOLUTION_MAP_LVL_100 = {
    "Pupitar": "Tyranitar"
}


def get_year_level_cap(year: int) -> int:
    if year == 1:
        return 20
    elif year == 2:
        return 40
    return 100


MIN_BID_INCREMENT = 5000
NO_SE_CONTAR_BID_INCREMENT = 50000
DITTO_IMPOSTOR_CHANCE = 0.01


def build_impostor_ditto_pokemon(
    level_cap: int,
    is_shiny: bool = False,
    disguised_as: Optional[str] = None,
) -> dict:
    """Construye un Ditto competitivo (Imposter + Timid) respetando el nivel del año."""
    ditto = poke_api.fetch_pokemon_data("ditto", level_cap=level_cap)
    ditto["name"] = "Ditto"
    ditto["base_species"] = "Ditto"
    ditto["is_mega"] = False
    ditto["mega_stone"] = None
    ditto["level"] = int(level_cap)
    ditto["ability"] = "Imposter"
    ditto["ability_slot"] = 3
    if "Imposter" not in (ditto.get("abilities") or []):
        ditto["abilities"] = list(ditto.get("abilities") or []) + ["Imposter"]
    ditto["nature"] = "Timid"
    ditto["selected_moves"] = ["Transform"]
    ditto["can_evolve"] = False
    ditto["evolution_target"] = None
    ditto["next_evolution_level"] = None
    ditto["evolution_item"] = None
    ditto["evolution_trade"] = False
    ditto["evolution_options"] = []
    ditto["is_shiny"] = bool(is_shiny)
    if ditto["is_shiny"] and ditto.get("shiny_image_url"):
        ditto["image_url"] = ditto["shiny_image_url"]
    ditto["is_ditto_impostor"] = True
    if disguised_as:
        ditto["ditto_disguised_as"] = disguised_as
    return ditto


async def maybe_trigger_ditto_impostor_reveal(auction: dict, level_cap: int) -> bool:
    """Si el lote era un Ditto disfrazado, lo transforma en Ditto al adjudicarse al ganador."""
    if not auction or not auction.get("is_ditto_impostor") or auction.get("ditto_revealed"):
        return False

    original_poke = copy.deepcopy(auction.get("pokemon") or {})
    disguised_name = original_poke.get("name") or "Pokémon"
    disguised_image = original_poke.get("image_url") or ""
    was_shiny = bool(original_poke.get("is_shiny"))

    auction["ditto_disguised_pokemon"] = original_poke
    auction["ditto_disguised_hints"] = copy.deepcopy(auction.get("hints") or {})

    ditto_poke = await asyncio.to_thread(
        build_impostor_ditto_pokemon,
        int(level_cap),
        was_shiny,
        disguised_name,
    )
    auction["pokemon"] = ditto_poke
    auction["ditto_revealed"] = True
    auction["ditto_reveal"] = {
        "disguised_name": disguised_name,
        "disguised_image_url": disguised_image,
        "ditto_name": ditto_poke.get("name") or "Ditto",
        "ditto_image_url": ditto_poke.get("image_url") or "",
        "is_shiny": was_shiny,
    }
    auction["hints"] = {
        "primary_type": "Normal",
        "secondary_type": "No tiene",
        "ability": "Imposter",
        "nature": "Timid",
    }
    return True


def format_money_k(amount: int) -> str:
    value = amount / 1000
    formatted = f"{value:.3f}".rstrip("0").rstrip(".")
    return f"${formatted}K"


def calculate_buyout_price(starting_money: int, phase_quota: int) -> int:
    price = max(5000, int((starting_money * 2) / max(1, phase_quota)))
    return ((price + MIN_BID_INCREMENT - 1) // MIN_BID_INCREMENT) * MIN_BID_INCREMENT


def calculate_reveal_price(starting_money: int, auction_poke_count: int) -> int:
    """Calcula el precio al cual se revela la identidad del Pokémon (dinero inicial / cant de pokes)."""
    price = max(5000, int(starting_money / max(1, auction_poke_count)))
    return ((price + MIN_BID_INCREMENT - 1) // MIN_BID_INCREMENT) * MIN_BID_INCREMENT


def get_auction_poke_count(subasta_state: dict, current_year: int) -> int:
    """Calcula la cantidad total de Pokémon en la subasta del año actual."""
    year_pools = subasta_state.get("year_pools", {})
    yp = year_pools.get(current_year) or year_pools.get(str(current_year)) or {}
    total = sum(int(c) for c in yp.values() if isinstance(c, (int, float, str)) and int(c) > 0)
    if total > 0:
        return total
    return max(1, int(subasta_state.get("current_phase_quota", 1)))


def calculate_hint_thresholds(base_price: int, reveal_price: int, buyout_price: int) -> dict:
    """
    Calcula los umbrales de puja para cada pista y la revelación del Pokémon:
      - primary_type: base_price (inmediata)
      - secondary_type: punto medio entre base_price y reveal_price
      - reveal: reveal_price (dinero inicial / cant de pokes)
      - ability: 1/3 del intervalo entre reveal_price y buyout_price
      - nature: 2/3 del intervalo entre reveal_price y buyout_price
    """
    reveal_price = max(base_price, reveal_price)
    buyout_price = max(reveal_price + MIN_BID_INCREMENT * 2, buyout_price)

    # Segundo tipo a mitad de camino entre precio base y precio de revelación
    if reveal_price > base_price:
        step_pre = (reveal_price - base_price) / 2.0
        sec_type_thresh = base_price + max(MIN_BID_INCREMENT, int(round(step_pre / MIN_BID_INCREMENT)) * MIN_BID_INCREMENT)
        if sec_type_thresh >= reveal_price:
            sec_type_thresh = max(base_price + MIN_BID_INCREMENT, reveal_price - MIN_BID_INCREMENT)
    else:
        sec_type_thresh = base_price

    # Habilidad y Naturaleza distribuidas entre revelación y compra directa
    step_post = (buyout_price - reveal_price) / 3.0
    ability_thresh = reveal_price + max(MIN_BID_INCREMENT, int(round(step_post / MIN_BID_INCREMENT)) * MIN_BID_INCREMENT)
    nature_thresh = reveal_price + max(MIN_BID_INCREMENT * 2, int(round(step_post * 2 / MIN_BID_INCREMENT)) * MIN_BID_INCREMENT)

    if ability_thresh >= nature_thresh:
        ability_thresh = max(reveal_price + MIN_BID_INCREMENT, nature_thresh - MIN_BID_INCREMENT)
    if nature_thresh >= buyout_price:
        nature_thresh = max(ability_thresh + MIN_BID_INCREMENT, buyout_price - MIN_BID_INCREMENT)

    return {
        "primary_type": base_price,
        "secondary_type": sec_type_thresh,
        "reveal": reveal_price,
        "ability": ability_thresh,
        "nature": nature_thresh,
    }


def calculate_auction_cost(
    bid_amount: int,
    pokeradar_discount: bool,
    debt_active: bool,
    pokeradar_penalty: bool = False,
) -> int:
    if pokeradar_discount:
        cost = int(round(bid_amount * 0.60))
    elif pokeradar_penalty:
        cost = math.ceil(bid_amount * 1.15)
    else:
        cost = bid_amount
    return math.ceil(cost * 1.25) if debt_active else cost


def get_player_effective_auction_cost(
    player: dict,
    bid_amount: int,
    auction: Optional[dict] = None,
    current_year: int = 1,
) -> int:
    """Calcula el coste efectivo que pagaría `player` por una puja o compra directa sin revelar pistas ocultas."""
    debt_active = bool(player.get("a_deuda_active"))
    radar_types = player.get("pokeradar_types") or []
    radar_active = player.get("pokeradar_year") == int(current_year) and bool(radar_types)
    pokeradar_discount = False
    pokeradar_penalty = False
    if radar_active and isinstance(auction, dict):
        reveal_known = bool(auction.get("pokemon_revealed") or auction.get("finished"))
        if reveal_known:
            poke_types = (auction.get("pokemon") or {}).get("types") or []
            matches = bool(set(radar_types).intersection(poke_types))
            pokeradar_discount = matches
            pokeradar_penalty = not matches
    return calculate_auction_cost(
        int(bid_amount),
        pokeradar_discount,
        debt_active,
        pokeradar_penalty=pokeradar_penalty,
    )


def get_player_ev_cap_for_year(
    player: Optional[dict],
    year: int,
    pokemon: Optional[dict] = None,
) -> int:
    """Calcula el tope efectivo de EVs de un jugador (o Pokémon) en el año actual."""
    from backend.engine.pkmn_ai_engine.core.adapter import (
        MAX_EV_TOTAL_CAP,
        get_ev_cap_for_year,
    )
    base_cap = get_ev_cap_for_year(year)
    if not isinstance(player, dict):
        return base_cap
    bonus_by_year = player.get("ev_cap_bonus_by_year") or {}
    year_delta = int(bonus_by_year.get(str(int(year)), bonus_by_year.get(int(year), 0)) or 0)
    poke_delta = 0
    if isinstance(pokemon, dict):
        if int(pokemon.get("ev_cap_bonus_year") or 0) == int(year):
            poke_delta = int(pokemon.get("ev_cap_bonus") or 0)
    return max(0, min(MAX_EV_TOTAL_CAP, base_cap + year_delta + poke_delta))


def is_sticky_items_lock_active(subasta_state: dict, username: str) -> bool:
    """True si 'Objetos Pegajosos' está entre las opciones o evento activo sin resolver del jugador."""
    if not isinstance(subasta_state, dict) or subasta_state.get("current_stage") not in (3, 7, 11):
        return False
    player = (subasta_state.get("players") or {}).get(username)
    if not player or player.get("resolved_turn"):
        return False
    active_ev = (subasta_state.get("current_turn_events") or {}).get(username)
    if isinstance(active_ev, dict) and active_ev.get("type") == "sticky_items":
        return True
    choices = (subasta_state.get("current_turn_event_choices") or {}).get(username) or []
    return any(isinstance(c, dict) and c.get("type") == "sticky_items" for c in choices)


def clear_pokeradar_if_matching_pokemon(player: dict, pokemon: dict, current_year: int) -> None:
    if (
        player.get("pokeradar_year") == current_year
        and set(player.get("pokeradar_types") or []).intersection(pokemon.get("types") or [])
    ):
        player.pop("pokeradar_types", None)
        player.pop("pokeradar_year", None)


def activate_pokeradar_for_year(player: dict, year: int) -> None:
    if player.get("pokeradar_year") != year:
        player.pop("pokeradar_types", None)
        player.pop("pokeradar_year", None)
    if player.get("pokeradar_next_year") == year:
        player["pokeradar_types"] = player.pop("pokeradar_next_types")
        player["pokeradar_year"] = player.pop("pokeradar_next_year")


def ensure_player_pokemon_boxes(player: dict) -> List[dict]:
    boxes = player.setdefault("pokemon_boxes", [])
    if not boxes:
        boxes.append({"id": "box-1", "name": "Caja 1"})

    valid_box_ids = {box["id"] for box in boxes}
    default_box_id = boxes[0]["id"]
    for pokemon in player.get("pokemon", []):
        if pokemon.get("box_id") not in valid_box_ids:
            pokemon["box_id"] = default_box_id
        if not pokemon.get("uid"):
            pokemon["uid"] = str(uuid.uuid4())
    return boxes


DEFAULT_YEAR_EVENT_COUNTS = {
    1: {"positive": 3, "neutral": 0, "negative": 0},
    2: {"positive": 3, "neutral": 0, "negative": 0},
    3: {"positive": 3, "neutral": 0, "negative": 0},
}


def get_year_event_count(subasta_state: dict, year: Optional[int] = None) -> int:
    event_counts = subasta_state.get("year_event_counts")
    if not event_counts:
        return max(0, int(subasta_state.get("turns_per_year", 3)))
    year = year or int(subasta_state.get("current_year", 1))
    counts = event_counts.get(year) or event_counts.get(str(year)) or {}
    return sum(max(0, int(counts.get(category, 0))) for category in ("positive", "neutral", "negative"))


def get_pokemon_sell_value(pokemon: dict, subasta_state: dict) -> int:
    buyout_price = pokemon.get("instant_purchase_price")
    if buyout_price is None:
        year = int(pokemon.get("acquisition_year", subasta_state.get("current_year", 1)))
        tier = pokemon.get("acquisition_tier") or ("mega" if poke_api.is_mega_pokemon(pokemon) else "normal")
        year_pools = subasta_state.get("year_pools", {})
        year_pool = year_pools.get(year) or year_pools.get(str(year)) or {}
        phase_quota = year_pool.get(tier) or subasta_state.get("current_phase_quota", 1)
        year_money = subasta_state.get("year_starting_money", {})
        starting_money = year_money.get(year) or year_money.get(str(year)) or subasta_state.get("starting_money", 100000)
        buyout_price = calculate_buyout_price(int(starting_money), int(phase_quota))
    return int(int(buyout_price) * 0.25)

ITEM_SHOP_PRICES = {
    "DNA Splicers": 50000,
    "Caja Misteriosa I": 100000,
    "Caja Misteriosa 1": 100000,
    "Regalo del Primo jeque": 250000,
    "Eviolite": 100000,
    "Sitrus Berry": 50000,
    "MT Fire Punch": 30000,
    "MT Thunder Punch": 30000,
    "MT Ice Punch": 30000,
    "Capsula Habilidad": 150000,
    "Silk Scarf": 50000,
    "Water Stone": 100000,
    "Fire Stone": 100000,
    "Leaf Stone": 100000,
    "Ice Stone": 100000,
    "Thunder Stone": 100000,
    "Moon Stone": 100000,
    "Sun Stone": 100000,
    "Dusk Stone": 100000,
    "Dawn Stone": 100000,
    "Shiny Stone": 100000,
    "Cambia Formas": 75000,
    "Ruleta Inicial": 40000,
    "Ruleta Plates": 20000,
    "Ruleta Piedras": 20000,
    "Flame Orb": 50000,
    "MT Toxic": 100000,
    "MT Protect": 20000,
    "Life Orb": 100000,
    "Leftovers": 200000,
    "Assault Vest": 100000,
    "Focus Sash": 100000,
    "Ruleta Mentas": 30000,
    "Ruleta de Utilidad": 60000,
    "Ruleta MT Táctica": 50000,
    "Ruleta Choice": 150000,
    "Ruleta MT OP": 100000,
    "OmniPiedra": 100000,
}


def get_player_shop_item_price(
    player: dict,
    item_name: str,
    current_year: int,
    subasta_state: Optional[dict] = None,
    username: Optional[str] = None,
) -> int:
    """Calcula el precio de un objeto de la tienda para un jugador en el año actual.

    Cada jugador recibe un DNA Splicers gratis por año. Una vez comprado el gratuito,
    vuelve a su precio base hasta el inicio del siguiente año.
    Si se provee subasta_state y username, aplica además los modificadores de Órdenes V2.0.
    """
    base_price = ITEM_SHOP_PRICES.get(item_name, 1500)
    if item_name == "DNA Splicers":
        raw_claimed = player.get("free_dna_splicers_claimed_years") or []
        claimed = [int(y) for y in raw_claimed]
        if int(current_year) not in claimed:
            return 0
    if subasta_state and username:
        is_roulette = item_name in YEAR_SHOP_ROULETTES
        final_price, _ = orders_engine.calculate_order_shop_price(
            base_price,
            item_name,
            current_year,
            subasta_state,
            username,
            is_roulette=is_roulette,
        )
    else:
        final_price = base_price

    if final_price > 0 and isinstance(player, dict):
        # Aduana de Tienda (+20% durante el año afectado)
        if int(player.get("shop_customs_year") or 0) == int(current_year):
            final_price = int(round(final_price * 1.20 / 1000.0)) * 1000
        # Cupón VIP de Tienda (50% de descuento hasta $100K de ahorro)
        if int(player.get("vip_shop_coupons") or 0) > 0:
            discount = min(final_price // 2, 100000)
            final_price = max(0, final_price - discount)

    return final_price

PLATE_ITEMS = [
    "Fist Plate",
    "Sky Plate",
    "Flame Plate",
    "Splash Plate",
    "Zap Plate",
    "Meadow Plate",
    "Icicle Plate",
    "Toxic Plate",
    "Earth Plate",
    "Mind Plate",
    "Insect Plate",
    "Stone Plate",
    "Spooky Plate",
    "Draco Plate",
    "Dread Plate",
    "Iron Plate",
    "Pixie Plate",
]

EVOLUTION_STONE_ITEMS = [
    "Fire Stone",
    "Water Stone",
    "Thunder Stone",
    "Leaf Stone",
    "Moon Stone",
    "Sun Stone",
    "Shiny Stone",
    "Dusk Stone",
    "Dawn Stone",
    "Ice Stone",
]

MINT_ITEMS = [
    "Adamant Mint",
    "Bashful Mint",
    "Bold Mint",
    "Brave Mint",
    "Calm Mint",
    "Careful Mint",
    "Docile Mint",
    "Gentle Mint",
    "Hardy Mint",
    "Hasty Mint",
    "Impish Mint",
    "Jolly Mint",
    "Lax Mint",
    "Lonely Mint",
    "Mild Mint",
    "Modest Mint",
    "Naive Mint",
    "Naughty Mint",
    "Quiet Mint",
    "Quirky Mint",
    "Rash Mint",
    "Relaxed Mint",
    "Sassy Mint",
    "Serious Mint",
    "Timid Mint",
]

CHOICE_ITEM_REWARDS = [
    "Choice Scarf",
    "Choice Band",
    "Choice Specs",
]

OVERPOWERED_TM_ITEMS = [
    "MT Earthquake",
    "MT Ice Beam",
    "MT Flamethrower",
    "MT Thunderbolt",
    "MT Shadow Ball",
    "MT Stone Edge",
    "MT U-turn",
    "MT Close Combat",
    "MT Energy Ball",
    "MT Dark Pulse",
    "MT Sludge Bomb",
    "MT Knock Off",
]

UTILITY_ROULETTE_ITEMS = [
    "Heavy-Duty Boots",
    "Rocky Helmet",
    "Eviolite",
    "Focus Sash",
    "Assault Vest",
    "Flame Orb",
    "Black Sludge",
    "Weakness Policy",
]

TACTICAL_TM_ROULETTE_ITEMS = [
    "MT Will-O-Wisp",
    "MT Thunder Wave",
    "MT Stealth Rock",
    "MT Volt Switch",
    "MT Scald",
    "MT Calm Mind",
    "MT Swords Dance",
    "MT Dragon Dance",
    "MT Roost",
    "MT Substitute",
]

STARTER_ROULETTE_ITEMS = [
    "Muscle Band",
    "Wise Glasses",
    "Expert Belt",
    "Air Balloon",
    "Scope Lens",
    "Wide Lens",
    "Lum Berry",
    "Sitrus Berry",
]

YEAR_SHOP_ROULETTES = {
    "Ruleta Inicial": STARTER_ROULETTE_ITEMS,
    "Ruleta Plates": PLATE_ITEMS,
    "Ruleta Piedras": EVOLUTION_STONE_ITEMS,
    "Ruleta Mentas": MINT_ITEMS,
    "Ruleta de Utilidad": UTILITY_ROULETTE_ITEMS,
    "Ruleta MT Táctica": TACTICAL_TM_ROULETTE_ITEMS,
    "Ruleta Choice": CHOICE_ITEM_REWARDS,
    "Ruleta MT OP": OVERPOWERED_TM_ITEMS,
}

YEAR_SHOP_ITEMS = {
    1: [
        "DNA Splicers",
        "Caja Misteriosa I",
        "Regalo del Primo jeque",
        "Ruleta Inicial",
        "Eviolite",
        "Sitrus Berry",
        "MT Fire Punch",
        "MT Thunder Punch",
        "MT Ice Punch",
        "Capsula Habilidad",
        "Silk Scarf",
        "Water Stone",
        "Fire Stone",
        "Leaf Stone",
    ],
    2: [
        "DNA Splicers",
        "Ruleta de Utilidad",
        "Ruleta MT Táctica",
        "Ruleta Mentas",
        "Capsula Habilidad",
        "Cambia Formas",
        "Flame Orb",
        "Sitrus Berry",
        "MT Toxic",
        "MT Protect",
    ],
    3: [
        "DNA Splicers",
        "Life Orb",
        "Assault Vest",
        "Focus Sash",
        "Capsula Habilidad",
        "Ruleta Mentas",
        "Leftovers",
        "Ruleta Choice",
        "Ruleta MT OP",
        "OmniPiedra",
    ],
}

OMNIPIEDRA_ITEM = "OmniPiedra"


def normalize_item_inventory(items: Any) -> Dict[str, int]:
    if items is None:
        return {}
    if isinstance(items, dict):
        return {str(k): int(v) for k, v in items.items() if int(v) > 0}
    if isinstance(items, list):
        counts: Dict[str, int] = {}
        for item in items:
            name = str(item)
            counts[name] = counts.get(name, 0) + 1
        return counts
    return {}


def add_item_to_inventory(player: dict, item_name: str, qty: int = 1):
    item_name = str(item_name)
    if not item_name:
        return
    items = normalize_item_inventory(player.get("items", {}))
    items[item_name] = items.get(item_name, 0) + qty
    player["items"] = {k: v for k, v in sorted(items.items()) if v > 0}


def remove_item_from_inventory(player: dict, item_name: str, qty: int = 1):
    item_name = str(item_name)
    if not item_name:
        return
    items = normalize_item_inventory(player.get("items", {}))
    current = items.get(item_name, 0)
    if current <= 0:
        return
    new_qty = max(0, current - qty)
    if new_qty <= 0:
        items.pop(item_name, None)
    else:
        items[item_name] = new_qty
    player["items"] = {k: v for k, v in sorted(items.items()) if v > 0}


FARMING_ZONES = {
    "minas": {
        "name": "Minas",
        "description": "Piedras evolutivas y minerales",
        "affinity_types": {"ground", "rock", "steel", "tierra", "roca", "acero"},
        "reward_type": "items",
    },
    "bosques": {
        "name": "Bosques",
        "description": "Bayas y restos naturales",
        "affinity_types": {"grass", "bug", "fairy", "planta", "bicho", "hada"},
        "reward_type": "items",
    },
    "ciudad": {
        "name": "Ciudad",
        "description": "Tecnología y MTs potentes",
        "affinity_types": {"normal", "electric", "fire", "electrico", "eléctrico", "fuego"},
        "reward_type": "items",
    },
    "templo": {
        "name": "Templo",
        "description": "Tablas y reliquias ancestrales",
        "affinity_types": {"psychic", "ghost", "dragon", "psiquico", "psíquico", "fantasma", "dragón"},
        "reward_type": "items",
    },
    "casino": {
        "name": "Casino",
        "description": "Grandes premios en efectivo",
        "affinity_types": {"poison", "fighting", "dark", "veneno", "lucha", "siniestro"},
        "reward_type": "casino_money",
    },
    "montanas_nevadas": {
        "name": "Montañas Nevadas",
        "description": "Objetos climáticos y equipo de montaña",
        "affinity_types": {"water", "flying", "ice", "agua", "volador", "hielo"},
        "reward_type": "items",
    },
}


def calculate_farming_affinity(pokemon: dict, zone_key: str) -> tuple[int, float]:
    """Retorna (cantidad_afinidades, probabilidad_exito)."""
    zone = FARMING_ZONES.get(zone_key)
    if not zone:
        return 0, 0.40

    poke_types = pokemon.get("types") or []
    normalized_types = {str(t).strip().lower() for t in poke_types if t}
    matched = normalized_types.intersection(zone["affinity_types"])
    affinity_count = len(matched)

    if affinity_count >= 2:
        return 2, 1.0
    elif affinity_count == 1:
        return 1, 0.75
    else:
        return 0, 0.40


def resolve_farming_phase(subasta_state: dict):
    farming = subasta_state.get("farming_phase")
    if not farming or farming.get("status") == "revealing":
        return

    assignments = farming.get("assignments", {})
    players = subasta_state.get("players", {})
    results = {}

    used_zones = set()
    for player_zones in assignments.values():
        for z, pokes in player_zones.items():
            if pokes and z in FARMING_ZONES and z != "casino":
                used_zones.add(z)

    zone_items = {}
    for z in used_zones:
        zone_items[z] = get_items_by_zone_from_db(z)

    farm_year = int(farming.get("year", subasta_state.get("current_year", 1)))
    level_cap = get_year_level_cap(farm_year)
    quests_engine.ensure_global_quests_state(subasta_state)
    llamada_divina_candidates: List[str] = []

    for username, player in players.items():
        user_assignments = assignments.get(username, {})
        user_pokemon = player.get("pokemon", [])
        user_results = []
        assigned_indices = set()
        p_order = orders_engine.get_player_order_state(subasta_state, username)
        order_key = orders_engine.get_player_order_key(subasta_state, username)
        metrics = p_order.setdefault("metrics", {}) if p_order else None
        farming_bonus_map = player.get("farming_bonus_by_year") or {}
        event_farm_bonus = float(
            farming_bonus_map.get(str(farm_year), farming_bonus_map.get(farm_year, 0.0)) or 0.0
        )
        risky_expedition_active = int(player.get("risky_expedition_year") or 0) == farm_year
        closed_zones_map = player.get("closed_farming_zones_by_year") or {}
        closed_zones = set(closed_zones_map.get(str(farm_year), closed_zones_map.get(farm_year, [])) or [])

        for zone_key, poke_indices in user_assignments.items():
            if zone_key not in FARMING_ZONES or zone_key in closed_zones:
                continue
            valid_indices = [
                idx for idx in poke_indices[:3]
                if 0 <= idx < len(user_pokemon) and idx not in assigned_indices
            ]
            zone_poke_count = len(valid_indices)
            zone_success_count = 0

            for idx in valid_indices:
                assigned_indices.add(idx)
                poke = user_pokemon[idx]
                affinity_count, success_chance = calculate_farming_affinity(poke, zone_key)
                affinity_count, success_chance, order_notes = orders_engine.compute_farming_order_modifiers(
                    subasta_state,
                    username,
                    poke,
                    zone_key,
                    affinity_count,
                    success_chance,
                    zone_poke_count,
                    assignments,
                )
                if event_farm_bonus != 0.0:
                    success_chance = max(0.05, min(1.0, success_chance + event_farm_bonus))
                    if event_farm_bonus > 0:
                        order_notes.append(f"🧭 Brújula (+{int(round(event_farm_bonus * 100))}%)")
                    else:
                        order_notes.append(f"🌧️ Clima Hostil ({int(round(event_farm_bonus * 100))}%)")
                if risky_expedition_active:
                    success_chance = max(0.05, success_chance / 2.0)
                    order_notes.append("⛏️ Expedición Arriesgada (Prob /2, Premio x2)")
                is_success = random.random() < success_chance

                reward_name = "Sin recompensa"
                raw_item_name = ""
                quantity = 0
                amount = 0
                reward_category = "none"
                doubled = False

                if is_success:
                    zone_success_count += 1
                    if zone_key == "casino":
                        amount = events_data._generate_casino_amount()
                        if order_key == "avaricia" and amount > 0:
                            amount = int(round(amount * 1.25))
                            order_notes.append("💰 Avaricia (+25% Casino)")
                        if risky_expedition_active and amount > 0:
                            amount *= 2
                            doubled = True
                        if amount > 0:
                            player["money"] += amount
                            if metrics is not None:
                                metrics["events_and_farm_earned"] = int(metrics.get("events_and_farm_earned", 0)) + amount
                            reward_name = f"{format_money_k(amount)} (x2 ⛏️)" if risky_expedition_active else format_money_k(amount)
                            reward_category = "money"
                        else:
                            reward_name = "$0"
                            reward_category = "money"
                    else:
                        items_pool = zone_items.get(zone_key) or []
                        if items_pool:
                            raw_item_name = random.choice(items_pool)
                            reward_name = raw_item_name
                            quantity = 2 if risky_expedition_active else 1
                            add_item_to_inventory(player, raw_item_name, quantity)
                            reward_category = "item"
                            if risky_expedition_active:
                                doubled = True
                                reward_name = f"{raw_item_name} (x2 ⛏️)"
                            if metrics is not None:
                                metrics["farming_items_found"] = int(metrics.get("farming_items_found", 0)) + quantity
                            # Gula: 30% probabilidad de duplicar el botín (Doble Ración)
                            if order_key == "gula" and random.random() < orders_data.GULA_DOUBLE_LOOT_CHANCE:
                                add_item_to_inventory(player, raw_item_name, 1)
                                doubled = True
                                quantity += 1
                                reward_name = f"{raw_item_name} (x{quantity} 🍔)"
                                order_notes.append("🍔 Gula (Doble Ración)")
                                if metrics is not None:
                                    metrics["farming_items_found"] = int(metrics.get("farming_items_found", 0)) + 1

                unown_found = quests_engine.roll_farming_unown_drop(subasta_state, username)

                user_results.append({
                    "pokemon_index": idx,
                    "pokemon_name": poke.get("name", "Pokémon"),
                    "pokemon_id": poke.get("id"),
                    "pokemon_types": poke.get("types", []),
                    "zone_key": zone_key,
                    "zone_name": FARMING_ZONES[zone_key]["name"],
                    "affinity_count": affinity_count,
                    "success_chance": int(round(success_chance * 100)),
                    "success": is_success,
                    "reward": reward_name,
                    "item_name": raw_item_name,
                    "quantity": quantity,
                    "reward_category": reward_category,
                    "amount": amount,
                    "doubled": doubled,
                    "order_notes": order_notes,
                    "unown_found": unown_found,
                    "quest_completed": None,
                })

            # Lujuria M3: Trío Apasionado (3 Pokémon a la misma zona y los 3 tienen éxito a la vez)
            if zone_poke_count == 3 and zone_success_count == 3 and metrics is not None:
                metrics["farming_trio_sweeps"] = int(metrics.get("farming_trio_sweeps", 0)) + 1

        # Pereza: Siesta Remunerada ($15K por cada Pokémon que descansa, máx. 8 + Bono Pereza Total si descansan todos)
        if order_key == "pereza" and len(user_pokemon) > 0:
            resting_count = max(0, len(user_pokemon) - len(assigned_indices))
            paid_resting_count = min(resting_count, orders_data.PEREZA_REST_MAX_POKES)
            if paid_resting_count > 0:
                rest_cash = paid_resting_count * orders_data.PEREZA_REST_REWARD_PER_POKE
                player["money"] += rest_cash
                if metrics is not None:
                    metrics["events_and_farm_earned"] = int(metrics.get("events_and_farm_earned", 0)) + rest_cash
                cap_suffix = f" (tope {orders_data.PEREZA_REST_MAX_POKES})" if resting_count > paid_resting_count else ""
                user_results.append({
                    "pokemon_index": -1,
                    "pokemon_name": f"💤 Siesta Remunerada ({resting_count} descansando{cap_suffix})",
                    "pokemon_id": None,
                    "pokemon_types": [],
                    "zone_key": "siesta",
                    "zone_name": "Descanso de Pereza",
                    "affinity_count": 2,
                    "success": True,
                    "reward": format_money_k(rest_cash),
                    "reward_category": "money",
                    "amount": rest_cash,
                    "order_notes": [f"💤 Pereza (${orders_data.PEREZA_REST_REWARD_PER_POKE // 1000}K por Pokémon descansando, máx. {orders_data.PEREZA_REST_MAX_POKES})"],
                })
            if len(assigned_indices) == 0:
                total_bonus = orders_data.PEREZA_TOTAL_BONUS_BY_YEAR.get(farm_year, 150000)
                player["money"] += total_bonus
                if metrics is not None:
                    metrics["total_laziness_triggered"] = int(metrics.get("total_laziness_triggered", 0)) + 1
                    metrics["events_and_farm_earned"] = int(metrics.get("events_and_farm_earned", 0)) + total_bonus
                user_results.append({
                    "pokemon_index": -2,
                    "pokemon_name": f"💤 Bono Pereza Total (Año {farm_year})",
                    "pokemon_id": None,
                    "pokemon_types": [],
                    "zone_key": "siesta_total",
                    "zone_name": "Pereza Absoluta",
                    "affinity_count": 2,
                    "success": True,
                    "reward": format_money_k(total_bonus),
                    "reward_category": "money",
                    "amount": total_bonus,
                    "order_notes": ["💤 ¡Todo el equipo descansó!"],
                })

        # Verificar si este jugador alcanzó las 6 letras de Llamada Divina en esta fase
        gq_slot = subasta_state.get("global_quests", {}).get("quests", {}).get("llamada_divina") or {}
        if not gq_slot.get("completed_by"):
            owned_letters = set(gq_slot.get("progress", {}).get(username) or [])
            if len(owned_letters) >= 6:
                llamada_divina_candidates.append(username)

        results[username] = user_results

    # Resolver Llamada Divina al final para detectar empates reales entre jugadores
    if llamada_divina_candidates:
        quest_winner = random.choice(llamada_divina_candidates)
        completion_evt = quests_engine.try_complete_llamada_divina(
            subasta_state=subasta_state,
            username=quest_winner,
            plate_items=PLATE_ITEMS,
            add_item_fn=add_item_to_inventory,
            fetch_pokemon_fn=lambda name, lvl: poke_api.fetch_pokemon_data(name, level_cap=lvl),
            level_cap=level_cap,
            ensure_boxes_fn=ensure_player_pokemon_boxes,
            tied_players=llamada_divina_candidates if len(llamada_divina_candidates) > 1 else None,
        )
        if completion_evt:
            for row in reversed(results.get(quest_winner, [])):
                if row.get("unown_found"):
                    row["quest_completed"] = completion_evt["quest_key"]
                    break

    farming["results"] = results
    farming["status"] = "revealing"
    orders_engine.evaluate_all_players_missions(subasta_state)


def build_fusion_preview(
    pokemon_a: dict,
    pokemon_b: dict,
    candidates: List[dict],
    current_year: Optional[int] = None,
) -> dict:
    """Distribuye las probabilidades por combinación respetando el año actual y muestra posibles resultados de años futuros."""
    types_a = list(dict.fromkeys(pokemon_a.get("types") or []))
    types_b = list(dict.fromkeys(pokemon_b.get("types") or []))
    legendary_sacrifices = sum(
        1 for pokemon in (pokemon_a, pokemon_b)
        if pokemon.get("acquisition_tier") == "legendary" or pokemon.get("tier") == "legendary"
    )
    legendary_chance = {0: 0.05, 1: 0.15, 2: 0.25}[legendary_sacrifices]
    combinations = sorted({tuple(sorted((a, b))) for a in types_a for b in types_b})

    target_year = int(current_year) if current_year is not None else None

    def _matches_combo(candidate: dict, combo: tuple) -> bool:
        one = candidate.get("type1")
        two = candidate.get("type2")
        candidate_types = {str(one).casefold()} if one else set()
        if two:
            candidate_types.add(str(two).casefold())
        return candidate_types == {part.casefold() for part in combo}

    # Filtrar candidatos elegibles para el año actual (normales del año actual + legendarios)
    if target_year is not None:
        current_candidates = [
            c for c in candidates
            if c.get("tier") == "legendary"
            or c.get("year") is None
            or int(c.get("year")) == target_year
        ]
    else:
        current_candidates = list(candidates)

    # Calcular resultados posibles en años futuros (solo informativo cuando estás en Año 1 o Año 2)
    future_pokemon: List[dict] = []
    if target_year is not None and target_year < 3:
        seen_future = set()
        for combo in combinations:
            for candidate in candidates:
                c_year = candidate.get("year")
                if candidate.get("tier") == "legendary" or c_year is None:
                    continue
                if int(c_year) <= target_year:
                    continue
                if not _matches_combo(candidate, combo):
                    continue
                fkey = (str(candidate["name"]).casefold(), int(c_year))
                if fkey not in seen_future:
                    seen_future.add(fkey)
                    future_pokemon.append({
                        **candidate,
                        "year": int(c_year),
                        "combination": " / ".join(combo),
                    })
        future_pokemon.sort(key=lambda entry: (int(entry["year"]), entry["name"].casefold()))

    available = []
    for combo in combinations:
        matching = [c for c in current_candidates if _matches_combo(c, combo)]
        if matching:
            available.append((combo, matching))

    if not available:
        return {
            "current_year": target_year,
            "combinations": [],
            "pokemon": [],
            "future_pokemon": future_pokemon,
            "failure_chance": 0.0,
            "message": (
                f"No hay combinaciones disponibles en el Año {target_year} para estos Pokémon."
                if target_year is not None
                else "No hay combinaciones disponibles para estos Pokémon."
            ),
        }

    combo_weight = 1 / len(available)
    odds = {}
    fail_probability = 0.0
    for combo, matching in available:
        normal = [entry for entry in matching if entry.get("tier") != "legendary"]
        legendary = [entry for entry in matching if entry.get("tier") == "legendary"]
        if normal and legendary:
            normal_weight = 1 - legendary_chance
            legendary_weight = legendary_chance
            fail_weight = 0.0
        elif normal:
            normal_weight = 1.0
            legendary_weight = 0.0
            fail_weight = 0.0
        else:
            normal_weight = 0.0
            legendary_weight = legendary_chance
            fail_weight = 1 - legendary_chance

        fail_probability += combo_weight * fail_weight
        for group, weight in ((normal, normal_weight), (legendary, legendary_weight)):
            if not group or weight <= 0:
                continue
            for candidate in group:
                key = str(candidate["name"]).casefold()
                if key not in odds:
                    odds[key] = {**candidate, "probability": 0.0, "combination": " / ".join(combo)}
                odds[key]["probability"] += combo_weight * weight / len(group)

    return {
        "current_year": target_year,
        "combinations": [{"types": list(combo)} for combo, _ in available],
        "pokemon": sorted(odds.values(), key=lambda entry: (-entry["probability"], entry["name"].casefold())),
        "future_pokemon": future_pokemon,
        "failure_chance": round(fail_probability, 4),
    }


def choose_fusion_candidate(preview: dict) -> Optional[dict]:
    entries = preview.get("pokemon") or []
    failure_chance = float(preview.get("failure_chance") or 0.0)
    if not entries and failure_chance <= 0:
        return None
    if failure_chance > 0:
        candidates = entries + [None]
        weights = [entry["probability"] for entry in entries] + [failure_chance]
        return random.choices(candidates, weights=weights, k=1)[0]
    return random.choices(entries, weights=[entry["probability"] for entry in entries], k=1)[0]


def get_evolution_item_to_consume(required_item: Optional[str], inventory: Dict[str, int]) -> Optional[str]:
    if not required_item:
        return None
    if inventory.get(required_item, 0) > 0:
        return required_item
    if required_item.lower().replace("-", " ") in ("up grade", "upgrade"):
        for alias in ("Up-Grade", "Up Grade", "Mejora", "Objeto Mejora"):
            if inventory.get(alias, 0) > 0:
                return alias
    if inventory.get(OMNIPIEDRA_ITEM, 0) > 0:
        return OMNIPIEDRA_ITEM
    return None


def add_tm_to_pokemon(pokemon: dict, move_name: str) -> bool:
    """Añade permanentemente una MT al movepool del Pokémon y registra el movimiento en la BD."""
    learned_tm_moves = pokemon.setdefault("learned_tm_moves", [])
    selected_moves = pokemon.get("selected_moves") or []
    if move_name in learned_tm_moves or move_name in selected_moves:
        return False
    if move_name not in pokemon.get("tm_moves", []):
        return False

    learned_tm_moves.append(move_name)
    level_up_moves = pokemon.setdefault("level_up_moves", [])
    if not any(move.get("name") == move_name for move in level_up_moves):
        level_up_moves.append({"name": move_name, "level": 0, "source": "tm"})

    try:
        from backend.engine.pkmn_ai_engine.core.moves_db import ensure_move_in_db
        ensure_move_in_db(move_name, fallback_type=pokemon.get("primary_type", "Normal"))
    except Exception as e:
        print(f"[MOVES DB] Error registrando movimiento MT '{move_name}': {e}")

    return True


def assign_item_to_pokemon(player: dict, pok_idx: int, item_name: str) -> bool:
    if item_name == "Capsula Habilidad":
        return False
    if pok_idx < 0 or pok_idx >= len(player.get("pokemon", [])):
        return False
    poke = player["pokemon"][pok_idx]
    if poke_api.is_mega_pokemon(poke):
        return False
    inventory = normalize_item_inventory(player.get("items", {}))
    if item_name not in inventory or inventory[item_name] <= 0:
        return False

    current_item = poke.get("item") or poke.get("held_item")
    if current_item and current_item != item_name:
        add_item_to_inventory(player, current_item)

    if current_item == item_name:
        return True

    remove_item_from_inventory(player, item_name)
    poke["item"] = item_name
    poke["held_item"] = item_name
    return True


def remove_item_from_pokemon(player: dict, pok_idx: int) -> bool:
    if pok_idx < 0 or pok_idx >= len(player.get("pokemon", [])):
        return False

    poke = player["pokemon"][pok_idx]
    if poke_api.is_mega_pokemon(poke):
        return False
    current_item = poke.get("item") or poke.get("held_item")
    if not current_item:
        return False

    add_item_to_inventory(player, current_item)
    poke["item"] = None
    poke["held_item"] = None
    return True


def get_year_active_phases(year_pools: dict, year: int) -> List[dict]:
    pools = year_pools.get(year) or year_pools.get(str(year)) or {"normal": 2, "mega": 0, "legendary": 0}
    phases = []
    for tier in ("normal", "mega", "legendary"):
        cnt = int(pools.get(tier, 0))
        if cnt > 0:
            phases.append({"tier": tier, "count": cnt})
    return phases


def setup_year_auction_phases(subasta_state: dict, year: int) -> bool:
    """Configura las sub-fases de pools para el año dado. Retorna True si hay fases activas, False si no hay."""
    active_phases = get_year_active_phases(subasta_state.get("year_pools", {}), year)
    subasta_state["current_year_phases"] = active_phases
    subasta_state["current_pool_phase_index"] = 0
    all_players = subasta_state.get("player_order", list(subasta_state.get("players", {}).keys()))

    if not active_phases:
        subasta_state["current_phase_tier"] = "normal"
        subasta_state["current_phase_quota"] = 0
        subasta_state["current_phase_total_rounds"] = 0
        subasta_state["current_phase_rounds_completed"] = 0
        subasta_state["phase_pokemon_won"] = {u: 0 for u in all_players}
        return False

    first_phase = active_phases[0]
    subasta_state["current_phase_tier"] = first_phase["tier"]
    subasta_state["current_phase_quota"] = first_phase["count"]
    subasta_state["current_phase_total_rounds"] = first_phase["count"] * len(all_players)
    subasta_state["current_phase_rounds_completed"] = 0
    subasta_state["phase_pokemon_won"] = {u: 0 for u in all_players}
    return True


def get_tier_base_price(tier: str) -> int:
    if tier == "mega":
        return 80000
    if tier == "legendary":
        return 100000
    return 50000


def has_affordable_auction_bidder(subasta_state: dict, tier: Optional[str] = None) -> bool:
    """Retorna True si al menos un jugador puede pagar el precio base de la sub-fase."""
    active_tier = tier or subasta_state.get("current_phase_tier", "normal")
    base_price = get_tier_base_price(active_tier)
    players = subasta_state.get("players", {})
    player_order = subasta_state.get("player_order", list(players.keys()))
    for u in player_order:
        p_info = players.get(u) or {}
        min_open_cost = calculate_auction_cost(base_price, False, bool(p_info.get("a_deuda_active")))
        if int(p_info.get("money", 0)) >= min_open_cost:
            return True
    return False


def record_seen_auction_pokemon(subasta_state: dict, poke_data: dict, tier: Optional[str] = None) -> None:
    """Registra un Pokémon que ya salió en subasta para que no vuelva a aparecer en la partida."""
    key = poke_api.normalize_pool_exclusion_key(poke_data, tier=tier)
    if not key:
        return
    seen = subasta_state.setdefault("seen_auction_pokemon", [])
    if key not in seen:
        seen.append(key)


async def init_subasta_round(session: dict) -> bool:
    """Inicializa una nueva ronda de subasta para un Pokémon. Retorna False si nadie puede pagar el precio base."""
    subasta_state = session["subasta"]
    current_year = subasta_state["current_year"]
    level_cap = get_year_level_cap(current_year)

    tier = subasta_state.get("current_phase_tier", "normal")
    base_price = get_tier_base_price(tier)

    if not has_affordable_auction_bidder(subasta_state, tier):
        subasta_state["current_auction"] = {
            "pokemon": {},
            "base_price": base_price,
            "current_bid": 0,
            "high_bidder": None,
            "assigned_player": None,
            "folded_players": list(subasta_state.get("player_order", [])),
            "finished": True,
            "winner": None,
            "awaiting_secret_choice": False,
            "no_affordable_bidders": True,
            "phase_tier": tier,
        }
        return False

    def record_missing_pokemon(entry: dict) -> None:
        subasta_state.setdefault("removed_pokemon", []).append(entry)

    monarch_previews = subasta_state.get("monarch_previews") or {}
    pre_rolled = monarch_previews.pop(str(int(current_year)), None)
    if pre_rolled and isinstance(pre_rolled, dict):
        poke_data = copy.deepcopy(pre_rolled)
    else:
        seen_pokemon = list(subasta_state.get("seen_auction_pokemon") or [])
        poke_data = await asyncio.to_thread(
            poke_api.get_random_pokemon_from_tier,
            tier,
            current_year,
            level_cap,
            record_missing_pokemon,
            seen_pokemon,
        )
    record_seen_auction_pokemon(subasta_state, poke_data, tier)
    poke_data["is_shiny"] = random.random() < 0.01
    if poke_data["is_shiny"] and poke_data.get("shiny_image_url"):
        poke_data["image_url"] = poke_data["shiny_image_url"]
    is_ditto_impostor = (
        poke_api.clean_poke_api_name(poke_data.get("name", "")) != "ditto"
        and random.random() < DITTO_IMPOSTOR_CHANCE
    )

    current_year = int(current_year)
    no_touch_players = []
    huelga_blocked_players = []
    blind_bidders_players = []
    no_counterbid_rival_players = []
    for username, player in subasta_state["players"].items():
        effect_year = player.get("se_mira_no_se_toca_year")
        remaining_auctions = int(player.get("se_mira_no_se_toca_remaining", 0))
        if effect_year is not None and effect_year < current_year:
            player.pop("se_mira_no_se_toca_year", None)
            player.pop("se_mira_no_se_toca_remaining", None)
        elif effect_year == current_year and remaining_auctions > 0:
            no_touch_players.append(username)
            remaining_auctions -= 1
            if remaining_auctions:
                player["se_mira_no_se_toca_remaining"] = remaining_auctions
            else:
                player.pop("se_mira_no_se_toca_year", None)
                player.pop("se_mira_no_se_toca_remaining", None)

        p_order = orders_engine.get_player_order_state(subasta_state, username)
        if p_order:
            if int(p_order.get("huelga_skip_lots_remaining", 0)) > 0:
                huelga_blocked_players.append(username)
                p_order["huelga_skip_lots_remaining"] = int(p_order["huelga_skip_lots_remaining"]) - 1
            if int(p_order.get("blind_bidders_rounds_left", 0)) > 0:
                blind_bidders_players.append(username)
                p_order["blind_bidders_rounds_left"] = int(p_order["blind_bidders_rounds_left"]) - 1
            if (
                p_order.get("no_counterbid_rival_year") == current_year
                and int(p_order.get("no_counterbid_rival_rounds_left", 0)) > 0
            ):
                no_counterbid_rival_players.append(username)
                p_order["no_counterbid_rival_rounds_left"] = int(p_order["no_counterbid_rival_rounds_left"]) - 1
                if p_order["no_counterbid_rival_rounds_left"] <= 0:
                    p_order["no_counterbid_rival_year"] = None

    blocked_union = set(no_touch_players).union(huelga_blocked_players)
    insufficient_funds_players = []
    master_ball_players = set()
    for u in subasta_state["player_order"]:
        p_info = subasta_state["players"].get(u) or {}
        inv = normalize_item_inventory(p_info.get("items", {}))
        if inv.get(orders_data.MASTER_BALL_ITEM, 0) > 0:
            master_ball_players.add(u)
        min_open_cost = calculate_auction_cost(base_price, False, bool(p_info.get("a_deuda_active")))
        if int(p_info.get("money", 0)) < min_open_cost:
            insufficient_funds_players.append(u)

    all_blocked = blocked_union.union(insufficient_funds_players)
    eligible_players = [
        username for username in subasta_state["player_order"]
        if username not in all_blocked
    ]
    if not eligible_players:
        # Si nadie puede pujar por Huelga/Se Mira, probar liberando Huelga y luego Se Mira
        huelga_blocked_players = []
        eligible_players = [
            username for username in subasta_state["player_order"]
            if username not in set(no_touch_players).union(insufficient_funds_players)
        ]
        if not eligible_players:
            no_touch_players = []
            eligible_players = [
                username for username in subasta_state["player_order"]
                if username not in set(insufficient_funds_players)
            ]
        if not eligible_players:
            # Ningún jugador tiene fondos suficientes para el precio base: cerrar sin forzar saldo negativo
            subasta_state["current_auction"] = {
                "pokemon": poke_data,
                "base_price": base_price,
                "current_bid": 0,
                "high_bidder": None,
                "assigned_player": None,
                "folded_players": list(subasta_state["player_order"]),
                "finished": True,
                "winner": None,
                "awaiting_secret_choice": False,
                "no_affordable_bidders": True,
                "phase_tier": tier,
            }
            return False

    order = subasta_state["player_order"]
    turn_idx = subasta_state["auction_turn_index"] % len(order)
    assigned_host_player = next(
        order[(turn_idx + offset) % len(order)]
        for offset in range(len(order))
        if order[(turn_idx + offset) % len(order)] in eligible_players
    )

    year_starting_money = subasta_state.get("year_starting_money", {}).get(
        current_year,
        subasta_state.get("year_starting_money", {}).get(
            str(current_year),
            subasta_state.get("starting_money", 100000)
        )
    )
    phase_quota = max(1, subasta_state.get("current_phase_quota", 2))
    auction_poke_count = get_auction_poke_count(subasta_state, current_year)
    buyout_price = calculate_buyout_price(year_starting_money, phase_quota)
    reveal_price = calculate_reveal_price(year_starting_money, auction_poke_count)
    hint_thresholds = calculate_hint_thresholds(base_price, reveal_price, buyout_price)
    hints = poke_api.get_auction_hints(poke_data, base_price, hint_thresholds)
    blind_players = []
    informant_players = []
    for username, player in subasta_state["players"].items():
        blind_year = player.get("blind_auction_year")
        if blind_year == current_year:
            remaining_blind = int(player.get("blind_auction_rounds_remaining", 1))
            if remaining_blind > 0:
                blind_players.append(username)
                remaining_blind -= 1
                if remaining_blind > 0:
                    player["blind_auction_rounds_remaining"] = remaining_blind
                else:
                    player.pop("blind_auction_year", None)
                    player.pop("blind_auction_rounds_remaining", None)
            else:
                player.pop("blind_auction_year", None)
                player.pop("blind_auction_rounds_remaining", None)
        elif blind_year is not None and blind_year < current_year:
            player.pop("blind_auction_year", None)
            player.pop("blind_auction_rounds_remaining", None)

        informant_year = player.get("informant_auction_year")
        if informant_year == current_year:
            remaining_inf = int(player.get("informant_auction_rounds_remaining", 0))
            if remaining_inf > 0:
                informant_players.append(username)
                remaining_inf -= 1
                if remaining_inf > 0:
                    player["informant_auction_rounds_remaining"] = remaining_inf
                else:
                    player.pop("informant_auction_year", None)
                    player.pop("informant_auction_rounds_remaining", None)
            else:
                player.pop("informant_auction_year", None)
                player.pop("informant_auction_rounds_remaining", None)
        elif informant_year is not None and informant_year < current_year:
            player.pop("informant_auction_year", None)
            player.pop("informant_auction_rounds_remaining", None)

    fold_for_funds = [u for u in insufficient_funds_players if u not in master_ball_players]
    initial_folded = list(dict.fromkeys(no_touch_players + huelga_blocked_players + fold_for_funds))
    active_participants = [u for u in order if u not in initial_folded]

    subasta_state["current_auction"] = {
        "pokemon": poke_data,
        "base_price": base_price,
        "current_bid": base_price,
        "high_bidder": assigned_host_player,
        "assigned_player": assigned_host_player,
        "previous_bidder": None,
        "bid_history": [{"username": assigned_host_player, "amount": base_price}],
        "player_last_bid_index": {},
        "folded_players": initial_folded,
        "buyout_multiplier": subasta_state.get("buyout_multiplier", 10.0),
        "buyout_price": buyout_price,
        "reveal_price": reveal_price,
        "hint_thresholds": hint_thresholds,
        "secret_fee": subasta_state.get("secret_fee", 500),
        "hints": hints,
        "finished": False,
        "winner": assigned_host_player if len(active_participants) == 1 else None,
        "awaiting_secret_choice": len(active_participants) == 1,
        "reveal_hold_until": None,
        "publicly_revealed": False,
        "pokemon_revealed": base_price >= reveal_price,
        "phase_tier": tier,
        "phase_quota": phase_quota,
        "blind_players": blind_players,
        "informant_players": informant_players,
        "no_touch_players": no_touch_players,
        "huelga_blocked_players": huelga_blocked_players,
        "blind_bidders_players": blind_bidders_players,
        "no_counterbid_rival_players": no_counterbid_rival_players,
        "was_buyout": False,
        "used_master_ball": False,
        "is_ditto_impostor": is_ditto_impostor,
        "ditto_revealed": False,
    }
    if len(active_participants) == 1:
        await maybe_trigger_ditto_impostor_reveal(subasta_state["current_auction"], level_cap)
    return True


def evolve_single_pokemon(poke: dict, max_lvl: int, target_name: Optional[str] = None) -> bool:
    """Evoluciona un Pokémon y conserva los cuatro movimientos elegidos."""
    evo_map = EVOLUTION_MAP_LVL_40 if max_lvl == 40 else EVOLUTION_MAP_LVL_100
    current_name = poke.get("name")
    current_item = poke.get("item") or poke.get("held_item")
    current_nature = poke.get("nature")
    was_shiny = bool(poke.get("is_shiny"))
    if not target_name:
        target_name = poke_api.get_pokemon_evolution_target(current_name, max_lvl)
    if not target_name:
        target_name = evo_map.get(current_name)

    if not target_name:
        poke["level"] = max_lvl
        return False

    updated = poke_api.fetch_pokemon_data(target_name, level_cap=max_lvl)
    previous_selected = poke.get("selected_moves", []) or []
    previous_tm_moves = poke.get("learned_tm_moves", []) or [
        move.get("name")
        for move in (poke.get("level_up_moves", []) or [])
        if move.get("source") == "tm" and move.get("name")
    ]
    previous_moves_by_name = {
        move.get("name"): move
        for move in (poke.get("level_up_moves", []) or [])
        if move.get("name")
    }
    evolution_moves = updated.get("level_up_moves", [])
    evolution_move_names = {move.get("name") for move in evolution_moves}
    inherited_moves = [
        previous_moves_by_name.get(move_name, {"name": move_name, "level": 0})
        for move_name in previous_selected
        if move_name not in evolution_move_names
    ]
    inherited_tm_moves = [
        previous_moves_by_name.get(move_name, {"name": move_name, "level": 0, "source": "tm"})
        for move_name in previous_tm_moves
        if move_name not in evolution_move_names and move_name not in previous_selected
    ]
    merged_level_up_moves = inherited_moves + inherited_tm_moves + evolution_moves
    for move in merged_level_up_moves:
        if move.get("name") in previous_tm_moves:
            move["level"] = 0
            move["source"] = "tm"

    original_abilities = poke.get("abilities") or []
    original_ability = poke.get("ability")
    original_slot = poke.get("ability_slot")
    if original_slot is None and original_ability in original_abilities:
        original_index = original_abilities.index(original_ability)
        original_slot = (poke.get("ability_slots") or [])[original_index] if original_index < len(poke.get("ability_slots") or []) else original_index + 1
    evo_abilities = updated.get("abilities") or []
    if evo_abilities:
        evo_slots = updated.get("ability_slots") or list(range(1, len(evo_abilities) + 1))
        evo_index = evo_slots.index(original_slot) if original_slot in evo_slots else 0
        updated["ability"] = evo_abilities[evo_index]
        updated["ability_slot"] = evo_slots[evo_index]

    evolution_options = poke_api.get_pokemon_all_evolution_options(updated["name"], max_level=100)
    formatted_options = [
        {
            "target": opt["target"].capitalize() if opt.get("target") else "",
            "level": opt.get("level"),
            "item": opt.get("item"),
            "trade": bool(opt.get("trade")),
            "friendship": bool(opt.get("friendship")),
        }
        for opt in evolution_options
    ]
    evolution_details = evolution_options[0] if evolution_options else None
    next_evolution = evolution_details.get("target") if evolution_details else None
    next_level = evolution_details.get("level") if evolution_details else None
    evolution_trade = bool(evolution_details and evolution_details.get("trade"))
    received_by_trade = bool(poke.get("received_by_trade"))
    saved_evs = poke.get("evs")
    saved_ev_cap_bonus = poke.get("ev_cap_bonus")
    saved_ev_cap_bonus_year = poke.get("ev_cap_bonus_year")
    saved_box_id = poke.get("box_id")
    saved_acq_year = poke.get("acquisition_year")
    saved_acq_tier = poke.get("acquisition_tier")
    poke.clear()
    poke.update({
        "id": updated.get("id"),
        "name": updated["name"],
        "region": updated.get("region", "Desconocida"),
        "types": updated.get("types", []),
        "primary_type": updated.get("primary_type", updated.get("types", ["Normal"])[0] if updated.get("types") else "Normal"),
        "abilities": updated.get("abilities", []),
        "ability_slots": updated.get("ability_slots", []),
        "ability": updated.get("ability", updated.get("abilities", ["Desconocida"])[0]),
        "ability_slot": updated.get("ability_slot", 1),
        "nature": current_nature or updated.get("nature", "Hardy"),
        "stats": updated.get("stats", {}),
        "highest_stat": updated.get("highest_stat", "HP (50)"),
        "image_url": updated.get("image_url", ""),
        "shiny_image_url": updated.get("shiny_image_url", ""),
        "is_shiny": was_shiny,
        "level": max_lvl,
        "level_up_moves": merged_level_up_moves,
        "learned_tm_moves": previous_tm_moves,
        "selected_moves": previous_selected[:4] if previous_selected else updated.get("selected_moves", []),
        "item": current_item,
        "held_item": current_item,
        "can_evolve": bool(next_evolution) and (not evolution_trade or received_by_trade) and (next_level is None or next_level <= max_lvl),
        "evolution_target": next_evolution,
        "next_evolution_level": next_level,
        "evolution_item": evolution_details.get("item") if evolution_details else None,
        "evolution_trade": evolution_trade,
        "evolution_options": formatted_options,
        "received_by_trade": received_by_trade,
        **({"evs": saved_evs} if saved_evs is not None else {}),
        **({"ev_cap_bonus": saved_ev_cap_bonus} if saved_ev_cap_bonus is not None else {}),
        **({"ev_cap_bonus_year": saved_ev_cap_bonus_year} if saved_ev_cap_bonus_year is not None else {}),
        **({"box_id": saved_box_id} if saved_box_id is not None else {}),
        **({"acquisition_year": saved_acq_year} if saved_acq_year is not None else {}),
        **({"acquisition_tier": saved_acq_tier} if saved_acq_tier is not None else {}),
    })
    if was_shiny and poke.get("shiny_image_url"):
        poke["image_url"] = poke["shiny_image_url"]
    return True


def refresh_pokemon_evolution_status(poke: dict, max_lvl: int):
    """Actualiza si el Pokémon puede evolucionar al cambiar de año."""
    evolution_options = poke_api.get_pokemon_all_evolution_options(poke.get("name"), max_level=max_lvl)
    evolution_details = evolution_options[0] if evolution_options else None
    target_name = evolution_details.get("target") if evolution_details else None
    next_level = evolution_details.get("level") if evolution_details else None
    requires_trade = bool(evolution_details and evolution_details.get("trade"))
    poke["can_evolve"] = bool(target_name) and (not requires_trade or poke.get("received_by_trade")) and (next_level is None or next_level <= max_lvl)
    poke["evolution_target"] = target_name
    poke["next_evolution_level"] = next_level
    poke["evolution_item"] = evolution_details.get("item") if evolution_details else None
    poke["evolution_trade"] = requires_trade
    poke["evolution_options"] = [
        {
            "target": opt["target"].capitalize() if opt.get("target") else "",
            "level": opt.get("level"),
            "item": opt.get("item"),
            "trade": bool(opt.get("trade")),
            "friendship": bool(opt.get("friendship")),
        }
        for opt in evolution_options
    ]
    return poke["can_evolve"]


def evolve_player_pokemon(player_state: dict, max_lvl: int):
    """Evoluciona los Pokémon del jugador y actualiza su nivel al máximo del año."""
    evo_map = EVOLUTION_MAP_LVL_40 if max_lvl == 40 else EVOLUTION_MAP_LVL_100
    for poke in player_state.get("pokemon", []):
        current_name = poke.get("name")
        target_name = evo_map.get(current_name, current_name)

        if target_name != current_name:
            evolve_single_pokemon(poke, max_lvl)
        else:
            poke["level"] = max_lvl
            if "selected_moves" not in poke or not poke["selected_moves"]:
                poke["selected_moves"] = []

            current_moves = poke.get("level_up_moves") or []
            if current_moves:
                poke["level_up_moves"] = [
                    m for m in current_moves if m.get("level", 0) <= max_lvl
                ]

            refresh_pokemon_evolution_status(poke, max_lvl)



class SubastaPokemonMode(BaseGameMode):
    reveal_hold_seconds = 5

    @property
    def key(self) -> str:
        return "subasta_pokemon"

    def _phase_is_completed(self, subasta_state: dict) -> bool:
        total_rounds = subasta_state.get("current_phase_total_rounds")
        if total_rounds is None:
            # Compatibilidad con sesiones guardadas antes del contador de rondas.
            quota = int(subasta_state.get("current_phase_quota", 0) or 0)
            total_rounds = quota * len(subasta_state.get("players", {}))
        total_rounds = int(total_rounds or 0)
        completed_rounds = int(subasta_state.get("current_phase_rounds_completed", 0) or 0)
        return total_rounds <= 0 or completed_rounds >= total_rounds

    async def _ensure_playable_auction_or_advance_to_events(self, session: dict):
        """Inicia una ronda jugable o salta sub-fases impagables hasta pasar a Eventos sin bloqueo."""
        subasta_state = session["subasta"]
        all_players = list(subasta_state.get("players", {}).keys())
        current_phases = subasta_state.get("current_year_phases", [])

        while True:
            if has_affordable_auction_bidder(subasta_state):
                started = await init_subasta_round(session)
                auction = subasta_state.get("current_auction") or {}
                if started is not False and not auction.get("no_affordable_bidders"):
                    subasta_state.pop("auction_closed_notice", None)
                    return

            # Ningún jugador puede cubrir el precio base de esta sub-fase: cerrarla y probar la siguiente
            orders_engine.on_auction_phase_completed(subasta_state)
            next_idx = int(subasta_state.get("current_pool_phase_index", 0)) + 1
            if next_idx < len(current_phases):
                subasta_state["current_pool_phase_index"] = next_idx
                next_phase = current_phases[next_idx]
                subasta_state["current_phase_tier"] = next_phase["tier"]
                subasta_state["current_phase_quota"] = max(1, int(next_phase.get("count", 1)))
                subasta_state["current_phase_total_rounds"] = subasta_state["current_phase_quota"] * len(all_players)
                subasta_state["current_phase_rounds_completed"] = 0
                subasta_state["phase_pokemon_won"] = {u: 0 for u in all_players}
                subasta_state["current_auction"] = {}
                continue

            # Sin sub-fases pagables restantes en este año: pasar directo a Eventos
            current_year = int(subasta_state.get("current_year", 1))
            subasta_state["current_auction"] = {}
            subasta_state["auction_closed_notice"] = (
                f"Subasta del Año {current_year} cerrada automáticamente: ningún jugador tiene fondos suficientes para el precio base."
            )
            event_stage = 3 + (current_year - 1) * 4
            self._start_year_events(subasta_state, event_stage)
            subasta_state["phase_pokemon_won"] = {u: 0 for u in all_players}
            return

    async def _advance_auction_flow(self, session: dict):
        subasta_state = session["subasta"]
        all_players = list(subasta_state["players"].keys())

        phase_done = self._phase_is_completed(subasta_state)

        if phase_done:
            orders_engine.on_auction_phase_completed(subasta_state)
            current_phases = subasta_state.get("current_year_phases", [])
            next_idx = int(subasta_state.get("current_pool_phase_index", 0)) + 1

            if next_idx < len(current_phases):
                # Avanzar a la siguiente sub-fase de pool del año (ej. de Normal a Mega)
                subasta_state["current_pool_phase_index"] = next_idx
                next_phase = current_phases[next_idx]
                subasta_state["current_phase_tier"] = next_phase["tier"]
                subasta_state["current_phase_quota"] = max(1, int(next_phase.get("count", 1)))
                subasta_state["current_phase_total_rounds"] = subasta_state["current_phase_quota"] * len(all_players)
                subasta_state["current_phase_rounds_completed"] = 0
                subasta_state["phase_pokemon_won"] = {u: 0 for u in all_players}
                subasta_state["current_auction"] = {}
                await self._ensure_playable_auction_or_advance_to_events(session)
            else:
                # Todas las sub-fases del año concluyeron: dejar la subasta y entrar a eventos.
                subasta_state["current_auction"] = {}
                subasta_state.pop("auction_closed_notice", None)
                event_stage = 3 + (int(subasta_state.get("current_year", 1)) - 1) * 4
                self._start_year_events(subasta_state, event_stage)
                subasta_state["phase_pokemon_won"] = {u: 0 for u in all_players}
        else:
            # La fase continúa hasta completar su número fijo de rondas o hasta quedarse sin pujadores con fondos.
            subasta_state["current_auction"] = {}
            await self._ensure_playable_auction_or_advance_to_events(session)

    async def _advance_after_reveal_delay(self, session: dict, session_id: str, manager: Any):
        await asyncio.sleep(self.reveal_hold_seconds)

        subasta_state = session.get("subasta")
        if not subasta_state:
            return

        auction = subasta_state.get("current_auction")
        if not auction or auction.get("winner") is None:
            return

        await self._advance_auction_flow(session)

        await asyncio.to_thread(save_game_session, session_id, self.key, subasta_state)
        await self._broadcast_subasta_state(session, manager)

    @property
    def name(self) -> str:
        return "Subasta (Pokemon)"

    @property
    def requires_cubes(self) -> bool:
        return False

    def get_public_config_options(self, session: dict) -> Dict[str, Any]:
        return {
            "default_starting_money": 1000000,
            "default_year_event_counts": DEFAULT_YEAR_EVENT_COUNTS,
            "default_secret_fee": 500,
        }

    def get_player_sync_state(self, session: dict, username: str) -> dict:
        subasta_state = session.get("subasta")
        if not subasta_state:
            return {}

        default_player_data = {
            "money": subasta_state.get("starting_money", 0),
            "pokemon": [],
            "pokemon_boxes": [{"id": "box-1", "name": "Caja 1"}],
            "items": [],
            "points": 0,
            "free_dna_splicers_claimed_years": [],
        }
        player_data = subasta_state["players"].get(username, default_player_data)
        player_data.setdefault("free_dna_splicers_claimed_years", [])
        ensure_player_pokemon_boxes(player_data)

        current_stage = subasta_state.get("current_stage", 2)
        current_year = subasta_state.get("current_year", 1)
        current_turn = subasta_state.get("current_turn", 1)
        raw_auction = subasta_state.get("current_auction") or {}
        if (
            current_stage in (2, 6, 10)
            and raw_auction.get("pokemon")
            and not raw_auction.get("finished")
            and not raw_auction.get("winner")
        ):
            player_order = subasta_state.get("player_order", list(subasta_state.get("players", {})))
            folded = set(raw_auction.get("folded_players", []))
            no_touch = set(raw_auction.get("no_touch_players", []))
            active_players = [name for name in player_order if name not in folded and name not in no_touch]
            valid_high_bidder = raw_auction.get("high_bidder") in active_players
            valid_opening_price = int(raw_auction.get("current_bid") or 0) > 0
            if not valid_high_bidder or not valid_opening_price:
                assigned_player = raw_auction.get("assigned_player")
                if assigned_player not in active_players:
                    if active_players:
                        turn_index = int(subasta_state.get("auction_turn_index", 0)) % max(1, len(player_order))
                        assigned_player = next(
                            (player_order[(turn_index + offset) % len(player_order)] for offset in range(len(player_order))
                             if player_order[(turn_index + offset) % len(player_order)] in active_players),
                            active_players[0],
                        )
                    else:
                        # Recupera una ronda corrupta sin dejar a todos retirados.
                        raw_auction["folded_players"] = []
                        raw_auction["no_touch_players"] = []
                        folded.clear()
                        no_touch.clear()
                        active_players = list(player_order)
                        assigned_player = active_players[0] if active_players else None
                tier = raw_auction.get("phase_tier", subasta_state.get("current_phase_tier", "normal"))
                fallback_price = 80000 if tier == "mega" else 100000 if tier == "legendary" else 50000
                raw_auction["high_bidder"] = assigned_player
                raw_auction["current_bid"] = int(raw_auction.get("base_price") or fallback_price)
                raw_auction.setdefault("assigned_player", assigned_player)
                save_game_session(session["id"], self.key, subasta_state)
        current_auction = copy.deepcopy(subasta_state.get("current_auction", {}))
        ditto_revealed = bool(current_auction.get("ditto_revealed"))
        can_see_ditto_reveal = ditto_revealed and (
            current_auction.get("winner") == username
            or bool(current_auction.get("publicly_revealed"))
        )
        if ditto_revealed and not can_see_ditto_reveal:
            if current_auction.get("ditto_disguised_pokemon"):
                current_auction["pokemon"] = copy.deepcopy(current_auction["ditto_disguised_pokemon"])
            if current_auction.get("ditto_disguised_hints") is not None:
                current_auction["hints"] = copy.deepcopy(current_auction["ditto_disguised_hints"])
            current_auction["ditto_revealed"] = False
            current_auction.pop("ditto_reveal", None)
        current_auction.pop("is_ditto_impostor", None)
        current_auction.pop("ditto_disguised_pokemon", None)
        current_auction.pop("ditto_disguised_hints", None)
        my_order_key = orders_engine.get_player_order_key(subasta_state, username)
        my_order_state = orders_engine.get_player_order_state(subasta_state, username)
        orders_enabled = bool((subasta_state.get("orders_system") or {}).get("enabled"))

        radar_types = player_data.get("pokeradar_types") or []
        radar_active = player_data.get("pokeradar_year") == current_year and bool(radar_types)
        pokemon_types = (current_auction.get("pokemon") or {}).get("types") or []
        radar_matches = bool(set(radar_types).intersection(pokemon_types))
        no_touch_blocked = username in current_auction.get("no_touch_players", [])
        huelga_blocked = username in current_auction.get("huelga_blocked_players", [])
        current_auction["no_touch_blocked"] = no_touch_blocked or huelga_blocked
        current_auction["huelga_blocked"] = huelga_blocked
        current_auction["early_reveal"] = no_touch_blocked
        is_revealed_by_bid = bool(
            current_auction.get("reveal_price")
            and (current_auction.get("current_bid") or 0) >= current_auction.get("reveal_price")
        )
        current_auction["pokemon_revealed"] = bool(
            current_auction.get("pokemon_revealed") or is_revealed_by_bid or no_touch_blocked
        )
        # Pokeradar Calibrado: nunca bloquea pujas y no spoilea tipo secundario antes de revelarse
        reveal_known = bool(current_auction["pokemon_revealed"] or current_auction.get("finished"))
        current_auction["pokeradar_active"] = radar_active
        current_auction["pokeradar_blocked"] = False
        current_auction["pokeradar_discount"] = bool(radar_active and reveal_known and radar_matches)
        current_auction["pokeradar_penalty"] = bool(radar_active and reveal_known and not radar_matches)
        current_auction["pokeradar_types"] = radar_types if radar_active else []
        current_auction["no_se_contar_active"] = bool(player_data.get("no_se_contar_active"))
        current_auction["a_deuda_active"] = bool(player_data.get("a_deuda_active"))

        # Soberbia Pasiva: ver la segunda pista elemental de inmediato junto con la primera
        if my_order_key == "soberbia" and current_auction.get("pokemon") and isinstance(current_auction.get("hints"), dict):
            p_types = (current_auction.get("pokemon") or {}).get("types") or []
            current_auction["hints"]["secondary_type"] = p_types[1] if len(p_types) > 1 else "Ninguno"
            current_auction["soberbia_dual_hint"] = True

        # Informante de Subasta o Se Mira Pero NO se Toca: revela Habilidad desde el inicio
        is_informant = username in current_auction.get("informant_players", [])
        if (is_informant or no_touch_blocked) and current_auction.get("pokemon") and isinstance(current_auction.get("hints"), dict):
            poke_ability = (current_auction.get("pokemon") or {}).get("ability")
            if poke_ability:
                current_auction["hints"]["ability"] = poke_ability
                if is_informant:
                    current_auction["informant_ability_hint"] = True

        # Ira Pasiva: precio personalizado de compra directa (Buyout dinámico por tabla)
        if current_auction.get("buyout_price"):
            my_buyout, my_buyout_note = orders_engine.calculate_player_buyout_price(
                subasta_state, username, int(current_auction["buyout_price"])
            )
            current_auction["my_buyout_price"] = my_buyout
            current_auction["my_buyout_note"] = my_buyout_note

        my_norm_inv = normalize_item_inventory(player_data.get("items", {}))
        current_auction["has_master_ball"] = my_norm_inv.get(orders_data.MASTER_BALL_ITEM, 0) > 0

        # Soberbia Negativo (Orgullo Cegador): ocultar identidades de postores
        if username in current_auction.get("blind_bidders_players", []) and not current_auction.get("finished"):
            current_auction["blind_bidders_active"] = True
            if current_auction.get("high_bidder") and current_auction.get("high_bidder") != username:
                current_auction["high_bidder"] = "🔒 Postor Oculto"
            if current_auction.get("bid_history"):
                current_auction["bid_history"] = [
                    {
                        "username": entry["username"] if entry["username"] == username else "🔒 Postor",
                        "amount": entry["amount"],
                    }
                    for entry in current_auction["bid_history"]
                ]

        if username in current_auction.get("blind_players", []) and not no_touch_blocked:
            current_auction["hints"] = {
                hint: "🔒 Oculta por El Pokémon Ciego"
                for hint in ("primary_type", "secondary_type", "ability", "nature")
            }
            can_preview_winning_pokemon = (
                current_auction.get("awaiting_secret_choice")
                and current_auction.get("winner") == username
            )
            if not current_auction.get("finished") and not can_preview_winning_pokemon:
                current_auction["pokemon"] = {"is_hidden": True}
                current_auction["pokemon_revealed"] = False
        current_auction.pop("blind_players", None)
        current_auction.pop("informant_players", None)
        current_auction.pop("no_touch_players", None)
        current_auction.pop("huelga_blocked_players", None)
        current_auction.pop("blind_bidders_players", None)

        effective_year_ev_cap = get_player_ev_cap_for_year(player_data, int(current_year))
        player_data["effective_ev_cap"] = effective_year_ev_cap
        player_data["sticky_items_choice_lock"] = is_sticky_items_lock_active(subasta_state, username)
        player_data["vip_shop_coupons"] = int(player_data.get("vip_shop_coupons") or 0)
        player_data["shop_customs_active"] = int(player_data.get("shop_customs_year") or 0) == int(current_year)

        for p in player_data.get("pokemon", []):
            if isinstance(p, dict):
                if "regional_form_options" not in p:
                    p["regional_form_options"] = poke_api.get_pokemon_regional_form_options(p)
                p["sell_value"] = get_pokemon_sell_value(p, subasta_state)
                p["effective_ev_cap"] = get_player_ev_cap_for_year(player_data, int(current_year), p)

        # Filtrado de información por visibilidad de Órdenes (Soberbia, Avaricia, Envidia)
        can_see_hidden_pokes = (my_order_key == "soberbia")
        can_see_all_money = (not orders_enabled) or (my_order_key == "avaricia")
        marked_rival = my_order_state.get("marked_rival") if my_order_state else None

        filtered_players_info = {}
        for u, p_info in subasta_state["players"].items():
            visible_pokes = []
            for p in p_info.get("pokemon", []):
                if p.get("is_hidden") and u != username and not can_see_hidden_pokes:
                    visible_pokes.append({
                        "name": "🔒 Pokémon Oculto",
                        "image_url": "",
                        "level": p.get("level", 1),
                        "is_hidden": True
                    })
                else:
                    visible_pokes.append(p)

            can_see_u_money = (u == username) or can_see_all_money
            can_see_u_items = (
                (not orders_enabled)
                or (u == username)
                or (my_order_key == "envidia" and u == marked_rival)
            )

            filtered_players_info[u] = {
                "money": p_info["money"] if can_see_u_money else None,
                "money_hidden": not can_see_u_money,
                "pokemon_count": len(p_info["pokemon"]),
                "pokemon": visible_pokes,
                "items": normalize_item_inventory(p_info.get("items", {})) if can_see_u_items else {},
                "items_hidden": not can_see_u_items,
                "points": p_info.get("points", 0)
            }

        # Torneo PvP para etapas 4, 8, 12 (solo resumen público sin datos privados)
        tournament_payload = (
            pvp_tournament.build_client_tournament_payload(subasta_state, username)
            if current_stage in (4, 8, 12)
            else None
        )
        showdown_text = ""

        current_year_phases = subasta_state.get("current_year_phases", [])
        current_pool_phase_index = subasta_state.get("current_pool_phase_index", 0)
        current_phase_tier = subasta_state.get("current_phase_tier", "normal")
        current_phase_quota = subasta_state.get("current_phase_quota", 1)
        phase_pokemon_won = subasta_state.get("phase_pokemon_won", {})
        solvency = {
            "positive_player_count": sum(1 for p in subasta_state["players"].values() if p.get("money", 0) > 0),
            "total_player_count": len(subasta_state["players"]),
            "negative_players": [u for u, p in subasta_state["players"].items() if p.get("money", 0) < 0],
        }
        standings = subasta_state.get("standings", [])
        highest_score = max((int(row.get("points", 0)) for row in standings), default=None)
        trophy_winners = [
            row.get("username") for row in standings
            if highest_score is not None and int(row.get("points", 0)) == highest_score
        ]
        saved_trophy_selections = subasta_state.get("trophy_selections", {})
        trophy_selections_complete = all(
            len((saved_trophy_selections.get(winner) or {}).get("pokemon_ids", [])) == 6
            for winner in trophy_winners
        ) if trophy_winners else False

        farming_client = None
        raw_farming = subasta_state.get("farming_phase")
        if raw_farming:
            farming_status = raw_farming.get("status", "planning")
            marked_rival_zones = []
            if my_order_key == "envidia" and marked_rival:
                rival_assign = raw_farming.get("assignments", {}).get(marked_rival, {})
                marked_rival_zones = [zk for zk, pokes in rival_assign.items() if pokes]
            farm_yr = int(raw_farming.get("year", 1))
            f_bonus_map = player_data.get("farming_bonus_by_year") or {}
            f_closed_map = player_data.get("closed_farming_zones_by_year") or {}
            farming_client = {
                "year": farm_yr,
                "status": farming_status,
                "confirmed_players": raw_farming.get("confirmed", []),
                "is_confirmed": username in raw_farming.get("confirmed", []),
                "my_assignments": raw_farming.get("assignments", {}).get(username, {}),
                "my_results": raw_farming.get("results", {}).get(username, []) if farming_status == "revealing" else [],
                "marked_rival_zones": marked_rival_zones,
                "my_event_bonus": int(round(float(f_bonus_map.get(str(farm_yr), f_bonus_map.get(farm_yr, 0.0)) or 0.0) * 100)),
                "my_closed_zones": list(f_closed_map.get(str(farm_yr), f_closed_map.get(farm_yr, [])) or []),
                "my_risky_expedition": int(player_data.get("risky_expedition_year") or 0) == farm_yr,
            }

        raw_session_players = session.get("players", [])
        if isinstance(raw_session_players, dict):
            connected_players = [
                u for u, p in raw_session_players.items()
                if (p.get("connected", True) if isinstance(p, dict) else True)
            ]
        elif isinstance(raw_session_players, list):
            connected_players = [
                player.get("username") if isinstance(player, dict) else str(player)
                for player in raw_session_players
                if (player.get("connected", False) if isinstance(player, dict) else True)
            ]
        else:
            connected_players = []

        year_shop_items = YEAR_SHOP_ITEMS.get(int(current_year), YEAR_SHOP_ITEMS[1])
        my_shop_prices = {
            item_name: get_player_shop_item_price(player_data, item_name, int(current_year), subasta_state, username)
            for item_name in year_shop_items
        }
        orders_payload = orders_engine.build_client_order_payload(subasta_state, username)
        global_quests_payload = quests_engine.build_client_quests_payload(subasta_state, username)

        return {
            "stage": current_stage,
            "stage_name": STAGE_NAMES.get(current_stage, "En Juego"),
            "current_year": current_year,
            "current_turn": current_turn,
            "combat_schedule_mode": subasta_state.get("combat_schedule_mode", "parallel"),
            "tournament_phase": tournament_payload,
            "farming_phase": farming_client,
            "connected_players": connected_players,
            "max_turns": get_year_event_count(subasta_state, current_year),
            "my_data": player_data,
            "my_shop_prices": my_shop_prices,
            "all_players": filtered_players_info,
            "current_auction": current_auction,
            "current_turn_event": subasta_state.get("current_turn_events", {}).get(username),
            "current_turn_event_choices": subasta_state.get("current_turn_event_choices", {}).get(username),
            "orders": orders_payload,
            "global_quests": global_quests_payload,
            "pending_lujuria_fusion": player_data.get("pending_lujuria_fusion"),
            "showdown_text": showdown_text,
            "standings": standings,
            "match_history": subasta_state.get("match_history", []),
            "event_finished": subasta_state.get("event_finished", False),
            "trophy_winners": trophy_winners,
            "trophy_winner_statuses": [
                {"username": winner, "selected": len((saved_trophy_selections.get(winner) or {}).get("pokemon_ids", [])) == 6}
                for winner in trophy_winners
            ],
            "is_trophy_winner": username in trophy_winners,
            "trophy_selection": copy.deepcopy(saved_trophy_selections.get(username)),
            "trophy_ready_to_close": trophy_selections_complete,
            "removed_pokemon": subasta_state.get("removed_pokemon", []),
            "trade_session": subasta_state.get("trade_session"),
            "year_pools": subasta_state.get("year_pools", {}),
            "year_event_counts": subasta_state.get("year_event_counts", DEFAULT_YEAR_EVENT_COUNTS),
            "current_phase_tier": current_phase_tier,
            "current_phase_quota": current_phase_quota,
            "current_phase_total_rounds": subasta_state.get("current_phase_total_rounds", 0),
            "current_phase_rounds_completed": subasta_state.get("current_phase_rounds_completed", 0),
            "current_pool_phase_index": current_pool_phase_index,
            "current_year_phases": current_year_phases,
            "phase_pokemon_won": phase_pokemon_won,
            "my_phase_pokemon_won": phase_pokemon_won.get(username, 0),
            "auction_closed_notice": subasta_state.get("auction_closed_notice"),
            **solvency,
        }

    def validate_config(self, message: dict) -> dict:
        starting_money = int(message.get("starting_money", message.get("yearly_money", message.get("year_starting_money_1", 1000000))))
        legacy_turns_per_year = int(message.get("turns_per_year", 3))
        buyout_multiplier = float(message.get("buyout_multiplier", 10.0))
        secret_fee = int(message.get("secret_fee", 500))

        year_starting_money = {
            1: int(message.get("year_starting_money_1", message.get("year1_money", starting_money))),
            2: int(message.get("year_starting_money_2", message.get("year2_money", starting_money))),
            3: int(message.get("year_starting_money_3", message.get("year3_money", starting_money))),
        }

        # Configuración de pools por año (rondas de cada pool por año)
        year_pools_raw = message.get("year_pools", {})
        year_pools = {}
        for y in (1, 2, 3):
            yp = year_pools_raw.get(y) or year_pools_raw.get(str(y)) or {}
            normal_cnt = int(message.get(f"year{y}_normal", yp.get("normal", 2 if y <= 2 else 0)))
            mega_cnt = int(message.get(f"year{y}_mega", yp.get("mega", 1 if y >= 2 else 0)))
            leg_cnt = int(message.get(f"year{y}_legendary", yp.get("legendary", 2 if y == 3 else 0)))

            year_pools[y] = {
                "normal": max(0, min(10, normal_cnt)),
                "mega": max(0, min(10, mega_cnt)),
                "legendary": max(0, min(10, leg_cnt)),
            }

        event_counts_raw = message.get("year_event_counts", {})
        year_event_counts = {}
        for year in (1, 2, 3):
            year_raw = event_counts_raw.get(year) or event_counts_raw.get(str(year)) or {}
            default_counts = DEFAULT_YEAR_EVENT_COUNTS[year]
            counts = {}
            for category in ("positive", "neutral", "negative"):
                default = default_counts[category]
                if not event_counts_raw and category == "positive":
                    default = legacy_turns_per_year
                count = int(year_raw.get(category, default))
                counts[category] = max(0, min(10, count))
                if counts[category] and not events_data.get_event_pool_for_year(year, category):
                    raise ValueError(f"No hay eventos de categoría '{category}' disponibles para el Año {year}.")
            year_event_counts[year] = counts

        turns_per_year = sum(year_event_counts[1].values())
        combat_schedule_mode = str(message.get("combat_schedule_mode", "parallel")).strip().lower()
        if combat_schedule_mode not in ("parallel", "sequential"):
            combat_schedule_mode = "parallel"

        return {
            "starting_money": starting_money,
            "yearly_money": starting_money,
            "turns_per_year": turns_per_year,
            "combat_schedule_mode": combat_schedule_mode,
            "year_event_counts": year_event_counts,
            "buyout_multiplier": buyout_multiplier,
            "secret_fee": secret_fee,
            "year_starting_money": year_starting_money,
            "year_pools": year_pools,
            "year_starting_money_1": year_starting_money[1],
            "year_starting_money_2": year_starting_money[2],
            "year_starting_money_3": year_starting_money[3],
            "year1_normal": year_pools[1]["normal"],
            "year1_mega": year_pools[1]["mega"],
            "year1_legendary": year_pools[1]["legendary"],
            "year2_normal": year_pools[2]["normal"],
            "year2_mega": year_pools[2]["mega"],
            "year2_legendary": year_pools[2]["legendary"],
            "year3_normal": year_pools[3]["normal"],
            "year3_mega": year_pools[3]["mega"],
            "year3_legendary": year_pools[3]["legendary"],
        }

    def start_game(self, session: dict) -> None:
        config = session.get("mode_config", {
            "starting_money": 1000000,
            "yearly_money": 1000000,
            "turns_per_year": 3,
            "year_event_counts": DEFAULT_YEAR_EVENT_COUNTS,
            "buyout_multiplier": 10.0,
            "secret_fee": 500,
            "year_pools": {
                1: {"normal": 8, "mega": 0, "legendary": 0},
                2: {"normal": 3, "mega": 3, "legendary": 0},
                3: {"normal": 3, "mega": 2, "legendary": 1},
            },
            "year_starting_money": {1: 1000000, 2: 1000000, 3: 1000000},
        })
        order = get_connected_player_order(session)

        year_pools = config.get("year_pools", {
            1: {"normal": 8, "mega": 0, "legendary": 0},
            2: {"normal": 3, "mega": 3, "legendary": 0},
            3: {"normal": 3, "mega": 2, "legendary": 1},
        })
        starting_money = config.get("starting_money", 1000000)
        year_starting_money = config.get("year_starting_money", {1: starting_money, 2: starting_money, 3: starting_money})
        year_event_counts = config.get("year_event_counts")
        if not year_event_counts:
            legacy_event_count = int(config.get("turns_per_year", 3))
            year_event_counts = {
                year: {"positive": legacy_event_count, "neutral": 0, "negative": 0}
                for year in (1, 2, 3)
            }

        subasta_state = {
            "current_stage": 2,  # Pasa directo a Año 1: Subasta Inicial
            "current_year": 1,
            "current_turn": 1,
            "combat_schedule_mode": config.get("combat_schedule_mode", "parallel"),
            "tournament_phase": None,
            "starting_money": starting_money,
            "turns_per_year": sum(year_event_counts.get(1, year_event_counts.get("1", DEFAULT_YEAR_EVENT_COUNTS[1])).values()),
            "year_event_counts": year_event_counts,
            "event_category_schedules": {},
            "buyout_multiplier": config.get("buyout_multiplier", 10.0),
            "secret_fee": config.get("secret_fee", 500),
            "year_starting_money": year_starting_money,
            "year_pools": year_pools,
            "player_order": order,
            "auction_turn_index": 0,
            "players": {
                u: {
                    "money": year_starting_money.get(1, starting_money),
                    "pokemon": [],
                    "pokemon_boxes": [{"id": "box-1", "name": "Caja 1"}],
                    "items": [],
                    "points": 0,
                    "resolved_turn": False,
                    "free_dna_splicers_claimed_years": [],
                } for u in order
            },
            "current_auction": {},
            "current_turn_events": {},
            "current_turn_event_choices": {},
            "trade_session": None,
            "standings": [{"username": u, "points": 0} for u in order],
            "match_history": [],
            "event_finished": False,
            "removed_pokemon": [],
            "seen_auction_pokemon": [],
        }

        orders_engine.init_orders_draft(subasta_state)
        quests_engine.init_global_quests_state(subasta_state, order)
        has_phases = setup_year_auction_phases(subasta_state, 1)
        session["subasta"] = subasta_state

        if not has_phases:
            self._start_year_events(subasta_state, 3)

    async def handle_action(
        self,
        session: dict,
        username: str,
        action: str,
        message: dict,
        websocket: Any,
        manager: Any
    ) -> bool:
        session_id = session["id"]

        if action == "configure_mode":
            if not can_control_room(session, username):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Solo un admin participante puede configurar."}})
                return True

            try:
                config = self.validate_config(message)
            except ValueError as e:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": str(e)}})
                return True

            session["mode_config"] = config
            await manager.broadcast(session_id, {
                "event": "mode_configured",
                "data": {
                    "host": session["host"],
                    "mode": session["mode"],
                    "mode_name": self.name,
                    "mode_config": config
                }
            })
            return True

        elif action == "start_draft":
            if not can_control_room(session, username):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Solo un admin participante puede iniciar."}})
                return True

            self.start_game(session)
            session["started"] = True
            if session["subasta"].get("current_phase_quota", 0) > 0:
                await self._ensure_playable_auction_or_advance_to_events(session)
            await asyncio.to_thread(save_game_session, session["id"], self.key, session["subasta"])

            await manager.broadcast(session_id, {
                "event": "draft_started",
                "data": {"message": "¡Comienza el Modo Subasta Pokémon!"}
            })
            await self._broadcast_subasta_state(session, manager)
            return True

        subasta_state = session.get("subasta")
        if not subasta_state:
            return False

        # Algunas salas que ya estaban activas pueden conservar una subasta antigua
        # sin pujador ni precio. Repara el estado antes de procesar pujas o retiros.
        active_auction = subasta_state.get("current_auction") or {}
        if (
            subasta_state.get("current_stage") in (2, 6, 10)
            and active_auction.get("pokemon")
            and not active_auction.get("finished")
            and not active_auction.get("winner")
            and (
                active_auction.get("high_bidder") not in subasta_state.get("player_order", [])
                or active_auction.get("high_bidder") in active_auction.get("folded_players", [])
                or active_auction.get("high_bidder") in active_auction.get("no_touch_players", [])
                or int(active_auction.get("current_bid") or 0) <= 0
            )
        ):
            player_order = subasta_state.get("player_order", [])
            excluded = set(active_auction.get("folded_players", [])) | set(active_auction.get("no_touch_players", []))
            eligible = [player_name for player_name in player_order if player_name not in excluded]
            assigned_player = active_auction.get("assigned_player")
            if assigned_player not in eligible:
                turn_index = int(subasta_state.get("auction_turn_index", 0)) % max(1, len(player_order))
                assigned_player = next(
                    (player_order[(turn_index + offset) % len(player_order)] for offset in range(len(player_order))
                     if player_order[(turn_index + offset) % len(player_order)] in eligible),
                    eligible[0] if eligible else (player_order[0] if player_order else username),
                )
            if not eligible:
                active_auction["folded_players"] = []
                active_auction["no_touch_players"] = []
            else:
                active_auction["folded_players"] = [name for name in active_auction.get("folded_players", []) if name != assigned_player]
            active_auction["assigned_player"] = assigned_player
            active_auction["high_bidder"] = assigned_player
            tier = active_auction.get("phase_tier", subasta_state.get("current_phase_tier", "normal"))
            fallback_price = 80000 if tier == "mega" else 100000 if tier == "legendary" else 50000
            active_auction["current_bid"] = int(active_auction.get("base_price") or fallback_price)
            save_game_session(session_id, self.key, subasta_state)

        # ── Acciones V2.0: Órdenes, Misiones, Eventos 1-de-3, Re-roll y Fusión Lujuria ──
        if action == "subasta_select_order_mission":
            order_key = message.get("order_key")
            mission_id = message.get("mission_id")
            marked_rival = message.get("marked_rival")
            ok, msg = orders_engine.select_order_and_mission(
                subasta_state, username, order_key, mission_id, marked_rival
            )
            if not ok:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": msg}})
                return True
            orders_engine.evaluate_and_grant_mission_rewards(subasta_state, username)
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_choose_turn_event":
            if subasta_state.get("current_stage") not in (3, 7, 11):
                return True
            player = subasta_state["players"].get(username)
            choices = subasta_state.get("current_turn_event_choices", {}).get(username)
            if not player or player.get("resolved_turn") or not choices:
                return True
            event_id = message.get("event_id")
            choice_idx = message.get("choice_index")
            chosen = None
            if event_id:
                chosen = next((ev for ev in choices if ev.get("id") == event_id), None)
            elif isinstance(choice_idx, int) and 0 <= choice_idx < len(choices):
                chosen = choices[choice_idx]
            if not chosen:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona un evento válido de las 3 opciones."}})
                return True

            subasta_state.setdefault("current_turn_events", {})[username] = chosen
            subasta_state.setdefault("current_turn_event_choices", {})[username] = None

            # Si eligió el evento exclusivo de su Orden, marcarlo como consumido para esta categoría
            if chosen.get("is_order_exclusive"):
                p_order = orders_engine.get_player_order_state(subasta_state, username)
                cat = chosen.get("category")
                if p_order and cat in ("positive", "neutral", "negative"):
                    p_order.setdefault("exclusive_events_used", {})[cat] = True

            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_skip_turn_event":
            # Pasiva de Pereza: saltar evento de turno (incluso positivo) y cobrar $25K
            if subasta_state.get("current_stage") not in (3, 7, 11):
                return True
            player = subasta_state["players"].get(username)
            order_key = orders_engine.get_player_order_key(subasta_state, username)
            if not player or player.get("resolved_turn") or order_key != "pereza":
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Solo la Orden de Pereza puede saltar eventos."}})
                return True

            p_order = orders_engine.get_player_order_state(subasta_state, username)
            choices = subasta_state.get("current_turn_event_choices", {}).get(username)
            current_ev = subasta_state.get("current_turn_events", {}).get(username)
            category = None
            if current_ev:
                category = current_ev.get("category")
            elif choices and len(choices) > 0:
                category = choices[0].get("category")

            skip_reward = 0 if category == "negative" else orders_data.PEREZA_SKIP_EVENT_REWARD
            if skip_reward > 0:
                player["money"] = player.get("money", 0) + skip_reward
            if p_order:
                metrics = p_order.setdefault("metrics", {})
                if skip_reward > 0:
                    metrics["events_and_farm_earned"] = int(metrics.get("events_and_farm_earned", 0)) + skip_reward
                if category == "positive":
                    metrics["positive_events_skipped"] = int(metrics.get("positive_events_skipped", 0)) + 1
                notif_msg = (
                    f"💤 Saltaste el evento ({category or 'turno'}) y cobraste +$25K."
                    if skip_reward > 0
                    else "💤 Saltaste el evento negativo y evitaste el castigo."
                )
                orders_engine.add_order_notification(subasta_state, username, notif_msg, "reward")

            subasta_state.setdefault("current_turn_event_choices", {})[username] = None
            subasta_state.setdefault("current_turn_events", {})[username] = {
                "id": "pereza_skipped",
                "category": category or "neutral",
                "title": "💤 Evento Saltado (Pereza)",
                "description": (
                    "Decidiste no participar en este evento y cobraste +$25K."
                    if skip_reward > 0
                    else "Evitaste este evento negativo sin cobrar bono."
                ),
                "type": "skipped",
            }
            player["resolved_turn"] = True
            orders_engine.evaluate_and_grant_mission_rewards(subasta_state, username)
            self._advance_after_event_resolution(subasta_state)
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_resolve_order_event":
            if subasta_state.get("current_stage") not in (3, 7, 11):
                return True
            player = subasta_state["players"].get(username)
            event = subasta_state.get("current_turn_events", {}).get(username)
            if not player or not event or player.get("resolved_turn") or not event.get("is_order_exclusive"):
                return True

            ev_type = event.get("type")
            if ev_type == "order_alquimia_prohibida" and message.get("accept"):
                idx_a = message.get("pokemon_index_one")
                idx_b = message.get("pokemon_index_two")
                pokemon = player.get("pokemon", [])
                if (
                    isinstance(idx_a, int) and isinstance(idx_b, int)
                    and idx_a != idx_b and 0 <= idx_a < len(pokemon) and 0 <= idx_b < len(pokemon)
                ):
                    fusion_year = int(subasta_state.get("current_year", 1))
                    candidates = await asyncio.to_thread(get_fusion_pokemon_from_db)
                    preview = build_fusion_preview(pokemon[idx_a], pokemon[idx_b], candidates, current_year=fusion_year)
                    sacrificed_names = [
                        pokemon[idx_a].get("name", "Pokémon"),
                        pokemon[idx_b].get("name", "Pokémon"),
                    ]
                    for index in sorted((idx_a, idx_b), reverse=True):
                        consumed = pokemon.pop(index)
                        held_item = consumed.get("item") or consumed.get("held_item")
                        if held_item:
                            add_item_to_inventory(player, held_item)

                    options = []
                    if preview.get("pokemon"):
                        option_one = choose_fusion_candidate(preview)
                        if option_one:
                            remaining_entries = [
                                entry for entry in preview.get("pokemon", [])
                                if entry.get("name") != option_one.get("name")
                            ]
                            option_two = (
                                choose_fusion_candidate({**preview, "pokemon": remaining_entries})
                                if remaining_entries
                                else None
                            )
                        else:
                            option_two = choose_fusion_candidate(preview)
                        options = [opt for opt in (option_one, option_two) if opt]

                    if len(options) >= 2:
                        player["pending_lujuria_fusion"] = {
                            "options": options,
                            "sacrificed": sacrificed_names,
                        }
                        await manager.send_personal(websocket, {
                            "event": "subasta_lujuria_fusion_choices",
                            "data": {"options": options, "sacrificed": sacrificed_names},
                        })
                        ok, msg = True, "💋 Alquimia Prohibida: elige tu fusión entre las 2 opciones."
                    elif len(options) == 1:
                        chosen = options[0]
                        result = await asyncio.to_thread(
                            poke_api.fetch_pokemon_data,
                            chosen["name"],
                            get_year_level_cap(int(subasta_state.get("current_year", 1))),
                        )
                        result["acquisition_year"] = int(subasta_state.get("current_year", 1))
                        result["acquisition_tier"] = chosen["tier"]
                        result["fusion_types"] = chosen.get("combination")
                        result["is_fusion"] = True
                        pokemon.append(result)
                        p_ord = orders_engine.get_player_order_state(subasta_state, username)
                        if p_ord and not p_ord.get("chimera_fusion_name"):
                            p_ord["chimera_fusion_name"] = result.get("name")
                        orders_engine.add_order_notification(
                            subasta_state, username, f"💋 Alquimia Prohibida exitosa: nació {result.get('name')}!", "reward"
                        )
                        ok, msg = True, "Pacto de Alquimia Prohibida resuelto."
                    else:
                        orders_engine.add_order_notification(
                            subasta_state, username, "💋 Alquimia Prohibida falló: ambos Pokémon se perdieron.", "warning"
                        )
                        ok, msg = True, "Pacto de Alquimia Prohibida resuelto."
                else:
                    await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona 2 Pokémon distintos para fusionar."}})
                    return True
            else:
                ok, msg = orders_engine.apply_order_exclusive_event(
                    subasta_state, username, event, payload=message, shop_prices=ITEM_SHOP_PRICES
                )
                if not ok:
                    await manager.send_personal(websocket, {"event": "error", "data": {"message": msg}})
                    return True

            event["result_message"] = msg
            roulette_payload = event.get("roulette_data")
            player["resolved_turn"] = True
            orders_engine.evaluate_all_players_missions(subasta_state)
            self._advance_after_event_resolution(subasta_state)
            save_game_session(session_id, self.key, subasta_state)
            if roulette_payload:
                await manager.send_personal(websocket, {
                    "event": "subasta_mystery_box_result",
                    "data": roulette_payload,
                })
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_reroll_roulette":
            # Gula: Re-roll Glotón (devorar el premio de una ruleta y volver a girar gratis, máx. 2 veces por año)
            player = subasta_state["players"].get(username)
            p_order = orders_engine.get_player_order_state(subasta_state, username)
            if not player or not p_order or p_order.get("order_key") != "gula":
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Solo la Orden de Gula dispone del Re-roll Glotón."}})
                return True
            if orders_engine.get_gula_rerolls_remaining(subasta_state, username) <= 0:
                p_order["pending_roulette_reroll"] = None
                await manager.send_personal(websocket, {"event": "error", "data": {"message": f"Ya usaste tus {orders_data.GULA_REROLLS_PER_YEAR} Re-rolls Glotones de este Año."}})
                return True
            pending = p_order.get("pending_roulette_reroll")
            if not pending:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "No tienes ninguna tirada de ruleta pendiente de re-roll."}})
                return True

            old_reward = pending["reward_name"]
            pool = pending["pool"]
            box_name = pending["box_name"]
            # Retirar el premio devorado
            remove_item_from_inventory(player, old_reward)
            alt_pool = [r for r in pool if r != old_reward] or pool
            new_reward = random.choice(alt_pool)
            add_item_to_inventory(player, new_reward)
            p_order["pending_roulette_reroll"] = None

            year_key = str(int(subasta_state.get("current_year", 1)))
            used_map = p_order.setdefault("gula_rerolls_used_by_year", {})
            used_map[year_key] = int(used_map.get(year_key, 0)) + 1
            remaining_after = orders_engine.get_gula_rerolls_remaining(subasta_state, username)

            orders_engine.add_order_notification(
                subasta_state,
                username,
                f"🍔 Re-roll Glotón: devoraste {old_reward} y obtuviste {new_reward}! (Te quedan {remaining_after}/{orders_data.GULA_REROLLS_PER_YEAR} este Año)",
                "reward",
            )
            save_game_session(session_id, self.key, subasta_state)
            await manager.send_personal(websocket, {
                "event": "subasta_mystery_box_result",
                "data": {
                    "box_name": f"{box_name} (Re-roll 🍔)",
                    "store_title": f"TIENDA AÑO {int(subasta_state.get('current_year', 1))}",
                    "reward": {
                        "type": "item",
                        "name": new_reward,
                        "display": new_reward,
                    },
                    "pool": pool,
                    "can_reroll": False,
                    "rerolled_from": old_reward,
                },
            })
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_fusion_choose_lujuria":
            # Lujuria: elegir 1 de las 2 combinaciones sorteadas en la fusión
            player = subasta_state["players"].get(username)
            if not player:
                return True
            pending = player.get("pending_lujuria_fusion")
            choice_idx = message.get("choice_index")
            if not pending or not isinstance(choice_idx, int) or not 0 <= choice_idx < len(pending.get("options", [])):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selección de fusión inválida."}})
                return True

            chosen = pending["options"][choice_idx]
            sacrificed_names = pending.get("sacrificed", [])
            player.pop("pending_lujuria_fusion", None)

            result = await asyncio.to_thread(
                poke_api.fetch_pokemon_data,
                chosen["name"],
                get_year_level_cap(int(subasta_state.get("current_year", 1))),
            )
            result["acquisition_year"] = int(subasta_state.get("current_year", 1))
            result["acquisition_tier"] = chosen["tier"]
            result["fusion_types"] = chosen.get("combination")
            result["is_fusion"] = True
            player.setdefault("pokemon", []).append(result)

            p_order = orders_engine.get_player_order_state(subasta_state, username)
            if p_order and not p_order.get("chimera_fusion_name"):
                p_order["chimera_fusion_name"] = result.get("name")
            orders_engine.evaluate_and_grant_mission_rewards(subasta_state, username)

            save_game_session(session_id, self.key, subasta_state)
            await manager.send_personal(websocket, {
                "event": "subasta_fusion_result",
                "data": {"pokemon": result, "sacrificed": sacrificed_names, "failed": False},
            })
            await self._broadcast_subasta_state(session, manager)
            return True

        # ── Acciones de Subasta ──────────────────────────────────────────────
        if action == "subasta_create_pokemon_box":
            player = subasta_state["players"].get(username)
            if not player:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "No se encontró tu jugador en esta partida."}})
                return True

            boxes = ensure_player_pokemon_boxes(player)
            box_number = len(boxes) + 1
            boxes.append({"id": f"box-{box_number}", "name": f"Caja {box_number}"})
            save_game_session(session_id, self.key, subasta_state)
            await self._send_subasta_state_to_user(session, manager, username)
            return True

        elif action == "subasta_move_pokemon_box":
            player = subasta_state["players"].get(username)
            poke_idx = message.get("poke_index")
            target_box_id = message.get("box_id")
            if not player:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "No se encontró tu jugador en esta partida."}})
                return True
            if not isinstance(poke_idx, int) or isinstance(poke_idx, bool) or not 0 <= poke_idx < len(player.get("pokemon", [])):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona un Pokémon válido."}})
                return True

            boxes = ensure_player_pokemon_boxes(player)
            if not isinstance(target_box_id, str) or target_box_id not in {box["id"] for box in boxes}:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona una caja válida."}})
                return True

            player["pokemon"][poke_idx]["box_id"] = target_box_id
            save_game_session(session_id, self.key, subasta_state)
            await self._send_subasta_state_to_user(session, manager, username)
            return True

        elif action == "subasta_reorder_pokemon":
            player = subasta_state["players"].get(username)
            poke_idx = message.get("poke_index")
            target_box_id = message.get("box_id")
            target_position = message.get("target_position")
            if not player:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "No se encontró tu jugador en esta partida."}})
                return True
            pokemon = player.get("pokemon", [])
            if not isinstance(poke_idx, int) or isinstance(poke_idx, bool) or not 0 <= poke_idx < len(pokemon):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona un Pokémon válido."}})
                return True
            if not isinstance(target_position, int) or isinstance(target_position, bool) or target_position < 0:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona un espacio válido de la caja."}})
                return True

            boxes = ensure_player_pokemon_boxes(player)
            valid_box_ids = {box["id"] for box in boxes}
            if not isinstance(target_box_id, str) or target_box_id not in valid_box_ids:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona una caja válida."}})
                return True

            default_box_id = boxes[0]["id"]
            box_indexes = [
                index for index, poke in enumerate(pokemon)
                if (poke.get("box_id") or default_box_id) == target_box_id
            ]
            if poke_idx not in box_indexes:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "El Pokémon ya no está en esa caja."}})
                return True

            box_pokemon = [pokemon[index] for index in box_indexes]
            source_position = box_indexes.index(poke_idx)
            moved_pokemon = box_pokemon.pop(source_position)
            insert_position = min(target_position, len(box_pokemon))
            box_pokemon.insert(insert_position, moved_pokemon)
            for index, reordered_pokemon in zip(box_indexes, box_pokemon):
                pokemon[index] = reordered_pokemon

            save_game_session(session_id, self.key, subasta_state)
            await self._send_subasta_state_to_user(session, manager, username)
            return True

        elif action == "subasta_bid":
            if (subasta_state.get("orders_system") or {}).get("draft_active"):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Esperando a que todos los jugadores elijan su Orden y Misión secreta."}})
                return True

            bid_amount = int(message.get("bid_amount", 0))
            auction = subasta_state.get("current_auction")
            if not auction or auction.get("finished") or auction.get("winner"):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "La subasta ya terminó."}})
                return True

            if username in auction.get("no_touch_players", []):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "No puedes apostar en esta ronda por el evento Se Mira Pero NO se Toca."}})
                return True

            if auction.get("high_bidder") == username:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Ya eres el mayor pujador de esta subasta."}})
                return True

            order_bid_error = orders_engine.validate_order_bid_rules(subasta_state, username, auction, bid_amount)
            if order_bid_error:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": order_bid_error}})
                return True

            player = subasta_state["players"].get(username)
            if not player:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Jugador no encontrado."}})
                return True

            if bid_amount % MIN_BID_INCREMENT != 0:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": f"La puja debe ser múltiplo de {format_money_k(MIN_BID_INCREMENT)}."}})
                return True

            bid_increment = (
                NO_SE_CONTAR_BID_INCREMENT
                if player.get("no_se_contar_active")
                else MIN_BID_INCREMENT
            )
            minimum_valid_bid = auction["current_bid"] + bid_increment
            if (
                player.get("no_se_contar_active")
                and (bid_amount - auction["current_bid"]) % bid_increment != 0
            ):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "No Sé Contar: tus pujas deben aumentar de $50K en $50K hasta ganar una subasta."}})
                return True
            if bid_amount < minimum_valid_bid:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": f"La puja debe superar los {format_money_k(auction['current_bid'])} en incrementos de {format_money_k(bid_increment)}."}})
                return True

            cur_year_bid = int(subasta_state.get("current_year", 1))
            effective_bid_cost = get_player_effective_auction_cost(player, bid_amount, auction, cur_year_bid)
            if int(player.get("money", 0)) < effective_bid_cost:
                await manager.send_personal(websocket, {
                    "event": "error",
                    "data": {
                        "message": f"No tienes suficiente dinero para esa puja (coste: {format_money_k(effective_bid_cost)}, tu saldo: {format_money_k(int(player.get('money', 0)))})."
                    },
                })
                return True
            orders_engine.on_auction_lot_bid_placed(subasta_state, username, auction, bid_amount)
            auction["current_bid"] = bid_amount
            auction["high_bidder"] = username

            # Actualizar pistas y estado de revelado según la puja
            hint_thresholds = auction.get("hint_thresholds")
            if not hint_thresholds:
                current_year = int(subasta_state.get("current_year", 1))
                year_starting_money = subasta_state.get("year_starting_money", {}).get(
                    current_year,
                    subasta_state.get("year_starting_money", {}).get(
                        str(current_year),
                        subasta_state.get("starting_money", 100000)
                    )
                )
                auction_poke_count = get_auction_poke_count(subasta_state, current_year)
                reveal_price = calculate_reveal_price(year_starting_money, auction_poke_count)
                hint_thresholds = calculate_hint_thresholds(
                    auction.get("base_price", 50000),
                    reveal_price,
                    auction.get("buyout_price", 100000)
                )
                auction["reveal_price"] = reveal_price
                auction["hint_thresholds"] = hint_thresholds

            auction["hints"] = poke_api.get_auction_hints(auction["pokemon"], bid_amount, hint_thresholds)
            if bid_amount >= auction.get("reveal_price", float("inf")):
                auction["pokemon_revealed"] = True

            queue_bid_session_save(session)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_fold":
            auction = subasta_state.get("current_auction")
            if not auction or auction.get("finished"):
                return True

            if username == auction.get("high_bidder"):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "No puedes retirarte mientras eres el mayor pujador."}})
                return True

            order_fold_error = orders_engine.validate_order_fold_rules(subasta_state, username, auction)
            if order_fold_error:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": order_fold_error}})
                return True

            if username not in auction["folded_players"]:
                auction["folded_players"].append(username)

            active_players = [u for u in subasta_state["player_order"] if u not in auction["folded_players"]]
            if len(active_players) <= 1 and auction.get("high_bidder") in active_players:
                winner = auction["high_bidder"]
                auction["winner"] = winner
                auction["awaiting_secret_choice"] = True
                await maybe_trigger_ditto_impostor_reveal(
                    auction,
                    get_year_level_cap(int(subasta_state.get("current_year", 1))),
                )

            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_buyout":
            if (subasta_state.get("orders_system") or {}).get("draft_active"):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Esperando a que todos los jugadores elijan su Orden y Misión secreta."}})
                return True

            auction = subasta_state.get("current_auction")
            if not auction or auction.get("finished") or auction.get("winner"):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "La subasta ya terminó."}})
                return True

            if username in auction.get("no_touch_players", []) or username in auction.get("huelga_blocked_players", []):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "No puedes apostar en esta ronda por un efecto activo."}})
                return True

            player = subasta_state["players"].get(username)
            if not player:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Fondos insuficientes para compra directa."}})
                return True

            use_master_ball = bool(message.get("use_master_ball", False))
            used_master_ball = False
            if use_master_ball:
                inv = normalize_item_inventory(player.get("items", {}))
                if inv.get(orders_data.MASTER_BALL_ITEM, 0) <= 0:
                    await manager.send_personal(websocket, {"event": "error", "data": {"message": "No tienes ninguna Master Ball disponible."}})
                    return True
                remove_item_from_inventory(player, orders_data.MASTER_BALL_ITEM)
                buyout_price = 0
                used_master_ball = True
            else:
                buyout_price, _ = orders_engine.calculate_player_buyout_price(
                    subasta_state, username, int(auction["buyout_price"])
                )
                cur_year_bo = int(subasta_state.get("current_year", 1))
                effective_buyout_cost = get_player_effective_auction_cost(player, buyout_price, auction, cur_year_bo)
                if int(player.get("money", 0)) < effective_buyout_cost:
                    await manager.send_personal(websocket, {
                        "event": "error",
                        "data": {
                            "message": f"No tienes suficiente dinero para la compra directa (coste: {format_money_k(effective_buyout_cost)}, tu saldo: {format_money_k(int(player.get('money', 0)))})."
                        },
                    })
                    return True

            prev_bidder = auction.get("high_bidder")
            if prev_bidder and prev_bidder != username:
                auction["previous_bidder"] = prev_bidder
            auction["current_bid"] = buyout_price
            auction["high_bidder"] = username
            auction["winner"] = username
            auction["finished"] = True
            auction["awaiting_secret_choice"] = True
            auction["pokemon_revealed"] = True
            auction["was_buyout"] = True
            auction["used_master_ball"] = used_master_ball
            hint_thresholds = auction.get("hint_thresholds", {})
            auction["hints"] = poke_api.get_auction_hints(auction["pokemon"], max(buyout_price, int(auction["buyout_price"])), hint_thresholds)
            await maybe_trigger_ditto_impostor_reveal(
                auction,
                get_year_level_cap(int(subasta_state.get("current_year", 1))),
            )

            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_secret_choice":
            auction = subasta_state.get("current_auction")
            if not auction or auction.get("winner") != username:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "No eres el ganador de la subasta."}})
                return True

            if not auction.get("awaiting_secret_choice") or auction.get("awarded"):
                return True

            auction["awaiting_secret_choice"] = False
            auction["awarded"] = True

            keep_secret = bool(message.get("keep_secret", False))
            player = subasta_state["players"][username]
            current_year = int(subasta_state.get("current_year", 1))
            radar_active = (
                player.get("pokeradar_year") == current_year
                and bool(player.get("pokeradar_types"))
            )
            winning_types = (auction.get("pokemon") or {}).get("types") or []
            radar_matches = bool(set(player.get("pokeradar_types") or []).intersection(winning_types))
            pokeradar_discount = radar_active and radar_matches
            pokeradar_penalty = radar_active and not radar_matches
            debt_active = bool(player.get("a_deuda_active"))
            if auction.get("used_master_ball"):
                cost = 0
            else:
                cost = calculate_auction_cost(
                    auction["current_bid"],
                    pokeradar_discount,
                    debt_active,
                    pokeradar_penalty=pokeradar_penalty,
                )

            if keep_secret:
                secret_cost = math.ceil(cost * 0.1)
                if player["money"] >= cost + secret_cost:
                    cost += secret_cost
                    won_pokemon = auction["pokemon"].copy()
                    won_pokemon["is_hidden"] = True
                    auction["pokemon"]["is_hidden"] = True
                    auction["publicly_revealed"] = False
                else:
                    won_pokemon = auction["pokemon"].copy()
                    won_pokemon["is_hidden"] = False
                    auction["pokemon"]["is_hidden"] = False
                    auction["publicly_revealed"] = True
            else:
                won_pokemon = auction["pokemon"].copy()
                won_pokemon["is_hidden"] = False
                auction["pokemon"]["is_hidden"] = False
                auction["publicly_revealed"] = True

            player["money"] = max(0, int(player.get("money", 0)) - cost)
            instant_purchase_price = int(auction.get("buyout_price", cost))
            won_pokemon["instant_purchase_price"] = (
                calculate_auction_cost(
                    instant_purchase_price,
                    pokeradar_discount,
                    debt_active,
                    pokeradar_penalty=pokeradar_penalty,
                )
            )
            won_pokemon["acquisition_year"] = current_year
            won_pokemon["acquisition_tier"] = auction.get("phase_tier", "normal")
            player["pokemon"].append(won_pokemon)
            orders_engine.on_auction_lot_won(
                subasta_state,
                username,
                auction,
                won_pokemon,
                was_buyout=bool(auction.get("was_buyout")),
                used_master_ball=bool(auction.get("used_master_ball")),
            )
            player.pop("no_se_contar_active", None)
            player.pop("a_deuda_active", None)
            if radar_active and radar_matches:
                player.pop("pokeradar_types", None)
                player.pop("pokeradar_year", None)
            auction["finished"] = True
            auction["reveal_hold_until"] = None
            subasta_state["auction_turn_index"] += 1

            # Incrementar el contador de pokémon ganados en la fase actual
            phase_won = subasta_state.setdefault("phase_pokemon_won", {})
            phase_won[username] = phase_won.get(username, 0) + 1
            subasta_state["current_phase_rounds_completed"] = (
                int(subasta_state.get("current_phase_rounds_completed", 0) or 0) + 1
            )

            # Cuando el ganador elige revelar, damos 5 segundos para que todos lo vean antes de avanzar.
            if not keep_secret:
                auction["reveal_hold_until"] = time.time() + self.reveal_hold_seconds
                auction["pokemon"]["is_hidden"] = False
                auction["publicly_revealed"] = True
                save_game_session(session_id, self.key, subasta_state)
                await self._broadcast_subasta_state(session, manager)
                asyncio.create_task(self._advance_after_reveal_delay(session, session_id, manager))
                return True

            await self._advance_auction_flow(session)
            await asyncio.to_thread(save_game_session, session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_resolve_event":
            current_stage = subasta_state["current_stage"]
            if current_stage not in (3, 7, 11):
                return True

            player = subasta_state["players"].get(username)
            event = subasta_state["current_turn_events"].get(username)

            if player and event and not player.get("resolved_turn"):
                if event.get("awaiting_confirmation"):
                    return True
                if event.get("is_order_exclusive"):
                    ok, msg = orders_engine.apply_order_exclusive_event(
                        subasta_state, username, event, payload=message, shop_prices=ITEM_SHOP_PRICES
                    )
                    if not ok:
                        await manager.send_personal(websocket, {"event": "error", "data": {"message": msg}})
                        return True
                    event["result_message"] = msg
                    if event.get("roulette_data"):
                        await manager.send_personal(websocket, {
                            "event": "subasta_mystery_box_result",
                            "data": event["roulette_data"],
                        })
                else:
                    before_money = int(player.get("money", 0))
                    summary = events_data.apply_event_to_player(player, event)
                    earned = max(0, int(player.get("money", 0)) - before_money)
                    if earned > 0:
                        p_order = orders_engine.get_player_order_state(subasta_state, username)
                        if p_order:
                            m = p_order.setdefault("metrics", {})
                            m["events_and_farm_earned"] = int(m.get("events_and_farm_earned", 0)) + earned
                    ev_type = event.get("type")
                    cur_year = int(subasta_state.get("current_year", 1))
                    if ev_type == "pokemon_blind":
                        player["blind_auction_year"] = cur_year + 1
                        player["blind_auction_rounds_remaining"] = int(event.get("blind_rounds", 3))
                    elif ev_type == "no_se_contar":
                        player["no_se_contar_active"] = True
                    elif ev_type == "a_deuda":
                        player["a_deuda_active"] = True
                    elif ev_type == "se_mira_no_se_toca":
                        player["se_mira_no_se_toca_year"] = cur_year + 1
                        player["se_mira_no_se_toca_remaining"] = 2
                    elif ev_type == "auction_informant":
                        player["informant_auction_year"] = cur_year + 1
                        player["informant_auction_rounds_remaining"] = 3
                    elif ev_type == "farming_compass":
                        fb = player.setdefault("farming_bonus_by_year", {})
                        fb[str(cur_year)] = round(float(fb.get(str(cur_year), 0.0)) + 0.20, 2)
                        event["result_message"] = "🧭 Brújula activada: +20% de probabilidad de éxito en el Farmeo de este año."
                    elif ev_type == "hostile_weather":
                        fb = player.setdefault("farming_bonus_by_year", {})
                        fb[str(cur_year)] = round(float(fb.get(str(cur_year), 0.0)) - 0.20, 2)
                        event["result_message"] = "🌧️ Clima Hostil activo: -20% de probabilidad de éxito en el Farmeo de este año."
                    elif ev_type == "closed_zone":
                        z_key = event.get("closed_zone_key") or random.choice(list(FARMING_ZONES.keys()))
                        cz = player.setdefault("closed_farming_zones_by_year", {})
                        z_list = list(cz.get(str(cur_year), []) or [])
                        if z_key not in z_list:
                            z_list.append(z_key)
                        cz[str(cur_year)] = z_list
                        z_name = FARMING_ZONES.get(z_key, {}).get("name", z_key)
                        event["result_message"] = f"🚫 La zona {z_name} quedó clausurada para tu Fase de Farmeo de este año."
                    elif ev_type == "shop_vip_coupon":
                        player["vip_shop_coupons"] = int(player.get("vip_shop_coupons") or 0) + 1
                        event["result_message"] = "🏷️ Recibiste 1 Cupón VIP de Tienda (50% de descuento hasta $100K en tu próxima compra)."
                    elif ev_type == "shop_customs":
                        player["shop_customs_year"] = cur_year
                        event["result_message"] = "🛃 Aduana de Tienda activa: todos los precios de la Tienda te costarán +20% este año."
                    elif ev_type in ("ev_training_boost", "ev_training_fatigue"):
                        delta = int(event.get("ev_delta", 60 if ev_type == "ev_training_boost" else -60))
                        eb = player.setdefault("ev_cap_bonus_by_year", {})
                        eb[str(cur_year)] = int(eb.get(str(cur_year), 0)) + delta
                        new_cap = get_player_ev_cap_for_year(player, cur_year)
                        sign = "+" if delta > 0 else ""
                        event["result_message"] = f"Tu límite de EVs para el Año {cur_year} cambió en {sign}{delta} (nuevo tope: {new_cap} EVs)."
                    elif ev_type == "broken_bag":
                        inv = normalize_item_inventory(player.get("items", {}))
                        if inv:
                            lost_item = random.choice(list(inv.keys()))
                            remove_item_from_inventory(player, lost_item, 1)
                            event["result_message"] = f"🎒 Mochila Rota: perdiste 1× {lost_item} de tu inventario."
                        else:
                            penalty = min(int(player.get("money", 0)), 50000)
                            player["money"] = int(player.get("money", 0)) - penalty
                            event["result_message"] = f"🎒 Mochila Rota: no tenías objetos y perdiste {format_money_k(penalty)}."
                    elif ev_type == "sticky_items":
                        locked_names = []
                        for poke in player.get("pokemon", []):
                            if isinstance(poke, dict) and (poke.get("item") or poke.get("held_item")):
                                poke["item_locked"] = True
                                locked_names.append(f"{poke.get('name', 'Pokémon')} ({poke.get('item') or poke.get('held_item')})")
                        if locked_names:
                            event["result_message"] = (
                                f"🧲 Objetos Pegajosos: quedaron fijados permanentemente los ítems de {len(locked_names)} Pokémon "
                                f"({', '.join(locked_names[:5])}{'...' if len(locked_names) > 5 else ''})."
                            )
                        else:
                            event["result_message"] = "🧲 Objetos Pegajosos: no tenías ningún objeto equipado en tus Pokémon en este momento."
                    elif ev_type == "registration_tax":
                        tax = int(event.get("tax_amount", 80000))
                        paid = min(int(player.get("money", 0)), tax)
                        player["money"] = int(player.get("money", 0)) - paid
                        event["result_message"] = f"🧾 Impuesto de Inscripción: pagaste {format_money_k(paid)} para el Torneo Final."
                    elif ev_type == "unstable_nature":
                        pokes = [p for p in player.get("pokemon", []) if isinstance(p, dict)]
                        count = min(int(event.get("affected_count", 6)), len(pokes))
                        affected = random.sample(pokes, count) if count > 0 else []
                        changed_labels = []
                        for poke in affected:
                            old_nat = poke.get("nature")
                            options = [n for n in poke_api.POKEMON_NATURES if n != old_nat] or list(poke_api.POKEMON_NATURES)
                            new_nat = random.choice(options)
                            poke["nature"] = new_nat
                            changed_labels.append(f"{poke.get('name', 'Pokémon')} → {new_nat}")
                        if changed_labels:
                            event["result_message"] = f"🎲 Naturaleza Inestable afectó a {len(changed_labels)} Pokémon: {', '.join(changed_labels)}."
                        else:
                            event["result_message"] = "🎲 Naturaleza Inestable: no tenías Pokémon en tu caja."
                player["resolved_turn"] = True
                orders_engine.evaluate_all_players_missions(subasta_state)

                self._advance_after_event_resolution(subasta_state)

            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_confirm_event_result":
            if subasta_state["current_stage"] not in (3, 7, 11):
                return True

            player = subasta_state["players"].get(username)
            event = subasta_state["current_turn_events"].get(username)
            if (
                not player
                or not event
                or player.get("resolved_turn")
                or not event.get("awaiting_confirmation")
                or event.get("type") not in ("coinflip", "wonder_trade", "black_market_box", "lab_doping")
            ):
                return True

            event["awaiting_confirmation"] = False
            player["resolved_turn"] = True
            self._advance_after_event_resolution(subasta_state)
            await asyncio.to_thread(save_game_session, session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_change_nature":
            current_stage = subasta_state["current_stage"]
            if current_stage not in (3, 7, 11):
                return True

            player = subasta_state["players"].get(username)
            event = subasta_state["current_turn_events"].get(username)
            poke_idx = message.get("poke_index")
            nature = message.get("nature")

            if not player or not event or player.get("resolved_turn") or event.get("type") != "nature_change":
                return True
            if not isinstance(poke_idx, int) or not 0 <= poke_idx < len(player.get("pokemon", [])):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona un Pokémon válido."}})
                return True
            if nature not in poke_api.POKEMON_NATURES:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona una naturaleza válida."}})
                return True

            poke = player["pokemon"][poke_idx]
            if nature == poke.get("nature"):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Elige una naturaleza distinta a la actual."}})
                return True

            poke["nature"] = nature
            player["resolved_turn"] = True
            self._advance_after_event_resolution(subasta_state)
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_pokemon_traffic":
            current_stage = subasta_state["current_stage"]
            if current_stage not in (3, 7, 11):
                return True

            player = subasta_state["players"].get(username)
            event = subasta_state["current_turn_events"].get(username)

            if not player or not event or player.get("resolved_turn") or event.get("type") != "pokemon_traffic":
                return True

            poke_idx = message.get("poke_index")

            # Rechazar la oferta (poke_index = -1)
            if poke_idx is None or poke_idx == -1:
                player["resolved_turn"] = True
                self._advance_after_event_resolution(subasta_state)
                save_game_session(session_id, self.key, subasta_state)
                await self._broadcast_subasta_state(session, manager)
                return True

            if not isinstance(poke_idx, int) or not 0 <= poke_idx < len(player.get("pokemon", [])):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona un Pokémon válido."}})
                return True

            # Eliminar el Pokémon y dar el dinero
            player["pokemon"].pop(poke_idx)
            traffic_amount = event.get("traffic_amount", 0)
            player["money"] += traffic_amount
            if traffic_amount > 0:
                p_order = orders_engine.get_player_order_state(subasta_state, username)
                if p_order:
                    m = p_order.setdefault("metrics", {})
                    m["events_and_farm_earned"] = int(m.get("events_and_farm_earned", 0)) + traffic_amount
            player["resolved_turn"] = True
            orders_engine.evaluate_all_players_missions(subasta_state)

            self._advance_after_event_resolution(subasta_state)
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_wonder_trade":
            if subasta_state["current_stage"] not in (3, 7, 11):
                return True

            player = subasta_state["players"].get(username)
            event = subasta_state["current_turn_events"].get(username)
            if not player or not event or player.get("resolved_turn") or event.get("type") != "wonder_trade":
                return True

            poke_idx = message.get("poke_index")
            if not isinstance(poke_idx, int) or not 0 <= poke_idx < len(player.get("pokemon", [])):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona un Pokémon válido para intercambiar."}})
                return True

            pokemon = player["pokemon"][poke_idx]
            acquisition_year = int(pokemon.get("acquisition_year", subasta_state.get("current_year", 1)))
            acquisition_tier = pokemon.get("acquisition_tier")
            if acquisition_tier not in ("normal", "mega", "legendary"):
                acquisition_tier = "mega" if poke_api.is_mega_pokemon(pokemon) else "normal"

            replacement = await asyncio.to_thread(
                poke_api.get_random_pokemon_from_tier,
                acquisition_tier,
                acquisition_year,
                get_year_level_cap(int(subasta_state.get("current_year", acquisition_year))),
            )
            replacement["acquisition_year"] = acquisition_year
            replacement["acquisition_tier"] = acquisition_tier

            held_item = pokemon.get("item") or pokemon.get("held_item")
            if held_item:
                add_item_to_inventory(player, held_item)
            player["pokemon"][poke_idx] = replacement
            event["result_pokemon"] = {
                "name": replacement.get("name", "Pokémon"),
                "image_url": replacement.get("image_url", ""),
                "is_shiny": bool(replacement.get("is_shiny")),
            }
            event["result_message"] = f"Intercambio realizado: recibiste a {event['result_pokemon']['name']}."
            event["awaiting_confirmation"] = True
            clear_pokeradar_if_matching_pokemon(
                player,
                replacement,
                int(subasta_state.get("current_year", acquisition_year)),
            )
            player["resolved_turn"] = False
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_event_coinflip":
            player = subasta_state["players"].get(username)
            event = subasta_state["current_turn_events"].get(username)
            if (
                subasta_state["current_stage"] not in (3, 7, 11)
                or not player
                or not event
                or player.get("resolved_turn")
                or event.get("type") != "coinflip"
            ):
                return True

            max_bet = int(event.get("max_bet", 100000))
            amount = message.get("amount")
            if type(amount) is not int or not 1 <= amount <= max_bet:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": f"La apuesta debe ser entre $0.001K y {format_money_k(max_bet)}."}})
                return True
            if player.get("money", 0) < amount:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "No tienes suficiente dinero para esa apuesta."}})
                return True

            if random.random() < 0.5:
                player["money"] += amount
                p_order = orders_engine.get_player_order_state(subasta_state, username)
                if p_order:
                    m = p_order.setdefault("metrics", {})
                    m["events_and_farm_earned"] = int(m.get("events_and_farm_earned", 0)) + amount
                orders_engine.evaluate_all_players_missions(subasta_state)
                event["coinflip_won"] = True
                event["result_message"] = f"¡Ganaste el Coinflip! Recibiste {format_money_k(amount)} y duplicaste tu apuesta."
            else:
                player["money"] -= amount
                event["coinflip_won"] = False
                event["result_message"] = f"Perdiste el Coinflip y los {format_money_k(amount)} apostados."
            event["coinflip_amount"] = amount
            event["awaiting_confirmation"] = True
            player["resolved_turn"] = False
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_event_master_disk":
            player = subasta_state["players"].get(username)
            event = subasta_state["current_turn_events"].get(username)
            if (
                subasta_state["current_stage"] not in (3, 7, 11)
                or not player
                or not event
                or player.get("resolved_turn")
                or event.get("type") != "master_disk"
            ):
                return True
            if player.get("money", 0) < 50000:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Necesitas $50K para aceptar la oferta."}})
                return True

            cur_year = int(subasta_state.get("current_year", 1))
            player["money"] -= 50000
            bonus_tm = random.choice(list(poke_api.TM_MOVES))
            add_item_to_inventory(player, bonus_tm, 1)
            years_set = set(player.get("tm_preservation_years") or [])
            years_set.add(cur_year)
            if cur_year < 3:
                years_set.add(cur_year + 1)
            player["tm_preservation_years"] = sorted(years_set)
            player["tm_preservation_rate"] = 0.35
            event["result_message"] = (
                f"💿 Oferta aceptada: recibiste {bonus_tm} al instante y tendrás 35% de probabilidad de conservar cada MT al usarla."
            )
            player["resolved_turn"] = True
            self._advance_after_event_resolution(subasta_state)
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_event_pokeradar":
            player = subasta_state["players"].get(username)
            event = subasta_state["current_turn_events"].get(username)
            current_year = int(subasta_state.get("current_year", 1))
            if (
                subasta_state["current_stage"] not in (3, 7)
                or not player
                or not event
                or player.get("resolved_turn")
                or event.get("type") != "pokeradar"
                or current_year not in (1, 2)
            ):
                return True

            selected_types = message.get("types")
            if isinstance(selected_types, str):
                selected_types = [selected_types]
            if (
                not isinstance(selected_types, list)
                or len(selected_types) != 1
                or selected_types[0] not in poke_api.POKEMON_TYPES
            ):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona un tipo Pokémon válido."}})
                return True

            next_year = current_year + 1
            if player.get("pokeradar_year") == current_year:
                player["pokeradar_next_types"] = selected_types
                player["pokeradar_next_year"] = next_year
            else:
                player["pokeradar_types"] = selected_types
                player["pokeradar_year"] = next_year
            event["result_message"] = (
                f"📡 Pokeradar Calibrado para el Año {next_year}: tu primer Pokémon de tipo {selected_types[0]} "
                "costará 40% menos; mientras no lo consigas, los de otro tipo costarán +15% extra."
            )
            player["resolved_turn"] = True
            self._advance_after_event_resolution(subasta_state)
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_event_champion_relic":
            player = subasta_state["players"].get(username)
            event = subasta_state["current_turn_events"].get(username)
            if (
                subasta_state["current_stage"] not in (3, 7, 11)
                or not player
                or not event
                or player.get("resolved_turn")
                or event.get("type") != "champion_relic"
            ):
                return True

            choice = message.get("choice")
            if choice == "omnipiedra":
                add_item_to_inventory(player, OMNIPIEDRA_ITEM, 1)
                event["result_message"] = "✨ Reliquia del Campeón: recibiste 1× OmniPiedra."
            elif choice == "mint":
                mint_item = message.get("mint_item")
                if mint_item not in MINT_ITEMS:
                    await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona una Menta válida."}})
                    return True
                add_item_to_inventory(player, mint_item, 1)
                player["money"] = int(player.get("money", 0)) + 75000
                p_order = orders_engine.get_player_order_state(subasta_state, username)
                if p_order:
                    m = p_order.setdefault("metrics", {})
                    m["events_and_farm_earned"] = int(m.get("events_and_farm_earned", 0)) + 75000
                orders_engine.evaluate_all_players_missions(subasta_state)
                event["result_message"] = f"✨ Reliquia del Campeón: recibiste 1× {mint_item} y +$75K."
            else:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Elige OmniPiedra o Menta + $75K."}})
                return True

            player["resolved_turn"] = True
            self._advance_after_event_resolution(subasta_state)
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_event_black_market":
            player = subasta_state["players"].get(username)
            event = subasta_state["current_turn_events"].get(username)
            if (
                subasta_state["current_stage"] not in (3, 7, 11)
                or not player
                or not event
                or player.get("resolved_turn")
                or event.get("type") != "black_market_box"
            ):
                return True

            if not message.get("accept"):
                event["result_message"] = "Rechazaste la Caja Sorpresa del Mercado Negro."
                player["resolved_turn"] = True
                self._advance_after_event_resolution(subasta_state)
                save_game_session(session_id, self.key, subasta_state)
                await self._broadcast_subasta_state(session, manager)
                return True

            if int(player.get("money", 0)) < 60000:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Necesitas $60K para comprar la Caja Sorpresa."}})
                return True

            player["money"] -= 60000
            roll = random.random()
            if roll < 0.40:
                reward = random.choice(events_data.BLACK_MARKET_TIER_S_POOL)
                add_item_to_inventory(player, reward, 1)
                event["result_message"] = f"🎰 ¡Premio Mayor del Mercado Negro! Recibiste 1× {reward}."
            elif roll < 0.75:
                tms = random.sample(list(poke_api.TM_MOVES), min(2, len(poke_api.TM_MOVES)))
                for tm in tms:
                    add_item_to_inventory(player, tm, 1)
                event["result_message"] = f"🎰 Caja del Mercado Negro: recibiste 2 MTs ({', '.join(tms)})."
            else:
                berry = random.choice(events_data.COMPETITIVE_BERRIES_POOL)
                add_item_to_inventory(player, berry, 1)
                event["result_message"] = f"🎰 Mala suerte en el Mercado Negro: solo salió 1× {berry}."

            event["awaiting_confirmation"] = True
            player["resolved_turn"] = False
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_event_risky_expedition":
            player = subasta_state["players"].get(username)
            event = subasta_state["current_turn_events"].get(username)
            if (
                subasta_state["current_stage"] not in (3, 7)
                or not player
                or not event
                or player.get("resolved_turn")
                or event.get("type") != "risky_expedition"
            ):
                return True

            if message.get("accept"):
                cur_year = int(subasta_state.get("current_year", 1))
                player["risky_expedition_year"] = cur_year
                event["result_message"] = "⛏️ Expedición Arriesgada aceptada: tu probabilidad de éxito en Farmeo se divide a la mitad (/2), pero cada éxito da doble recompensa."
            else:
                event["result_message"] = "Rechazaste la Expedición Arriesgada."

            player["resolved_turn"] = True
            self._advance_after_event_resolution(subasta_state)
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_event_supply_liquidation":
            player = subasta_state["players"].get(username)
            event = subasta_state["current_turn_events"].get(username)
            if (
                subasta_state["current_stage"] not in (3, 7, 11)
                or not player
                or not event
                or player.get("resolved_turn")
                or event.get("type") != "supply_liquidation"
            ):
                return True

            if not message.get("accept"):
                event["result_message"] = "Rechazaste el Intercambio de Suministros."
                player["resolved_turn"] = True
                self._advance_after_event_resolution(subasta_state)
                save_game_session(session_id, self.key, subasta_state)
                await self._broadcast_subasta_state(session, manager)
                return True

            item_name = message.get("item_name")
            inv = normalize_item_inventory(player.get("items", {}))
            if not item_name or inv.get(item_name, 0) <= 0:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona un objeto válido de tu inventario."}})
                return True

            remove_item_from_inventory(player, item_name, 1)
            player["money"] = int(player.get("money", 0)) + 90000
            p_order = orders_engine.get_player_order_state(subasta_state, username)
            if p_order:
                m = p_order.setdefault("metrics", {})
                m["events_and_farm_earned"] = int(m.get("events_and_farm_earned", 0)) + 90000
            orders_engine.evaluate_all_players_missions(subasta_state)
            event["result_message"] = f"⚖️ Entregaste 1× {item_name} y recibiste +$90K al instante."
            player["resolved_turn"] = True
            self._advance_after_event_resolution(subasta_state)
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_event_lab_doping":
            player = subasta_state["players"].get(username)
            event = subasta_state["current_turn_events"].get(username)
            if (
                subasta_state["current_stage"] not in (7, 11)
                or not player
                or not event
                or player.get("resolved_turn")
                or event.get("type") != "lab_doping"
            ):
                return True

            if not message.get("accept"):
                event["result_message"] = "Rechazaste el Dopaje de Laboratorio."
                player["resolved_turn"] = True
                self._advance_after_event_resolution(subasta_state)
                save_game_session(session_id, self.key, subasta_state)
                await self._broadcast_subasta_state(session, manager)
                return True

            if int(player.get("money", 0)) < 90000:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Necesitas $90K para aceptar el Dopaje de Laboratorio."}})
                return True

            doping_year = int(event.get("doping_year", subasta_state.get("current_year", 2)))
            if doping_year <= 2:
                poke_idx = message.get("poke_index")
                if not isinstance(poke_idx, int) or not 0 <= poke_idx < len(player.get("pokemon", [])):
                    await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona un Pokémon válido."}})
                    return True
                player["money"] -= 90000
                poke = player["pokemon"][poke_idx]
                poke["ev_cap_bonus"] = int(poke.get("ev_cap_bonus") or 0) + 100
                poke["ev_cap_bonus_year"] = int(subasta_state.get("current_year", 2))
                new_cap = get_player_ev_cap_for_year(player, int(subasta_state.get("current_year", 2)), poke)
                event["result_message"] = (
                    f"💉 Pagaste $90K: {poke.get('name', 'Pokémon')} ganó +100 EVs de límite propio este año (tope: {new_cap} EVs)."
                )
                player["resolved_turn"] = True
                self._advance_after_event_resolution(subasta_state)
            else:
                player["money"] -= 90000
                reward = random.choice(events_data.CHOICE_LIFE_ORB_POOL)
                add_item_to_inventory(player, reward, 1)
                event["result_message"] = f"💉 Pagaste $90K y obtuviste 1× {reward}."
                event["awaiting_confirmation"] = True
                player["resolved_turn"] = False

            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_next_stage":
            if not can_control_room(session, username):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Solo un admin participante puede avanzar de etapa."}})
                return True

            cur = subasta_state["current_stage"]
            if cur < 13:
                if cur in (2, 6, 10):
                    orders_engine.on_auction_phase_completed(subasta_state)
                    subasta_state["current_auction"] = {}
                    subasta_state["phase_pokemon_won"] = {u: 0 for u in subasta_state.get("players", {})}
                    subasta_state.pop("auction_closed_notice", None)

                next_stage = cur + 1
                subasta_state["current_stage"] = next_stage
                if next_stage not in (4, 8, 12, 13):
                    subasta_state["trade_session"] = None

                # Transiciones especiales (Inicio de Año 2 y 3)
                if next_stage == 5:  # Inicio Año 2
                    subasta_state["current_year"] = 2
                    year_money = subasta_state.get("year_starting_money", {}).get(2, subasta_state.get("starting_money", 1000000))
                    for p_info in subasta_state["players"].values():
                        p_info["money"] += year_money
                        evolve_player_pokemon(p_info, 40)
                    has_phases = setup_year_auction_phases(subasta_state, 2)
                    if has_phases:
                        subasta_state["current_stage"] = 6  # Salta a Subasta Año 2
                        await self._ensure_playable_auction_or_advance_to_events(session)
                    else:
                        self._start_year_events(subasta_state, 7)

                elif next_stage == 9:  # Inicio Año 3
                    subasta_state["current_year"] = 3
                    year_money = subasta_state.get("year_starting_money", {}).get(3, subasta_state.get("starting_money", 1000000))
                    for p_info in subasta_state["players"].values():
                        p_info["money"] += year_money
                        evolve_player_pokemon(p_info, 100)
                        activate_pokeradar_for_year(p_info, 3)
                    has_phases = setup_year_auction_phases(subasta_state, 3)
                    if has_phases:
                        subasta_state["current_stage"] = 10  # Salta a Subasta Año 3
                        await self._ensure_playable_auction_or_advance_to_events(session)
                    else:
                        self._start_year_events(subasta_state, 11)

                elif next_stage in (3, 7, 11):
                    self._start_year_events(subasta_state, next_stage)
                elif next_stage in (4, 8, 12):
                    pvp_tournament.init_tournament_phase(subasta_state)

            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_admin_submit_match":
            if not can_control_room(session, username):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Solo un admin participante puede cargar resultados."}})
                return True

            if subasta_state["current_stage"] not in (4, 8, 12):
                return True

            player_one = message.get("player_one")
            player_two = message.get("player_two")
            points_one = message.get("points_one")
            points_two = message.get("points_two")
            players = subasta_state["players"]
            if (
                player_one not in players
                or player_two not in players
                or player_one == player_two
                or type(points_one) is not int
                or type(points_two) is not int
                or not 0 <= points_one <= 3
                or not 0 <= points_two <= 3
            ):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona dos jugadores distintos y asigna a cada uno entre 0 y 3 puntos."}})
                return True

            players[player_one]["points"] += points_one
            players[player_two]["points"] += points_two

            subasta_state.setdefault("match_history", []).append({
                "year": subasta_state["current_year"],
                "player_one": player_one,
                "points_one": points_one,
                "player_two": player_two,
                "points_two": points_two,
            })

            # Recalcular tabla de posiciones
            sorted_standings = sorted(
                [{"username": u, "points": p["points"]} for u, p in subasta_state["players"].items()],
                key=lambda x: x["points"],
                reverse=True
            )
            subasta_state["standings"] = sorted_standings

            # Hooks V2.0: Ira (combats_won y Espíritu de Revancha en farmeo) + Lujuria (Quimera Viviente)
            match_year = int(subasta_state.get("current_year", 1))
            if points_one != points_two:
                winner_u = player_one if points_one > points_two else player_two
                loser_u = player_two if points_one > points_two else player_one
                w_ord = orders_engine.get_player_order_state(subasta_state, winner_u)
                if w_ord and w_ord.get("confirmed"):
                    w_ord.setdefault("metrics", {})["combats_won"] = int(w_ord.get("metrics", {}).get("combats_won", 0)) + 1
                    winner_team = message.get("winner_pokemon_names")
                    if not isinstance(winner_team, list) or not winner_team:
                        winner_team = [p.get("name") for p in players[winner_u].get("pokemon", []) if p.get("name")]
                    w_ord["last_combat_won_pokemon_names"] = list(winner_team)
                l_ord = orders_engine.get_player_order_state(subasta_state, loser_u)
                if l_ord and l_ord.get("confirmed"):
                    loser_team = message.get("loser_pokemon_names")
                    if not isinstance(loser_team, list) or not loser_team:
                        loser_team = [p.get("name") for p in players[loser_u].get("pokemon", []) if p.get("name")]
                    l_ord["last_combat_lost_pokemon_names"] = list(loser_team)

            if match_year in (1, 2):
                for p_u, team_field in ((player_one, "player_one_pokemon"), (player_two, "player_two_pokemon")):
                    p_ord = orders_engine.get_player_order_state(subasta_state, p_u)
                    if p_ord and p_ord.get("order_key") == "lujuria":
                        played_years = p_ord.setdefault("chimera_pvp_played_years", [])
                        if match_year not in played_years:
                            played_years.append(match_year)
                        failed_years = p_ord.setdefault("chimera_pvp_failed_years", [])
                        chimera_name = p_ord.get("chimera_fusion_name")
                        submitted_team = message.get(team_field)
                        if not chimera_name:
                            p_ord["chimera_pvp_failed"] = True
                            if match_year not in failed_years:
                                failed_years.append(match_year)
                        elif isinstance(submitted_team, list) and submitted_team:
                            if chimera_name not in submitted_team:
                                p_ord["chimera_pvp_failed"] = True
                                if match_year not in failed_years:
                                    failed_years.append(match_year)

            orders_engine.evaluate_all_players_missions(subasta_state)

            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_save_trophy_selection":
            if subasta_state.get("current_stage") != 13 or not subasta_state.get("event_finished"):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "La selección de trofeo solo está disponible al finalizar el evento."}})
                return True
            standings = subasta_state.get("standings", [])
            highest_score = max((int(row.get("points", 0)) for row in standings), default=None)
            winners = [row.get("username") for row in standings if highest_score is not None and int(row.get("points", 0)) == highest_score]
            if username not in winners:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Solo el ganador puede elegir sus Pokémon para el trofeo."}})
                return True

            raw_indices = message.get("pokemon_indices", [])
            try:
                indices = [int(index) for index in raw_indices]
            except (TypeError, ValueError):
                indices = []
            owned_pokemon = subasta_state.get("players", {}).get(username, {}).get("pokemon", [])
            if len(indices) != 6 or len(set(indices)) != 6 or any(index < 0 or index >= len(owned_pokemon) for index in indices):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Elige exactamente seis Pokémon de tu colección."}})
                return True
            selected_ids = []
            for index in indices:
                try:
                    pokemon_id = int(owned_pokemon[index].get("id"))
                except (AttributeError, TypeError, ValueError):
                    pokemon_id = 0
                if pokemon_id <= 0:
                    await manager.send_personal(websocket, {"event": "error", "data": {"message": "Uno de tus Pokémon no tiene un ID válido para el trofeo."}})
                    return True
                selected_ids.append(pokemon_id)
            subasta_state.setdefault("trophy_selections", {})[username] = {
                "pokemon_indices": indices,
                "pokemon_ids": selected_ids,
                "pokemon_names": [owned_pokemon[index].get("name", "Pokémon") for index in indices],
            }
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_finalize_event":
            if not can_control_room(session, username):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Solo un admin participante puede finalizar la fase."}})
                return True

            current_stage = subasta_state["current_stage"]
            if current_stage not in (4, 8, 12):
                return True

            subasta_state["trade_session"] = None
            subasta_state["tournament_phase"] = None

            if current_stage == 12:
                subasta_state["current_stage"] = 13
                subasta_state["event_finished"] = True
            elif current_stage == 4:
                subasta_state["current_stage"] = 5
                subasta_state["farming_phase"] = {
                    "year": 1,
                    "status": "planning",
                    "assignments": {},
                    "confirmed": [],
                    "results": {},
                }
            elif current_stage == 8:
                subasta_state["current_stage"] = 9
                subasta_state["farming_phase"] = {
                    "year": 2,
                    "status": "planning",
                    "assignments": {},
                    "confirmed": [],
                    "results": {},
                }

            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_lock_pvp_team":
            if subasta_state.get("current_stage") not in (4, 8, 12):
                return True
            ok, err = pvp_tournament.lock_player_pvp_team(
                subasta_state,
                username,
                message.get("pokemon_indices", []),
            )
            if not ok:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": err}})
                return True
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_pvp_open_match":
            if subasta_state.get("current_stage") not in (4, 8, 12):
                return True
            match_id = str(message.get("match_id") or "")
            ok, err, match, newly_started = pvp_tournament.open_match_for_user(
                subasta_state, match_id, username
            )
            if not ok or not match:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": err}})
                return True
            tournament = subasta_state["tournament_phase"]
            role = pvp_tournament.get_viewer_role(match, username)
            payload = pvp_tournament.build_pvp_update_payload(tournament, match, role, events=[])
            await manager.send_personal(websocket, {"event": "pvp_battle_update", "data": payload})
            if newly_started or role == "spectator":
                save_game_session(session_id, self.key, subasta_state)
                await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_pvp_close_spectate":
            match_id = str(message.get("match_id") or "")
            pvp_tournament.remove_spectator(subasta_state, match_id, username)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_pvp_select_lead":
            if subasta_state.get("current_stage") not in (4, 8, 12):
                return True
            match_id = str(message.get("match_id") or "")
            try:
                slot_idx = int(message.get("slot_index", -1))
            except (TypeError, ValueError):
                slot_idx = -1
            ok, err, match, battle_started = pvp_tournament.select_lead_for_match(
                subasta_state, match_id, username, slot_idx
            )
            if not ok or not match:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": err}})
                return True
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_pvp_match_update(session, manager, match, raw_events=[])
            if battle_started:
                await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_pvp_submit_action":
            if subasta_state.get("current_stage") not in (4, 8, 12):
                return True
            match_id = str(message.get("match_id") or "")
            ok, err, match, raw_events, resolved = pvp_tournament.submit_pvp_action(
                subasta_state=subasta_state,
                match_id=match_id,
                username=username,
                action_type=str(message.get("action_type") or ""),
                choice=str(message.get("choice") or ""),
                mega=bool(message.get("mega", False)),
            )
            if not ok or not match:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": err}})
                return True
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_pvp_match_update(
                session, manager, match, raw_events=raw_events if resolved else []
            )
            if resolved:
                await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_pvp_cancel_action":
            if subasta_state.get("current_stage") not in (4, 8, 12):
                return True
            match_id = str(message.get("match_id") or "")
            ok, err, match = pvp_tournament.cancel_pvp_action(subasta_state, match_id, username)
            if not ok or not match:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": err}})
                return True
            await self._broadcast_pvp_match_update(session, manager, match, raw_events=[])
            return True

        elif action == "subasta_pvp_surrender":
            if subasta_state.get("current_stage") not in (4, 8, 12):
                return True
            match_id = str(message.get("match_id") or "")
            ok, err, match, raw_events = pvp_tournament.surrender_pvp_match(
                subasta_state, match_id, username
            )
            if not ok or not match:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": err}})
                return True
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_pvp_match_update(session, manager, match, raw_events=raw_events)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_admin_resolve_pvp_match":
            if not can_control_room(session, username):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Solo un admin puede adjudicar un cruce."}})
                return True
            if subasta_state.get("current_stage") not in (4, 8, 12):
                return True
            match_id = str(message.get("match_id") or "")
            winner_username = str(message.get("winner") or "")
            ok, err, match = pvp_tournament.admin_resolve_pvp_match(
                subasta_state, match_id, winner_username
            )
            if not ok or not match:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": err}})
                return True
            save_game_session(session_id, self.key, subasta_state)
            if match.get("active_battle"):
                await self._broadcast_pvp_match_update(
                    session, manager, match,
                    raw_events=[{"type": "MESSAGE", "text": f"⚖️ El Host adjudicó la victoria a {winner_username}."}],
                )
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_set_farming_assignment":
            current_stage = subasta_state.get("current_stage")
            if current_stage not in (5, 9):
                return True

            farming = subasta_state.setdefault("farming_phase", {})
            if farming.get("status") == "revealing":
                return True

            player = subasta_state.get("players", {}).get(username)
            if not player:
                return True

            raw_assignments = message.get("assignments") or {}
            player_pokemon = player.get("pokemon", [])
            max_pokes = len(player_pokemon)
            farm_year = int(farming.get("year", subasta_state.get("current_year", 1)))
            closed_zones_map = player.get("closed_farming_zones_by_year") or {}
            closed_zones = set(closed_zones_map.get(str(farm_year), closed_zones_map.get(farm_year, [])) or [])
            valid_assignments = {}
            seen_indices = set()

            for zone_key, indices in raw_assignments.items():
                if zone_key not in FARMING_ZONES:
                    continue
                if zone_key in closed_zones and indices:
                    z_name = FARMING_ZONES[zone_key]["name"]
                    await manager.send_personal(websocket, {"event": "error", "data": {"message": f"🚫 La zona {z_name} está clausurada para ti este año."}})
                    continue
                zone_valid = []
                for idx in indices:
                    try:
                        idx_int = int(idx)
                    except (ValueError, TypeError):
                        continue
                    if 0 <= idx_int < max_pokes and idx_int not in seen_indices:
                        seen_indices.add(idx_int)
                        zone_valid.append(idx_int)
                        if len(zone_valid) == 3:
                            break
                if zone_valid:
                    valid_assignments[zone_key] = zone_valid

            farming.setdefault("assignments", {})[username] = valid_assignments
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_confirm_farming":
            current_stage = subasta_state.get("current_stage")
            if current_stage not in (5, 9):
                return True

            farming = subasta_state.setdefault("farming_phase", {})
            if farming.get("status") == "revealing":
                return True

            confirmed = farming.setdefault("confirmed", [])
            if username not in confirmed:
                confirmed.append(username)

            active_players = {
                p["username"] for p in session.get("players", [])
                if p.get("connected", False) and p["username"] in subasta_state.get("players", {})
            }
            if not active_players:
                active_players = set(subasta_state.get("players", {}).keys())

            if active_players and active_players.issubset(set(confirmed)):
                resolve_farming_phase(subasta_state)

            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_admin_force_resolve_farming":
            if not can_control_room(session, username):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Solo un admin puede resolver la fase de farmeo."}})
                return True

            current_stage = subasta_state.get("current_stage")
            if current_stage not in (5, 9):
                return True

            resolve_farming_phase(subasta_state)
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_admin_advance_from_farming":
            if not can_control_room(session, username):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Solo un admin participante puede avanzar al siguiente año."}})
                return True

            current_stage = subasta_state.get("current_stage")
            if current_stage not in (5, 9):
                return True

            await self._advance_year_from_farming(session, subasta_state)
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_admin_skip_farming":
            if not can_control_room(session, username):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Solo un admin participante puede saltar la fase de farmeo."}})
                return True

            current_stage = subasta_state.get("current_stage")
            if current_stage not in (5, 9):
                return True

            await self._advance_year_from_farming(session, subasta_state)
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_trade_start":
            if subasta_state.get("current_stage") not in (4, 8, 12, 13):
                return True
            player = subasta_state["players"].get(username)
            target_username = message.get("target_username")
            poke_idx = int(message.get("poke_index", -1))
            inventory = normalize_item_inventory(player.get("items", {})) if player else {}
            current_trade = subasta_state.get("trade_session")
            if current_trade and current_trade.get("status") in ("selecting", "confirming"):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Ya hay un intercambio en curso."}})
                return True
            if not player or target_username not in subasta_state["players"] or target_username == username:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "El jugador elegido no es válido."}})
                return True
            if inventory.get("Cable Link", 0) <= 0 or not 0 <= poke_idx < len(player.get("pokemon", [])):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Necesitas un Cable Link y un Pokémon válido."}})
                return True
            offered = player["pokemon"][poke_idx].copy()
            subasta_state["trade_session"] = {
                "status": "selecting",
                "initiator": username,
                "target": target_username,
                "initiator_poke_index": poke_idx,
                "target_poke_index": None,
                "initiator_pokemon": offered,
                "target_pokemon": None,
                "confirms": {},
            }
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_trade_select":
            trade = subasta_state.get("trade_session")
            player = subasta_state["players"].get(username)
            poke_idx = int(message.get("poke_index", -1))
            if not trade or trade.get("status") != "selecting" or trade.get("target") != username:
                return True
            if not player or not 0 <= poke_idx < len(player.get("pokemon", [])):
                return True
            trade["target_poke_index"] = poke_idx
            trade["target_pokemon"] = player["pokemon"][poke_idx].copy()
            trade["status"] = "confirming"
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_trade_confirm":
            trade = subasta_state.get("trade_session")
            if not trade or trade.get("status") != "confirming" or username not in (trade.get("initiator"), trade.get("target")):
                return True
            trade.setdefault("confirms", {})[username] = True
            if len(trade["confirms"]) == 2:
                initiator = subasta_state["players"][trade["initiator"]]
                target = subasta_state["players"][trade["target"]]
                initiator_idx = trade["initiator_poke_index"]
                target_idx = trade["target_poke_index"]
                if (0 <= initiator_idx < len(initiator["pokemon"]) and
                        0 <= target_idx < len(target["pokemon"]) and
                        normalize_item_inventory(initiator.get("items", {})).get("Cable Link", 0) > 0):
                    initiator_pokemon = initiator["pokemon"][initiator_idx]
                    target_pokemon = target["pokemon"][target_idx]
                    initiator["pokemon"][initiator_idx], target["pokemon"][target_idx] = target_pokemon, initiator_pokemon
                    initiator["pokemon"][initiator_idx]["received_by_trade"] = True
                    target["pokemon"][target_idx]["received_by_trade"] = True
                    target_limit = get_year_level_cap(subasta_state.get("current_year", 1))
                    refresh_pokemon_evolution_status(initiator["pokemon"][initiator_idx], target_limit)
                    refresh_pokemon_evolution_status(target["pokemon"][target_idx], target_limit)
                    remove_item_from_inventory(initiator, "Cable Link")
                    trade["status"] = "completed"
                else:
                    trade["status"] = "cancelled"
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_trade_cancel":
            trade = subasta_state.get("trade_session")
            if not trade or username != trade.get("initiator"):
                return True

            subasta_state["trade_session"] = None
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action in ("subasta_item_assign", "subasta_item_equip"):
            item_name = message.get("item_name") or message.get("item")
            poke_idx = int(message.get("pokemon_index", message.get("poke_index", -1)))
            player = subasta_state["players"].get(username)

            if not item_name:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Debes elegir un objeto."}})
                return True
            if not player:
                return True

            if 0 <= poke_idx < len(player.get("pokemon", [])):
                poke = player["pokemon"][poke_idx]
                if poke_api.is_mega_pokemon(poke):
                    await manager.send_personal(websocket, {"event": "error", "data": {"message": "Los Pokémon Mega no pueden equipar objetos."}})
                    return True
                has_equipped = bool(poke.get("item") or poke.get("held_item"))
                if has_equipped and poke.get("item_locked"):
                    await manager.send_personal(websocket, {"event": "error", "data": {"message": "🧲 El objeto de este Pokémon está pegado por Objetos Pegajosos y no puede reemplazarse."}})
                    return True
                if has_equipped and is_sticky_items_lock_active(subasta_state, username):
                    await manager.send_personal(websocket, {"event": "error", "data": {"message": "🧲 Objetos Pegajosos está disponible este turno: no puedes cambiar objetos ya equipados hasta resolver tu evento."}})
                    return True

            if not assign_item_to_pokemon(player, poke_idx, item_name):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "No tienes ese objeto o el Pokémon es inválido."}})
                return True

            save_game_session(session_id, self.key, subasta_state)
            await self._send_subasta_state_to_user(session, manager, username)
            return True

        elif action == "subasta_use_ability_capsule":
            player = subasta_state["players"].get(username)
            poke_idx = message.get("poke_index")
            ability = message.get("ability")
            inventory = normalize_item_inventory(player.get("items", {})) if player else {}

            if not player or inventory.get("Capsula Habilidad", 0) <= 0:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "No tienes una Capsula Habilidad."}})
                return True
            if not isinstance(poke_idx, int) or not 0 <= poke_idx < len(player.get("pokemon", [])):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona un Pokémon válido."}})
                return True

            poke = player["pokemon"][poke_idx]
            abilities = poke.get("abilities") or []
            if ability not in abilities:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Esa habilidad no está disponible para este Pokémon."}})
                return True
            if ability == poke.get("ability"):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Elige una habilidad distinta a la actual."}})
                return True

            ability_index = abilities.index(ability)
            ability_slots = poke.get("ability_slots") or []
            poke["ability"] = ability
            poke["ability_slot"] = ability_slots[ability_index] if ability_index < len(ability_slots) else ability_index + 1
            remove_item_from_inventory(player, "Capsula Habilidad")
            save_game_session(session_id, self.key, subasta_state)
            await self._send_subasta_state_to_user(session, manager, username)
            return True

        elif action == "subasta_use_mint":
            player = subasta_state["players"].get(username)
            poke_idx = message.get("poke_index")
            item_name = message.get("item_name")
            mint_nature = item_name[:-5] if isinstance(item_name, str) and item_name.endswith(" Mint") else None
            inventory = normalize_item_inventory(player.get("items", {})) if player else {}

            if not player or not mint_nature or item_name not in MINT_ITEMS or inventory.get(item_name, 0) <= 0:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "No tienes esa Menta."}})
                return True
            if mint_nature not in poke_api.POKEMON_NATURES:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Esa Menta no corresponde a una naturaleza válida."}})
                return True
            if not isinstance(poke_idx, int) or not 0 <= poke_idx < len(player.get("pokemon", [])):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona un Pokémon válido."}})
                return True

            poke = player["pokemon"][poke_idx]
            if poke.get("nature") == mint_nature:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Esa Menta no cambiaría la naturaleza actual del Pokémon."}})
                return True

            poke["nature"] = mint_nature
            remove_item_from_inventory(player, item_name)
            save_game_session(session_id, self.key, subasta_state)
            await self._send_subasta_state_to_user(session, manager, username)
            return True

        elif action == "subasta_use_tm":
            player = subasta_state["players"].get(username)
            poke_idx = message.get("poke_index")
            item_name = message.get("item_name")
            move_name = poke_api.TM_MOVES.get(item_name) or (item_name[3:].strip() if isinstance(item_name, str) and item_name.startswith("MT ") else None)
            inventory = normalize_item_inventory(player.get("items", {})) if player else {}

            if not player or inventory.get(item_name, 0) <= 0 or not move_name:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "No tienes esa MT."}})
                return True
            if not isinstance(poke_idx, int) or not 0 <= poke_idx < len(player.get("pokemon", [])):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona un Pokémon válido."}})
                return True

            poke = player["pokemon"][poke_idx]
            if move_name not in (poke.get("tm_moves") or []):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Este Pokémon no puede aprender ese movimiento por MT."}})
                return True
            if not add_tm_to_pokemon(poke, move_name):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Este Pokémon ya conoce ese movimiento."}})
                return True

            cur_year = int(subasta_state.get("current_year", 1))
            preserve_years = set(player.get("tm_preservation_years") or [])
            if player.get("tm_preservation_year") == cur_year:
                preserve_years.add(cur_year)
            preserve_rate = float(player.get("tm_preservation_rate", 0.35 if player.get("tm_preservation_years") else 0.10))
            preserve_tm = (
                cur_year in preserve_years
                and random.random() < preserve_rate
            )
            if not preserve_tm:
                remove_item_from_inventory(player, item_name)
            save_game_session(session_id, self.key, subasta_state)
            await self._send_subasta_state_to_user(session, manager, username)
            return True

        elif action == "subasta_use_form_change":
            player = subasta_state["players"].get(username)
            poke_idx = message.get("poke_index")
            target_form = message.get("target_form")
            inventory = normalize_item_inventory(player.get("items", {})) if player else {}

            if not player or inventory.get("Cambia Formas", 0) <= 0:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "No tienes el ítem Cambia Formas."}})
                return True
            if not isinstance(poke_idx, int) or not 0 <= poke_idx < len(player.get("pokemon", [])):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona un Pokémon válido."}})
                return True

            poke = player["pokemon"][poke_idx]
            form_options = poke_api.get_pokemon_regional_form_options(poke)
            if not form_options:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Este Pokémon no tiene formas regionales disponibles."}})
                return True

            if target_form is None:
                target_form = form_options[0].get("target_name")

            valid_targets = {opt.get("target_name"): opt for opt in form_options}
            selected_option = valid_targets.get(str(target_form).lower()) or valid_targets.get(str(target_form))
            if not selected_option:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Esa forma regional no está disponible para este Pokémon."}})
                return True

            if not poke_api.apply_regional_form(poke, selected_option["target_name"]):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "No se pudo cambiar la forma regional del Pokémon."}})
                return True

            remove_item_from_inventory(player, "Cambia Formas")
            save_game_session(session_id, self.key, subasta_state)
            await self._send_subasta_state_to_user(session, manager, username)
            return True

        elif action == "subasta_item_remove":
            poke_idx = int(message.get("pokemon_index", message.get("poke_index", -1)))
            player = subasta_state["players"].get(username)

            if player and 0 <= poke_idx < len(player.get("pokemon", [])):
                poke = player["pokemon"][poke_idx]
                if poke.get("item_locked"):
                    await manager.send_personal(websocket, {"event": "error", "data": {"message": "🧲 El objeto de este Pokémon está pegado por Objetos Pegajosos y no puede desequiparse."}})
                    return True
                if (poke.get("item") or poke.get("held_item")) and is_sticky_items_lock_active(subasta_state, username):
                    await manager.send_personal(websocket, {"event": "error", "data": {"message": "🧲 Objetos Pegajosos está disponible este turno: no puedes desequipar objetos hasta resolver tu evento."}})
                    return True

            if not player or not remove_item_from_pokemon(player, poke_idx):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "El Pokémon no tiene un objeto equipado o es inválido."}})
                return True

            save_game_session(session_id, self.key, subasta_state)
            await self._send_subasta_state_to_user(session, manager, username)
            return True

        elif action in ("subasta_fusion_preview", "subasta_fusion"):
            if subasta_state.get("current_stage") not in (4, 8, 12):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "La fusión solo está disponible durante la preparación de Showdown."}})
                return True

            player = subasta_state["players"].get(username)
            inventory = normalize_item_inventory(player.get("items", {})) if player else {}
            pokemon = player.get("pokemon", []) if player else []
            first_idx = message.get("pokemon_index_one")
            second_idx = message.get("pokemon_index_two")
            if (
                not player
                or not isinstance(first_idx, int)
                or not isinstance(second_idx, int)
                or first_idx == second_idx
                or not 0 <= first_idx < len(pokemon)
                or not 0 <= second_idx < len(pokemon)
            ):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona dos Pokémon distintos y válidos."}})
                return True
            if len(pokemon) < 2:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Necesitas al menos dos Pokémon para fusionar."}})
                return True
            if action == "subasta_fusion" and inventory.get("DNA Splicers", 0) <= 0:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Necesitas una DNA Splicers para fusionar."}})
                return True

            fusion_year = int(subasta_state.get("current_year", 1))
            candidates = await asyncio.to_thread(get_fusion_pokemon_from_db)
            preview = build_fusion_preview(pokemon[first_idx], pokemon[second_idx], candidates, current_year=fusion_year)
            if not preview["pokemon"]:
                await manager.send_personal(websocket, {"event": "subasta_fusion_preview", "data": preview})
                return True

            if action == "subasta_fusion_preview":
                await manager.send_personal(websocket, {"event": "subasta_fusion_preview", "data": preview})
                return True

            order_key = orders_engine.get_player_order_key(subasta_state, username)
            if order_key == "lujuria" and len(preview.get("pokemon", [])) >= 2:
                # Lujuria Pasiva (Alquimia Genética): sortear 2 resultados distintos y dejar elegir al jugador
                option_one = choose_fusion_candidate(preview)
                if option_one:
                    remaining_entries = [
                        entry for entry in preview.get("pokemon", [])
                        if entry.get("name") != option_one.get("name")
                    ]
                    if remaining_entries:
                        second_preview = {
                            **preview,
                            "pokemon": remaining_entries,
                        }
                        option_two = choose_fusion_candidate(second_preview)
                    else:
                        option_two = None
                else:
                    option_two = choose_fusion_candidate(preview)
                options = [opt for opt in (option_one, option_two) if opt]
                sacrificed_names = [pokemon[first_idx].get("name", "Pokémon"), pokemon[second_idx].get("name", "Pokémon")]
                for index in sorted((first_idx, second_idx), reverse=True):
                    consumed = pokemon.pop(index)
                    held_item = consumed.get("item") or consumed.get("held_item")
                    if held_item:
                        add_item_to_inventory(player, held_item)
                remove_item_from_inventory(player, "DNA Splicers")

                if not options:
                    save_game_session(session_id, self.key, subasta_state)
                    await manager.send_personal(websocket, {
                        "event": "subasta_fusion_result",
                        "data": {
                            "pokemon": None,
                            "sacrificed": sacrificed_names,
                            "failed": True,
                            "message": "algo fallo y los dos pokemon fallecieron",
                        },
                    })
                    await self._broadcast_subasta_state(session, manager)
                    return True

                player["pending_lujuria_fusion"] = {
                    "options": options,
                    "sacrificed": sacrificed_names,
                }
                save_game_session(session_id, self.key, subasta_state)
                await manager.send_personal(websocket, {
                    "event": "subasta_lujuria_fusion_choices",
                    "data": {
                        "options": options,
                        "sacrificed": sacrificed_names,
                    },
                })
                await self._broadcast_subasta_state(session, manager)
                return True

            chosen = choose_fusion_candidate(preview)
            sacrificed_names = [pokemon[first_idx].get("name", "Pokémon"), pokemon[second_idx].get("name", "Pokémon")]

            # Devolver los objetos equipados a la mochila antes de sacrificar.
            for index in sorted((first_idx, second_idx), reverse=True):
                consumed = pokemon.pop(index)
                held_item = consumed.get("item") or consumed.get("held_item")
                if held_item:
                    add_item_to_inventory(player, held_item)
            remove_item_from_inventory(player, "DNA Splicers")

            if not chosen:
                save_game_session(session_id, self.key, subasta_state)
                await manager.send_personal(websocket, {
                    "event": "subasta_fusion_result",
                    "data": {
                        "pokemon": None,
                        "sacrificed": sacrificed_names,
                        "failed": True,
                        "message": "algo fallo y los dos pokemon fallecieron",
                    },
                })
                await self._broadcast_subasta_state(session, manager)
                return True

            result = await asyncio.to_thread(
                poke_api.fetch_pokemon_data,
                chosen["name"],
                get_year_level_cap(int(subasta_state.get("current_year", 1))),
            )
            result["acquisition_year"] = int(subasta_state.get("current_year", 1))
            result["acquisition_tier"] = chosen["tier"]
            result["fusion_types"] = chosen.get("combination")
            result["is_fusion"] = True
            player.setdefault("pokemon", []).append(result)
            p_ord_f = orders_engine.get_player_order_state(subasta_state, username)
            if p_ord_f and not p_ord_f.get("chimera_fusion_name"):
                p_ord_f["chimera_fusion_name"] = result.get("name")
            orders_engine.evaluate_and_grant_mission_rewards(subasta_state, username)
            save_game_session(session_id, self.key, subasta_state)
            await manager.send_personal(websocket, {
                "event": "subasta_fusion_result",
                "data": {"pokemon": result, "sacrificed": sacrificed_names, "failed": False},
            })
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_recycle_items":
            stage = subasta_state.get("current_stage")
            if stage not in (4, 8, 12):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "El Reciclador solo está disponible en las fases de preparación (Etapas 4, 8 y 12)."}})
                return True

            player = subasta_state["players"].get(username)
            if not player:
                return True

            raw_items = message.get("items")
            choice_item = message.get("choice_item")
            if not isinstance(raw_items, list) or len(raw_items) != 3:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Debes elegir exactamente 3 objetos para reciclar."}})
                return True

            selected_items = [str(i or "").strip() for i in raw_items]
            inventory = normalize_item_inventory(player.get("items", {}))
            needed_counts: Dict[str, int] = {}
            for item_name in selected_items:
                needed_counts[item_name] = needed_counts.get(item_name, 0) + 1
            for item_name, qty_needed in needed_counts.items():
                if inventory.get(item_name, 0) < qty_needed:
                    await manager.send_personal(websocket, {"event": "error", "data": {"message": f"No tienes suficientes copias de {item_name}."}})
                    return True

            current_year = int(subasta_state.get("current_year", 1) or 1)
            ok, res = recycler.resolve_recycle(selected_items, year=current_year, choice_item=choice_item)
            if not ok:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": res.get("error", "No se pudo reciclar.")}})
                return True

            for item_name in selected_items:
                remove_item_from_inventory(player, item_name, 1)
            reward_item = res["reward_item"]
            add_item_to_inventory(player, reward_item, 1)

            # Quest Global secreta (Proyecto Génesis): baja probabilidad de rescatar un Módulo de Genesect al reciclar
            found_drive = quests_engine.roll_recycle_genesect_drive(subasta_state, username)
            completion_evt = None
            if found_drive:
                res = {**res, "genesect_drive_found": found_drive}
                completion_evt = quests_engine.try_complete_proyecto_genesis(
                    subasta_state=subasta_state,
                    username=username,
                    add_item_fn=add_item_to_inventory,
                    fetch_pokemon_fn=lambda name, lvl: poke_api.fetch_pokemon_data(name, level_cap=lvl),
                    level_cap=get_year_level_cap(current_year),
                    ensure_boxes_fn=ensure_player_pokemon_boxes,
                )
                if completion_evt:
                    res["quest_completed"] = completion_evt["quest_key"]

            save_game_session(session_id, self.key, subasta_state)
            await manager.send_personal(websocket, {
                "event": "subasta_recycle_result",
                "data": res,
            })
            if completion_evt:
                await self._broadcast_subasta_state(session, manager)
            else:
                await self._send_subasta_state_to_user(session, manager, username)
            return True

        elif action == "subasta_shop_buy":
            stage = subasta_state.get("current_stage")
            if stage not in (4, 8, 12, 13):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "La tienda solo está disponible en las fases de confirmación de Showdown."}})
                return True

            item_name = message.get("item_name")
            if not item_name:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Debes indicar qué objeto quieres comprar."}})
                return True

            player = subasta_state["players"].get(username)
            if not player:
                return True

            current_year = int(subasta_state.get("current_year", 1))
            year_shop_items = YEAR_SHOP_ITEMS.get(current_year, YEAR_SHOP_ITEMS[1])
            if item_name == "Caja Misteriosa 1" and "Caja Misteriosa I" in year_shop_items:
                item_name = "Caja Misteriosa I"

            if item_name not in year_shop_items:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": f"Ese objeto no está disponible en la tienda del Año {current_year}."}})
                return True

            is_roulette = item_name in YEAR_SHOP_ROULETTES
            p_order = orders_engine.get_player_order_state(subasta_state, username)
            order_key = orders_engine.get_player_order_key(subasta_state, username)
            price = get_player_shop_item_price(player, item_name, current_year, subasta_state, username)

            if price > 0 and player["money"] < price:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "No tienes suficiente dinero para comprar ese objeto."}})
                return True

            # Consumir cupones gratuitos si el precio quedó en $0 por un cupón de Orden
            used_free_shop_ticket = False
            used_free_roulette_ticket = False
            claimed_dna_years = [int(y) for y in (player.get("free_dna_splicers_claimed_years") or [])]
            is_annual_free_dna = (item_name == "DNA Splicers" and current_year not in claimed_dna_years)
            if price == 0 and not is_annual_free_dna and p_order:
                if is_roulette and int(p_order.get("free_roulette_tickets", 0)) > 0:
                    p_order["free_roulette_tickets"] = int(p_order["free_roulette_tickets"]) - 1
                    used_free_roulette_ticket = True
                elif not is_roulette and int(p_order.get("free_shop_item_tickets", 0)) > 0:
                    p_order["free_shop_item_tickets"] = int(p_order["free_shop_item_tickets"]) - 1
                    used_free_shop_ticket = True

            # Gula Pasiva: 20% de probabilidad de que la ruleta no consuma dinero (tirada gratis)
            gula_free_spin = False
            if order_key == "gula" and is_roulette and price > 0 and random.random() < orders_data.GULA_FREE_SPIN_CHANCE:
                gula_free_spin = True
                actual_paid = 0
                orders_engine.add_order_notification(
                    subasta_state, username, f"🍔 ¡Apetito Voraz! Tu tirada de {item_name} salió GRATIS.", "reward"
                )
            else:
                actual_paid = price

            player["money"] -= actual_paid
            if (
                actual_paid > 0
                and int(player.get("vip_shop_coupons") or 0) > 0
                and not used_free_shop_ticket
                and not used_free_roulette_ticket
            ):
                player["vip_shop_coupons"] = max(0, int(player.get("vip_shop_coupons") or 0) - 1)
            if item_name == "DNA Splicers" and price == 0 and not used_free_shop_ticket:
                claimed_years = player.setdefault("free_dna_splicers_claimed_years", [])
                if current_year not in claimed_years:
                    claimed_years.append(current_year)

            # Actualizar métricas de tienda (Avaricia Derrochador, Gula Ludopatía / Acaparador)
            if p_order and p_order.get("confirmed"):
                metrics = p_order.setdefault("metrics", {})
                metrics["shop_spent_total"] = int(metrics.get("shop_spent_total", 0)) + actual_paid
                metrics["shop_items_bought"] = int(metrics.get("shop_items_bought", 0)) + 1
                if is_roulette:
                    metrics["roulettes_spun"] = int(metrics.get("roulettes_spun", 0)) + 1

            if item_name in ("Caja Misteriosa I", "Caja Misteriosa 1"):
                roll = random.random()
                reward_info = {}

                box_pool_preview = [
                    {"name": "Oran Berry", "display": "Oran Berry (x1)", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/oran-berry.png"},
                    {"name": "MT Earthquake", "display": "MT Earthquake", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/tm-normal.png"},
                    {"name": "MT Flamethrower", "display": "MT Flamethrower", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/tm-normal.png"},
                    {"name": "MT Shadow Ball", "display": "MT Shadow Ball", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/tm-normal.png"},
                    {"name": "Capsula Habilidad", "display": "Cápsula Habilidad", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/ability-capsule.png"},
                    {"name": "Porygon + Mejora", "display": "Porygon + Objeto Mejora", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/137.png"},
                    {"name": "$500K", "display": "$500K en efectivo", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/big-nugget.png"},
                    {"name": "Pokémon Shiny ✨", "display": "Pokémon Shiny Random ✨", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/shiny-stone.png"},
                ]

                if roll < 0.75:
                    add_item_to_inventory(player, "Oran Berry")
                    reward_info = {
                        "type": "item",
                        "name": "Oran Berry",
                        "display": "Oran Berry (x1)",
                        "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/oran-berry.png",
                    }
                elif roll < 0.80:
                    add_item_to_inventory(player, "MT Earthquake")
                    reward_info = {
                        "type": "item",
                        "name": "MT Earthquake",
                        "display": "MT Earthquake",
                        "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/tm-normal.png",
                    }
                elif roll < 0.85:
                    add_item_to_inventory(player, "MT Flamethrower")
                    reward_info = {
                        "type": "item",
                        "name": "MT Flamethrower",
                        "display": "MT Flamethrower",
                        "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/tm-normal.png",
                    }
                elif roll < 0.90:
                    add_item_to_inventory(player, "MT Shadow Ball")
                    reward_info = {
                        "type": "item",
                        "name": "MT Shadow Ball",
                        "display": "MT Shadow Ball",
                        "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/tm-normal.png",
                    }
                elif roll < 0.95:
                    add_item_to_inventory(player, "Capsula Habilidad")
                    reward_info = {
                        "type": "item",
                        "name": "Capsula Habilidad",
                        "display": "Cápsula Habilidad",
                        "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/ability-capsule.png",
                    }
                elif roll < 0.98:
                    porygon_data = poke_api.fetch_pokemon_data("Porygon", level_cap=20)
                    player.setdefault("pokemon", []).append(porygon_data)
                    clear_pokeradar_if_matching_pokemon(player, porygon_data, current_year)
                    add_item_to_inventory(player, "Up-Grade")
                    nature_str = porygon_data.get("nature", "Hardy")
                    ability_str = porygon_data.get("ability", "Trace")
                    reward_info = {
                        "type": "porygon",
                        "name": "Porygon + Mejora",
                        "display": f"¡Porygon ({nature_str} / {ability_str}) + Objeto Mejora (Up-Grade)!",
                        "image": porygon_data.get("image_url") or "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/137.png",
                        "pokemon": porygon_data,
                    }
                elif roll < 0.99:
                    player["money"] = player.get("money", 0) + 500000
                    reward_info = {
                        "type": "money",
                        "name": "$500K",
                        "display": "¡$500K en efectivo!",
                        "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/big-nugget.png",
                    }
                else:
                    from backend import database
                    box_year = int(subasta_state.get("current_year", 1))
                    box_level_cap = get_year_level_cap(box_year)
                    chosen_poke = database.get_random_pokemon_from_db(year=box_year, auction_type="normal")
                    if not chosen_poke:
                        chosen_poke = random.choice(poke_api.get_local_sample_pool("normal", box_year))
                    shiny_data = poke_api.fetch_pokemon_data(chosen_poke, level_cap=box_level_cap)
                    shiny_data["acquisition_year"] = box_year
                    shiny_data["acquisition_tier"] = "normal"
                    shiny_data["is_shiny"] = True
                    if shiny_data.get("shiny_image_url"):
                        shiny_data["image_url"] = shiny_data["shiny_image_url"]
                    player.setdefault("pokemon", []).append(shiny_data)
                    clear_pokeradar_if_matching_pokemon(player, shiny_data, current_year)
                    nature_str = shiny_data.get("nature", "Hardy")
                    ability_str = shiny_data.get("ability", "Static")
                    reward_info = {
                        "type": "shiny_pokemon",
                        "name": f"{shiny_data['name']} Shiny ✨",
                        "display": f"¡{shiny_data['name']} Shiny ✨ ({nature_str} / {ability_str})!",
                        "image": shiny_data.get("shiny_image_url") or shiny_data.get("image_url"),
                        "pokemon": shiny_data,
                    }

                await manager.send_personal(websocket, {
                    "event": "subasta_mystery_box_result",
                    "data": {
                        "box_name": "Caja Misteriosa I",
                        "reward": reward_info,
                        "pool": box_pool_preview,
                    },
                })
            elif item_name in YEAR_SHOP_ROULETTES:
                rewards = YEAR_SHOP_ROULETTES[item_name]
                chosen_reward = random.choice(rewards)
                add_item_to_inventory(player, chosen_reward)
                can_reroll = False
                if order_key == "gula" and p_order and orders_engine.get_gula_rerolls_remaining(subasta_state, username) > 0:
                    p_order["pending_roulette_reroll"] = {
                        "box_name": item_name,
                        "reward_name": chosen_reward,
                        "pool": list(rewards),
                    }
                    can_reroll = True
                elif order_key == "gula" and p_order:
                    p_order["pending_roulette_reroll"] = None
                await manager.send_personal(websocket, {
                    "event": "subasta_mystery_box_result",
                    "data": {
                        "box_name": item_name,
                        "store_title": f"TIENDA AÑO {current_year}",
                        "reward": {
                            "type": "item",
                            "name": chosen_reward,
                            "display": chosen_reward,
                        },
                        "pool": rewards,
                        "can_reroll": can_reroll,
                        "free_spin": gula_free_spin or used_free_roulette_ticket,
                    },
                })
            elif item_name == "Regalo del Primo jeque":
                jeque_pool_preview = [
                    {"name": "Galvantula", "display": "Galvantula", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/596.png"},
                    {"name": "Scolipede", "display": "Scolipede", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/545.png"},
                    {"name": "Sawk", "display": "Sawk", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/539.png"},
                    {"name": "Gardevoir", "display": "Gardevoir", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/282.png"},
                ]
                chosen_species = random.choice(["Galvantula", "Scolipede", "Sawk", "Gardevoir"])
                poke_data = poke_api.fetch_pokemon_data(chosen_species, level_cap=20)
                player.setdefault("pokemon", []).append(poke_data)
                clear_pokeradar_if_matching_pokemon(player, poke_data, current_year)
                nature_str = poke_data.get("nature", "Hardy")
                ability_str = poke_data.get("ability", "")
                reward_info = {
                    "type": "pokemon",
                    "name": poke_data["name"],
                    "display": f"¡{poke_data['name']} ({nature_str} / {ability_str})!",
                    "image": poke_data.get("image_url") or f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/{poke_data.get('id', 1)}.png",
                    "pokemon": poke_data,
                }
                await manager.send_personal(websocket, {
                    "event": "subasta_mystery_box_result",
                    "data": {
                        "box_name": "Regalo del Primo jeque",
                        "reward": reward_info,
                        "pool": jeque_pool_preview,
                    },
                })
            else:
                add_item_to_inventory(player, item_name)

            orders_engine.evaluate_and_grant_mission_rewards(subasta_state, username)
            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_sell_pokemon":
            if subasta_state.get("current_stage") not in (4, 8, 12):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Solo puedes vender Pokémon durante la preparación de Showdown."}})
                return True

            player = subasta_state["players"].get(username)
            if not player or player.get("money", 0) >= 0:
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Solo puedes vender Pokémon mientras tu saldo sea negativo."}})
                return True

            pokemon_index = int(message.get("pokemon_index", -1))
            pokemon = player.get("pokemon", [])
            if not 0 <= pokemon_index < len(pokemon):
                await manager.send_personal(websocket, {"event": "error", "data": {"message": "Selecciona un Pokémon válido para vender."}})
                return True

            sold_pokemon = pokemon.pop(pokemon_index)
            sell_value = get_pokemon_sell_value(sold_pokemon, subasta_state)
            equipped_item = sold_pokemon.get("item") or sold_pokemon.get("held_item")
            if equipped_item:
                add_item_to_inventory(player, equipped_item)
            player["money"] += sell_value

            save_game_session(session_id, self.key, subasta_state)
            await self._broadcast_subasta_state(session, manager)
            return True

        elif action == "subasta_select_moves":
            poke_idx = int(message.get("poke_index", 0))
            selected_moves = message.get("selected_moves", [])
            player = subasta_state["players"].get(username)

            if player and 0 <= poke_idx < len(player.get("pokemon", [])):
                poke = player["pokemon"][poke_idx]
                level_cap = get_year_level_cap(subasta_state["current_year"])
                allowed_moves = [m["name"] for m in poke.get("level_up_moves", []) if m["level"] <= level_cap]

                # Filtrar solo movimientos permitidos
                valid_moves = [m for m in selected_moves if m in allowed_moves][:4]
                if valid_moves:
                    poke["selected_moves"] = valid_moves
                    try:
                        from backend.engine.pkmn_ai_engine.core.moves_db import ensure_moves_registered
                        await asyncio.to_thread(
                            ensure_moves_registered,
                            valid_moves,
                            poke.get("primary_type", "Normal"),
                        )
                    except Exception as e:
                        print(f"[MOVES DB] Error registrando movimientos seleccionados: {e}")

                save_game_session(session_id, self.key, subasta_state)
                await self._send_subasta_state_to_user(session, manager, username)
            return True

        elif action == "subasta_set_pokemon_evs":
            from backend.engine.pkmn_ai_engine.core.adapter import (
                EV_STAT_KEYS,
                MAX_EV_PER_STAT,
                get_ev_cap_for_year,
            )

            try:
                poke_idx = int(message.get("poke_index", message.get("pokemon_index", -1)))
            except (TypeError, ValueError):
                poke_idx = -1

            raw_evs = message.get("evs")
            player = subasta_state["players"].get(username)

            if not player or not (0 <= poke_idx < len(player.get("pokemon", []))):
                await manager.send_personal(
                    websocket,
                    {"event": "error", "data": {"message": "Pokémon inválido para asignar EVs."}},
                )
                return True

            if not isinstance(raw_evs, dict):
                await manager.send_personal(
                    websocket,
                    {"event": "error", "data": {"message": "Formato de EVs inválido."}},
                )
                return True

            current_year = int(subasta_state.get("current_year", 1) or 1)
            target_poke = player["pokemon"][poke_idx]
            ev_cap = get_player_ev_cap_for_year(player, current_year, target_poke)

            clean_evs = {}
            for key in EV_STAT_KEYS:
                val = raw_evs.get(key, 0)
                try:
                    iv = int(val)
                except (TypeError, ValueError):
                    await manager.send_personal(
                        websocket,
                        {"event": "error", "data": {"message": f"Valor de EV inválido para {key}."}},
                    )
                    return True
                if iv < 0 or iv > MAX_EV_PER_STAT:
                    await manager.send_personal(
                        websocket,
                        {
                            "event": "error",
                            "data": {"message": f"Cada stat debe tener entre 0 y {MAX_EV_PER_STAT} EVs."},
                        },
                    )
                    return True
                clean_evs[key] = iv

            total_evs = sum(clean_evs.values())
            if total_evs > ev_cap:
                await manager.send_personal(
                    websocket,
                    {
                        "event": "error",
                        "data": {
                            "message": f"Excedes el límite de EVs para el Año {current_year} ({total_evs}/{ev_cap})."
                        },
                    },
                )
                return True

            player["pokemon"][poke_idx]["evs"] = clean_evs
            save_game_session(session_id, self.key, subasta_state)
            await self._send_subasta_state_to_user(session, manager, username)
            return True

        elif action == "subasta_evolve_pokemon":
            poke_idx = int(message.get("poke_index", 0))
            requested_target = message.get("target_name") or message.get("target_species")
            player = subasta_state["players"].get(username)

            if player and 0 <= poke_idx < len(player.get("pokemon", [])):
                poke = player["pokemon"][poke_idx]
                target_year = int(subasta_state.get("current_year", 1))
                target_limit = 20 if target_year == 1 else (40 if target_year == 2 else 100)
                current_level = int(poke.get("level", target_limit))
                all_options = poke_api.get_pokemon_all_evolution_options(poke.get("name"), max_level=100)

                if not all_options:
                    await manager.send_personal(websocket, {"event": "error", "data": {"message": "Este Pokémon no tiene una evolución disponible."}})
                    return True

                candidate_options = [
                    opt for opt in all_options
                    if not requested_target or opt.get("target", "").lower() == str(requested_target).lower()
                ]

                if not candidate_options:
                    await manager.send_personal(websocket, {"event": "error", "data": {"message": f"'{requested_target}' no es una evolución válida para este Pokémon."}})
                    return True

                inventory = normalize_item_inventory(player.get("items", {}))
                satisfied_option = None
                satisfied_item_to_consume = None
                first_error = ""

                for opt in candidate_options:
                    opt_item = opt.get("item")
                    opt_trade = bool(opt.get("trade"))
                    opt_friendship = bool(opt.get("friendship"))
                    opt_level = opt.get("level")
                    t_name = (opt.get("target") or "este Pokémon").capitalize()

                    has_req_item = True
                    item_to_consume = None
                    if opt_item:
                        item_to_consume = get_evolution_item_to_consume(opt_item, inventory)
                        has_req_item = item_to_consume is not None
                        if not has_req_item:
                            if not first_error:
                                first_error = f"Necesitas {opt_item} o {OMNIPIEDRA_ITEM} para evolucionar a {t_name}."
                            continue

                    if opt_trade and not opt_item and not poke.get("received_by_trade"):
                        if not first_error:
                            first_error = "Este Pokémon debe haber sido recibido mediante intercambio."
                        continue

                    if opt_friendship and target_year < 2:
                        if not first_error:
                            first_error = "La evolución por amistad está disponible a partir del Año 2."
                        continue

                    if target_year == 1 and not opt_item:
                        if not first_error:
                            first_error = "En el Año 1 solo se permiten evoluciones mediante objetos o piedras evolutivas."
                        continue

                    if opt_level is not None and current_level < opt_level:
                        if not first_error:
                            first_error = f"Este Pokémon necesita alcanzar el nivel {opt_level}."
                        continue

                    satisfied_option = opt
                    satisfied_item_to_consume = item_to_consume
                    break

                if not satisfied_option:
                    await manager.send_personal(websocket, {"event": "error", "data": {"message": first_error or "No cumples los requisitos para esta evolución."}})
                    return True

                selected_option = satisfied_option
                target_species = selected_option.get("target")

                if evolve_single_pokemon(poke, target_limit, target_name=target_species):
                    if satisfied_item_to_consume:
                        remove_item_from_inventory(player, satisfied_item_to_consume)
                    poke["selected_moves"] = (poke.get("selected_moves", []) or [])[:4]

                save_game_session(session_id, self.key, subasta_state)
                await self._broadcast_subasta_state(session, manager)
            return True

        return False


    def _start_year_events(self, subasta_state: dict, event_stage: int) -> None:
        subasta_state["current_stage"] = event_stage
        subasta_state["current_turn"] = 1
        for player in subasta_state["players"].values():
            player["resolved_turn"] = False

        year = int(subasta_state.get("current_year", 1))
        if get_year_event_count(subasta_state, year) == 0:
            subasta_state["current_stage"] = event_stage + 1
            subasta_state["current_turn_events"] = {}
            for player in subasta_state["players"].values():
                if player.get("blind_auction_year", 0) <= year:
                    player.pop("blind_auction_year", None)
            if subasta_state["current_stage"] in (4, 8, 12):
                pvp_tournament.init_tournament_phase(subasta_state)
            return

        self._generate_turn_events(subasta_state)

    def _generate_turn_events(self, subasta_state: dict):
        """Genera eventos de la categoría programada para cada jugador.

        En V2.0 (orders_system habilitado), ofrece 3 opciones a elegir por jugador,
        garantizando el evento exclusivo de su Orden para esa categoría hasta que lo elija una vez.
        """
        year = subasta_state["current_year"]
        turn = subasta_state.get("current_turn", 1)
        schedules = subasta_state.setdefault("event_category_schedules", {})
        year_schedules = schedules.get(year) or schedules.get(str(year))
        if not isinstance(year_schedules, dict):
            year_schedules = {}
            schedules[year] = year_schedules

        counts_by_year = subasta_state.get("year_event_counts", {})
        counts = counts_by_year.get(year) or counts_by_year.get(str(year)) or {
            "positive": subasta_state.get("turns_per_year", 3),
            "neutral": 0,
            "negative": 0,
        }
        orders_enabled = bool((subasta_state.get("orders_system") or {}).get("enabled"))
        current_events = {}
        current_choices = {}
        for username in subasta_state["players"]:
            schedule = year_schedules.get(username)
            if schedule is None:
                schedule = events_data.build_event_category_schedule(year, counts)
                year_schedules[username] = schedule
            if not 1 <= turn <= len(schedule):
                raise ValueError(f"No hay una categoría de evento programada para el turno {turn} del Año {year}.")
            player = subasta_state["players"][username]
            pokeradar_active = (
                player.get("pokeradar_year") == year
                and bool(player.get("pokeradar_types"))
            )
            excluded_event_types = []
            if pokeradar_active:
                excluded_event_types.append("pokeradar")
            if not normalize_item_inventory(player.get("items")):
                excluded_event_types.append("supply_liquidation")
            excluded_event_types = excluded_event_types or None
            category = schedule[turn - 1]

            if orders_enabled:
                p_order = orders_engine.get_player_order_state(subasta_state, username)
                exclusive_ev = None
                if p_order and p_order.get("confirmed") and p_order.get("order_key"):
                    used_map = p_order.get("exclusive_events_used") or {}
                    if not used_map.get(category):
                        exclusive_ev = orders_data.get_order_exclusive_event(
                            p_order["order_key"], category, year=year
                        )
                current_choices[username] = events_data.get_event_choices_for_year(
                    year,
                    turn,
                    category,
                    excluded_event_types,
                    order_exclusive_event=exclusive_ev,
                    count=3,
                )
                current_events[username] = None
            else:
                current_events[username] = events_data.get_random_event_for_year(
                    year,
                    turn,
                    category,
                    excluded_event_types,
                )
                current_choices[username] = None
        subasta_state["current_turn_events"] = current_events
        subasta_state["current_turn_event_choices"] = current_choices

    def _advance_after_event_resolution(self, subasta_state: dict):
        if not all(p.get("resolved_turn") for p in subasta_state["players"].values()):
            return
        if subasta_state["current_turn"] < get_year_event_count(subasta_state):
            subasta_state["current_turn"] += 1
            for player in subasta_state["players"].values():
                player["resolved_turn"] = False
            self._generate_turn_events(subasta_state)
        else:
            subasta_state["current_stage"] += 1
            if subasta_state["current_stage"] in (4, 8, 12):
                pvp_tournament.init_tournament_phase(subasta_state)

    async def _advance_year_from_farming(self, session: dict, subasta_state: dict):
        current_stage = subasta_state.get("current_stage")
        if current_stage == 5:
            orders_engine.on_year_transition(subasta_state, 1, 2, shop_prices=ITEM_SHOP_PRICES)
            subasta_state["current_year"] = 2
            year_money = subasta_state.get("year_starting_money", {}).get(2, subasta_state.get("starting_money", 1000000))
            for p_info in subasta_state["players"].values():
                p_info["money"] += year_money
                evolve_player_pokemon(p_info, 40)
            orders_engine.evaluate_all_players_missions(subasta_state)
            has_phases = setup_year_auction_phases(subasta_state, 2)
            if has_phases:
                subasta_state["current_stage"] = 6
                await self._ensure_playable_auction_or_advance_to_events(session)
            else:
                self._start_year_events(subasta_state, 7)
        elif current_stage == 9:
            orders_engine.on_year_transition(subasta_state, 2, 3, shop_prices=ITEM_SHOP_PRICES)
            subasta_state["current_year"] = 3
            year_money = subasta_state.get("year_starting_money", {}).get(3, subasta_state.get("starting_money", 1000000))
            for p_info in subasta_state["players"].values():
                p_info["money"] += year_money
                evolve_player_pokemon(p_info, 100)
                activate_pokeradar_for_year(p_info, 3)
            # Entrega de Legendarios Nivel 100 en Año 3 a quienes hayan completado su misión
            orders_engine.evaluate_all_players_missions(subasta_state)
            has_phases = setup_year_auction_phases(subasta_state, 3)
            if has_phases:
                subasta_state["current_stage"] = 10
                await self._ensure_playable_auction_or_advance_to_events(session)
            else:
                self._start_year_events(subasta_state, 11)

    async def _broadcast_subasta_state(self, session: dict, manager: Any):
        """Envía a cada jugador conectado su estado formateado."""
        session_id = session["id"]
        for user in session["subasta"]["player_order"]:
            await self._send_subasta_state_to_user(session, manager, user)

    async def _send_subasta_state_to_user(self, session: dict, manager: Any, username: str):
        """Envía el estado actualizado solo al jugador cuya información privada cambió."""
        state_for_user = self.get_player_sync_state(session, username)
        await manager.send_personal_to_user(session["id"], username, {
            "event": "subasta_state_update",
            "data": state_for_user
        })

    async def _broadcast_pvp_match_update(
        self,
        session: dict,
        manager: Any,
        match: dict,
        raw_events: Optional[List[Dict[str, Any]]] = None,
    ):
        """Envía el estado sanitizado del combate PvP a P1, P2 y todos los espectadores."""
        subasta_state = session.get("subasta") or {}
        tournament = subasta_state.get("tournament_phase")
        if not tournament:
            return
        session_id = session["id"]
        recipients = [(match["p1"], "p1"), (match["p2"], "p2")]
        for spec in match.get("spectators") or []:
            if spec not in (match["p1"], match["p2"]):
                recipients.append((spec, "spectator"))

        for target_user, role in recipients:
            payload = pvp_tournament.build_pvp_update_payload(
                tournament=tournament,
                match=match,
                viewer_role=role,
                events=raw_events if raw_events is not None else [],
            )
            await manager.send_personal_to_user(session_id, target_user, {
                "event": "pvp_battle_update",
                "data": payload,
            })
