"""
backend/modes/subasta_pokemon/events_data.py - Eventos aleatorios por turno para los Años 1, 2 y 3
"""

import random
from typing import Dict, List, Any, Optional
from backend.modes.subasta_pokemon.poke_api import TM_MOVES

ITEMS_POOL = [
    "Leftovers", "Life Orb", "Choice Band", "Choice Specs", "Choice Scarf",
    "Focus Sash", "Assault Vest", "Heavy-Duty Boots", "Eviolite", "Rocky Helmet"
]

BERRIES_POOL = [
    "Oran Berry", "Sitrus Berry", "Lum Berry", "Cheri Berry", "Chesto Berry",
    "Pecha Berry", "Rawst Berry", "Aspear Berry", "Leppa Berry", "Persim Berry",
    "Figy Berry", "Wiki Berry", "Mago Berry", "Aguav Berry", "Iapapa Berry",
    "Liechi Berry", "Ganlon Berry", "Salac Berry", "Petaya Berry", "Apicot Berry",
    "Custap Berry", "Occa Berry", "Passho Berry", "Wacan Berry", "Rindo Berry",
    "Yache Berry", "Chople Berry", "Shuca Berry", "Coba Berry", "Haban Berry",
    "Colbur Berry", "Babiri Berry", "Roseli Berry",
]

CABLE_LINK_ITEM = "Cable Link"
ABILITY_CAPSULE_ITEM = "Capsula Habilidad"
DNA_SPLICERS_ITEM = "DNA Splicers"
TM_BOOSTER_PACK_SIZE = 2

EVENTS_YEAR_1 = [
    {
        "id": "e1_cable_link",
        "category": "positive",
        "title": "🔗 Cable Link",
        "description": "Encontraste un Cable Link. Puedes usarlo para intercambiar un Pokémon en la fase de preparación.",
        "type": "item_grant",
        "granted_item": CABLE_LINK_ITEM,
    },
    {
        "id": "e1_dna_splicers",
        "category": "positive",
        "title": "🧬 DNA Splicers",
        "description": "Encontraste un DNA Splicers. Puedes fusionar dos Pokémon durante la preparación de Showdown.",
        "type": "item_grant",
        "granted_item": DNA_SPLICERS_ITEM,
    },
    {
        "id": "e1_objeto",
        "category": "positive",
        "title": "🎁 Hallazgo de Objeto",
        "description": "Encontraste un objeto competitivo tirado en la ruta.",
        "type": "item_grant",
    },
    {
        "id": "e1_cambio_naturaleza",
        "category": "positive",
        "title": "🌿 Cambio de Naturaleza",
        "description": "Un cuidador experto puede cambiar la naturaleza de uno de tus Pokémon.",
        "type": "nature_change",
    },
    {
        "id": "e2_capsula_habilidad",
        "category": "positive",
        "title": "💊 Capsula Habilidad",
        "description": "Encontraste una Capsula Habilidad. Puedes usarla para cambiar la habilidad de uno de tus Pokémon.",
        "type": "item_grant",
        "granted_item": ABILITY_CAPSULE_ITEM,
    },
    {
        "id": "e1_mt_booster_pack",
        "category": "positive",
        "title": "MT BOOSTER PACK",
        "description": "Encontraste un MT BOOSTER PACK con 2 MTs aleatorias.",
        "type": "tm_booster_pack",
    },
    {
        "id": "e1_rebuscar_basura",
        "category": "positive",
        "title": "🗑️ Rebuscar la Basura",
        "description": "Rebuscas en la basura y consigues 3 tiradas en la ruleta (5% Leftovers, 95% Baya aleatoria).",
        "type": "trash_scavenge",
    },
    {
        "id": "e1_trafico_pokemon",
        "category": "neutral",
        "title": "🕶️ Tráfico Pokémon",
        "description": "Un tipo sospechoso te ofrece dinero por uno de tus Pokémon. Perderás el Pokémon y ganarás entre $0K y $125K — cuanto más suba, más probable es que se detenga.",
        "type": "pokemon_traffic",
    },
    {
        "id": "e1_intercambio_prodigioso",
        "category": "neutral",
        "title": "🔄 Intercambio Prodigioso",
        "description": "Intercambia uno de tus Pokémon por otro al azar.",
        "type": "wonder_trade",
    },
    {
        "id": "e1_coinflip",
        "category": "neutral",
        "title": "🪙 Coinflip",
        "description": "Apuesta hasta $100K. Si ganas, duplicas la apuesta; si pierdes, pierdes lo apostado. También puedes rechazar la oferta.",
        "type": "coinflip",
    },
    {
        "id": "e1_maestro_disco",
        "category": "neutral",
        "title": "💿 Maestro Disco",
        "description": "Paga $100K para que durante todo el próximo año haya un 10% de probabilidad de conservar cada MT al usarla. También puedes rechazar la oferta.",
        "type": "master_disk",
    },
    {
        "id": "e1_pokeradar",
        "category": "neutral",
        "title": "📡 Pokeradar Descompuesto",
        "description": "Elige dos tipos. Durante el próximo año solo podrás pujar por Pokémon de esos tipos y pagarás la mitad por ellos. El efecto termina al conseguir uno.",
        "type": "pokeradar",
    },
    {
        "id": "e1_pokemon_ciego",
        "category": "negative",
        "title": "🙈 El Pokémon Ciego",
        "description": "En la primera ronda de la subasta del próximo año no podrás ver las pistas del Pokémon mientras se revelan.",
        "type": "pokemon_blind",
    },
    {
        "id": "e1_no_se_contar",
        "category": "negative",
        "title": "🧮 No Sé Contar",
        "description": "Hasta que ganes una subasta, tus pujas deben aumentar de $50K en $50K.",
        "type": "no_se_contar",
    },
    {
        "id": "e1_a_deuda",
        "category": "negative",
        "title": "💸 A Deuda",
        "description": "Hasta que ganes una subasta, pagarás un 25% más por tus pujas.",
        "type": "a_deuda",
    },
    {
        "id": "e1_se_mira_no_se_toca",
        "category": "negative",
        "title": "👀 Se Mira Pero NO se Toca",
        "description": "En las primeras 2 subastas del próximo año no podrás apostar, pero verás qué Pokémon se subasta desde el comienzo.",
        "type": "se_mira_no_se_toca",
    },
]

EVENTS_YEAR_2 = [
    {
        "id": "e2_dna_splicers",
        "category": "positive",
        "title": "🧬 DNA Splicers",
        "description": "Encontraste un DNA Splicers. Puedes fusionar dos Pokémon durante la preparación de Showdown.",
        "type": "item_grant",
        "granted_item": DNA_SPLICERS_ITEM,
    },
    {
        "id": "e2_cambio_naturaleza",
        "category": "positive",
        "title": "🌿 Cambio de Naturaleza",
        "description": "Un cuidador experto puede cambiar la naturaleza de uno de tus Pokémon.",
        "type": "nature_change",
    },
    {
        "id": "e2_capsula_habilidad",
        "category": "positive",
        "title": "💊 Capsula Habilidad",
        "description": "Encontraste una Capsula Habilidad. Puedes usarla para cambiar la habilidad de uno de tus Pokémon.",
        "type": "item_grant",
        "granted_item": ABILITY_CAPSULE_ITEM,
    },
    {
        "id": "e2_mt_booster_pack",
        "category": "positive",
        "title": "MT BOOSTER PACK",
        "description": "Encontraste un MT BOOSTER PACK con 2 MTs aleatorias.",
        "type": "tm_booster_pack",
    },
    {
        "id": "e2_pokemon_ciego",
        "category": "negative",
        "title": "🙈 El Pokémon Ciego",
        "description": "En la primera ronda de la subasta del próximo año no podrás ver las pistas del Pokémon mientras se revelan.",
        "type": "pokemon_blind",
    },
    {
        "id": "e2_no_se_contar",
        "category": "negative",
        "title": "🧮 No Sé Contar",
        "description": "Hasta que ganes una subasta, tus pujas deben aumentar de $50K en $50K.",
        "type": "no_se_contar",
    },
    {
        "id": "e2_a_deuda",
        "category": "negative",
        "title": "💸 A Deuda",
        "description": "Hasta que ganes una subasta, pagarás un 25% más por tus pujas.",
        "type": "a_deuda",
    },
    {
        "id": "e2_se_mira_no_se_toca",
        "category": "negative",
        "title": "👀 Se Mira Pero NO se Toca",
        "description": "En las primeras 2 subastas del próximo año no podrás apostar, pero verás qué Pokémon se subasta desde el comienzo.",
        "type": "se_mira_no_se_toca",
    },
    {
        "id": "e2_trafico_pokemon",
        "category": "neutral",
        "title": "🕶️ Tráfico Pokémon",
        "description": "Un tipo sospechoso te ofrece dinero por uno de tus Pokémon. Perderás el Pokémon y ganarás entre $0K y $125K — cuanto más suba, más probable es que se detenga.",
        "type": "pokemon_traffic",
    },
    {
        "id": "e2_intercambio_prodigioso",
        "category": "neutral",
        "title": "🔄 Intercambio Prodigioso",
        "description": "Intercambia uno de tus Pokémon por otro al azar.",
        "type": "wonder_trade",
    },
    {
        "id": "e2_coinflip",
        "category": "neutral",
        "title": "🪙 Coinflip",
        "description": "Apuesta hasta $100K. Si ganas, duplicas la apuesta; si pierdes, pierdes lo apostado. También puedes rechazar la oferta.",
        "type": "coinflip",
    },
    {
        "id": "e2_maestro_disco",
        "category": "neutral",
        "title": "💿 Maestro Disco",
        "description": "Paga $100K para que durante todo el próximo año haya un 10% de probabilidad de conservar cada MT al usarla. También puedes rechazar la oferta.",
        "type": "master_disk",
    },
    {
        "id": "e2_gholdengo_usurero",
        "category": "neutral",
        "title": "🪙 Gholdengo el Usurero",
        "description": "Paga $1000K para robar un Pokémon aleatorio a cada uno de dos rivales que elijas.",
        "type": "gholdengo_usurer",
    },
    {
        "id": "e2_pokeradar",
        "category": "neutral",
        "title": "📡 Pokeradar Descompuesto",
        "description": "Elige dos tipos. Durante el próximo año solo podrás pujar por Pokémon de esos tipos y pagarás la mitad por ellos. El efecto termina al conseguir uno.",
        "type": "pokeradar",
    },
]

EVENTS_YEAR_3 = [
    {
        "id": "e3_dna_splicers",
        "category": "positive",
        "title": "🧬 DNA Splicers",
        "description": "Encontraste un DNA Splicers. Puedes fusionar dos Pokémon durante la preparación de Showdown.",
        "type": "item_grant",
        "granted_item": DNA_SPLICERS_ITEM,
    },
    {
        "id": "e3_cambio_naturaleza",
        "category": "positive",
        "title": "🌿 Cambio de Naturaleza",
        "description": "Un cuidador experto puede cambiar la naturaleza de uno de tus Pokémon.",
        "type": "nature_change",
    },
    {
        "id": "e3_no_se_contar",
        "category": "negative",
        "title": "🧮 No Sé Contar",
        "description": "Hasta que ganes una subasta, tus pujas deben aumentar de $50K en $50K.",
        "type": "no_se_contar",
    },
    {
        "id": "e3_a_deuda",
        "category": "negative",
        "title": "💸 A Deuda",
        "description": "Hasta que ganes una subasta, pagarás un 25% más por tus pujas.",
        "type": "a_deuda",
    },
    {
        "id": "e3_se_mira_no_se_toca",
        "category": "negative",
        "title": "👀 Se Mira Pero NO se Toca",
        "description": "En las primeras 2 subastas del próximo año no podrás apostar, pero verás qué Pokémon se subasta desde el comienzo.",
        "type": "se_mira_no_se_toca",
    },
    {
        "id": "e3_mt_booster_pack",
        "category": "positive",
        "title": "MT BOOSTER PACK",
        "description": "Encontraste un MT BOOSTER PACK con 2 MTs aleatorias.",
        "type": "tm_booster_pack",
    },
    {
        "id": "e3_cable_link",
        "category": "positive",
        "title": "🔗 Cable Link",
        "description": "Encontraste un Cable Link. Puedes usarlo para intercambiar un Pokémon en la fase de preparación.",
        "type": "item_grant",
        "granted_item": CABLE_LINK_ITEM,
    },
    {
        "id": "e3_objeto",
        "category": "positive",
        "title": "🎁 Hallazgo de Objeto",
        "description": "Encontraste un objeto competitivo tirado en la ruta.",
        "type": "item_grant",
    },
    {
        "id": "e3_capsula_habilidad",
        "category": "positive",
        "title": "💊 Capsula Habilidad",
        "description": "Encontraste una Capsula Habilidad. Puedes usarla para cambiar la habilidad de uno de tus Pokémon.",
        "type": "item_grant",
        "granted_item": ABILITY_CAPSULE_ITEM,
    },
    {
        "id": "e3_rebuscar_basura",
        "category": "positive",
        "title": "🗑️ Rebuscar la Basura",
        "description": "Rebuscas en la basura y consigues 3 tiradas en la ruleta (5% Leftovers, 95% Baya aleatoria).",
        "type": "trash_scavenge",
    },
    {
        "id": "e3_trafico_pokemon",
        "category": "neutral",
        "title": "🕶️ Tráfico Pokémon",
        "description": "Un tipo sospechoso te ofrece dinero por uno de tus Pokémon. Perderás el Pokémon y ganarás entre $0K y $125K — cuanto más suba, más probable es que se detenga.",
        "type": "pokemon_traffic",
    },
    {
        "id": "e3_intercambio_prodigioso",
        "category": "neutral",
        "title": "🔄 Intercambio Prodigioso",
        "description": "Intercambia uno de tus Pokémon por otro al azar.",
        "type": "wonder_trade",
    },
    {
        "id": "e3_coinflip",
        "category": "neutral",
        "title": "🪙 Coinflip",
        "description": "Apuesta hasta $100K. Si ganas, duplicas la apuesta; si pierdes, pierdes lo apostado. También puedes rechazar la oferta.",
        "type": "coinflip",
    },
    {
        "id": "e3_gholdengo_usurero",
        "category": "neutral",
        "title": "🪙 Gholdengo el Usurero",
        "description": "Paga $1000K para robar un Pokémon aleatorio a cada uno de dos rivales que elijas.",
        "type": "gholdengo_usurer",
    },
]


def get_event_pool_for_year(year: int, category: str) -> List[dict]:
    if year == 1:
        events = EVENTS_YEAR_1
    elif year == 2:
        events = EVENTS_YEAR_2
    else:
        events = EVENTS_YEAR_3
    return [event for event in events if event.get("category") == category]


def build_event_category_schedule(year: int, event_counts: dict) -> List[str]:
    """Construye el orden aleatorio de categorías respetando las cantidades configuradas."""
    schedule = []
    for category in ("positive", "neutral", "negative"):
        count = int(event_counts.get(category, 0))
        if count and not get_event_pool_for_year(year, category):
            raise ValueError(f"No hay eventos de categoría '{category}' para el año {year}.")
        schedule.extend([category] * count)
    random.shuffle(schedule)
    return schedule


def _hydrate_event(raw_event: dict) -> dict:
    event = raw_event.copy()
    if event.get("type") == "pokemon_traffic":
        event["traffic_amount"] = _generate_traffic_amount()
    elif event.get("type") == "trash_scavenge":
        spins = 3
        granted = []
        for _ in range(spins):
            if random.random() < 0.05:
                granted.append("Leftovers")
            else:
                granted.append(random.choice(BERRIES_POOL))
        event["granted_items"] = granted
        event["reward_is_random"] = True
        event["roulette_pool"] = ["Leftovers"] + BERRIES_POOL
    elif event.get("type") == "tm_booster_pack":
        event["granted_items"] = random.sample(list(TM_MOVES), min(TM_BOOSTER_PACK_SIZE, len(TM_MOVES)))
        event["reward_is_random"] = True
    elif event.get("type") in ("item_grant", "mixed_grant") and not event.get("granted_item"):
        event["granted_item"] = random.choice(ITEMS_POOL)
        event["reward_is_random"] = True
    return event


def get_random_event_for_year(
    year: int,
    turn: int = 1,
    category: str = "positive",
    excluded_event_types: Optional[List[str]] = None,
) -> dict:
    """Devuelve un evento aleatorio de la categoría indicada para el año actual."""
    if year == 1:
        pool = EVENTS_YEAR_1
    elif year == 2:
        pool = EVENTS_YEAR_2
    else:
        pool = EVENTS_YEAR_3

    excluded_types = set(excluded_event_types or [])
    category_pool = [
        candidate
        for candidate in pool
        if candidate.get("category") == category
        and candidate.get("type") not in excluded_types
    ]
    if not category_pool:
        raise ValueError(f"No hay eventos de categoría '{category}' disponibles para el año {year}.")

    return _hydrate_event(random.choice(category_pool))


def get_event_choices_for_year(
    year: int,
    turn: int = 1,
    category: str = "positive",
    excluded_event_types: Optional[List[str]] = None,
    order_exclusive_event: Optional[dict] = None,
    count: int = 3,
) -> List[dict]:
    """Genera hasta 3 opciones distintas de eventos de la categoría dada (V2.0).

    Si se provee `order_exclusive_event` (el evento exclusivo de la Orden del jugador
    que aún no ha sido elegido), se garantiza como una de las 3 opciones.
    """
    if year == 1:
        pool = EVENTS_YEAR_1
    elif year == 2:
        pool = EVENTS_YEAR_2
    else:
        pool = EVENTS_YEAR_3

    excluded_types = set(excluded_event_types or [])
    category_pool = [
        candidate
        for candidate in pool
        if candidate.get("category") == category
        and candidate.get("type") not in excluded_types
    ]
    if not category_pool and not order_exclusive_event:
        raise ValueError(f"No hay eventos de categoría '{category}' disponibles para el año {year}.")

    choices: List[dict] = []
    generic_needed = count
    if order_exclusive_event:
        choices.append(_hydrate_event(order_exclusive_event))
        generic_needed = max(0, count - 1)

    if category_pool and generic_needed > 0:
        sample_size = min(generic_needed, len(category_pool))
        sampled = random.sample(category_pool, sample_size)
        for ev in sampled:
            choices.append(_hydrate_event(ev))

    return choices


def _generate_traffic_amount() -> int:
    """Genera un monto entre 0 y 125,000 con probabilidad creciente de parada."""
    amount = 0
    step = 5000
    max_amount = 125000
    while amount < max_amount:
        # A medida que el monto sube, más probable que se detenga
        stop_chance = (amount + step) / (max_amount + step)
        if random.random() < stop_chance:
            return amount
        amount += step
    return max_amount


def normalize_item_counts(items) -> dict:
    """Normaliza el inventario a un diccionario item -> cantidad."""
    if items is None:
        return {}
    if isinstance(items, dict):
        return {str(k): int(v) for k, v in items.items() if int(v) > 0}
    if isinstance(items, list):
        counts = {}
        for item in items:
            if item:
                counts[str(item)] = counts.get(str(item), 0) + 1
        return counts
    return {}


def _format_money_k(amount: int) -> str:
    value = amount / 1000
    formatted = f"{value:.3f}".rstrip("0").rstrip(".")
    return f"${formatted}K"


def apply_event_to_player(player_state: dict, event: dict) -> dict:
    """Aplica los efectos de un evento al estado del jugador y retorna un resumen del impacto."""
    event_type = event.get("type")
    msg_parts = [event["description"]]

    if "amount" in event:
        player_state["money"] += event["amount"]
        msg_parts.append(
            f"+{_format_money_k(event['amount'])} agregados a tus fondos "
            f"(Saldo: {_format_money_k(player_state['money'])})."
        )

    if event.get("granted_item"):
        item = event["granted_item"]
        items = normalize_item_counts(player_state.setdefault("items", {}))
        items[item] = items.get(item, 0) + 1
        player_state["items"] = items
        msg_parts.append(f"Objeto obtenido: {item}.")

    if event.get("granted_items"):
        items = normalize_item_counts(player_state.setdefault("items", {}))
        for item in event["granted_items"]:
            items[item] = items.get(item, 0) + 1
        player_state["items"] = items
        msg_parts.append(f"Objetos obtenidos: {', '.join(event['granted_items'])}.")

    if event.get("granted_pokemon"):
        poke_name = event["granted_pokemon"]
        from backend.modes.subasta_pokemon import poke_api
        new_poke = poke_api.fetch_pokemon_data(poke_name, level_cap=20)
        player_state.setdefault("pokemon", []).append(new_poke)
        msg_parts.append(f"Pokémon obtenido: {new_poke.get('name', poke_name)}.")

    return {
        "event_id": event["id"],
        "title": event["title"],
        "summary": " ".join(msg_parts),
        "player_money": player_state["money"],
        "pokemon_count": len(player_state.get("pokemon", []))
    }
