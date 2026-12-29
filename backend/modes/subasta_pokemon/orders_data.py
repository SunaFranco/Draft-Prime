"""
backend/modes/subasta_pokemon/orders_data.py

Catálogo central del Sistema de Órdenes, Misiones Secretas y Eventos Exclusivos (V2.0).
Incluye las 7 Órdenes basadas en los Pecados Capitales, sus Mascotas (recompensa inmediata),
sus Legendarios (recompensa Año 3 Lv. 100), pasivas de campaña y farmeo, 21 misiones
y 21 eventos exclusivos de orden.
"""

import copy
import random
from typing import Dict, List, Any, Optional

MASTER_BALL_ITEM = "Master Ball"

ALL_18_POKEMON_TYPES = {
    "normal", "fire", "water", "grass", "electric", "ice",
    "fighting", "poison", "ground", "flying", "psychic", "bug",
    "rock", "ghost", "dragon", "steel", "dark", "fairy",
}

PEREZA_TOTAL_BONUS_BY_YEAR = {
    1: 40000,
    2: 80000,
    3: 120000,
}

PEREZA_REST_REWARD_PER_POKE = 15000
PEREZA_REST_MAX_POKES = 8
PEREZA_SKIP_EVENT_REWARD = 25000

AVARICIA_BASE_INTEREST_RATE = 0.10
AVARICIA_GOLD_RUSH_INTEREST_RATE = 0.20

ENVIA_RIVAL_SHOP_DISCOUNT = 0.20
LUJURIA_SPLICER_DISCOUNT = 0.50
GULA_ROULETTE_DISCOUNT = 0.15
GULA_FREE_SPIN_CHANCE = 0.20
GULA_DOUBLE_LOOT_CHANCE = 0.30
GULA_REROLLS_PER_YEAR = 2

IRA_OFFENSIVE_ITEMS = ["Choice Band", "Life Orb", "Choice Specs"]


ORDERS_CATALOG: Dict[str, Dict[str, Any]] = {
    "soberbia": {
        "key": "soberbia",
        "name": "Orden del Orgullo",
        "sin": "Soberbia",
        "icon": "👑",
        "color": "#10b981",
        "mascot": "Serperior",
        "mascot_slug": "serperior",
        "legendary": "Rayquaza",
        "legendary_slug": "rayquaza",
        "requires_marked_rival": False,
        "passive_title": "La Visión del Rey",
        "passive_description": (
            "Ves la segunda pista elemental de inmediato al empezar la subasta (ambos tipos) "
            "y conoces todos los Pokémon ganados por rivales aunque paguen para ocultarlos."
        ),
        "farming_passive_title": "Afinidad Majestuosa",
        "farming_passive_description": (
            "En la zona del Templo, todos tus Pokémon asignados reciben +1 de afinidad de tipo garantizada."
        ),
        "missions": [
            {
                "id": "soberbia_ojo_clinico",
                "name": "Ojo Clínico",
                "description": "Ganar al menos 2 Pokémon en subasta antes de que se revele su identidad (puja menor al reveal price).",
                "target": 2,
                "metric": "unrevealed_auction_wins",
            },
            {
                "id": "soberbia_superioridad",
                "name": "Superioridad Absoluta",
                "description": "Tener la Caja de Pokémon con el mayor BST total de toda la sala al iniciar el Año 2 o el Año 3.",
                "target": 1,
                "metric": "highest_bst_year3",
            },
            {
                "id": "soberbia_lote_oro",
                "name": "El Lote de Oro",
                "description": "Ganar el Pokémon más caro y disputado de una fase/año de subasta (puja más alta del año).",
                "target": 1,
                "metric": "most_expensive_lot_won",
            },
        ],
    },
    "avaricia": {
        "key": "avaricia",
        "name": "Orden de la Codicia",
        "sin": "Avaricia",
        "icon": "💰",
        "color": "#f59e0b",
        "mascot": "Gholdengo",
        "mascot_slug": "gholdengo",
        "legendary": "Ting-Lu",
        "legendary_slug": "ting-lu",
        "requires_marked_rival": False,
        "passive_title": "El Ojo del Banquero",
        "passive_description": (
            "Ganas 10% de interés sobre tu dinero sobrante al cambiar de Año y puedes ver el saldo "
            "exacto de dinero de todos los rivales en todo momento."
        ),
        "farming_passive_title": "Golpe en el Casino",
        "farming_passive_description": (
            "Obtienes +25% de dinero extra en cualquier premio ganado en la zona del Casino."
        ),
        "missions": [
            {
                "id": "avaricia_derrochador",
                "name": "Derrochador",
                "description": "Gastar un acumulado de al menos $350K en compras de la Tienda durante la campaña.",
                "target": 350000,
                "metric": "shop_spent_total",
            },
            {
                "id": "avaricia_ahorrador",
                "name": "Ahorrador",
                "description": "Llegar a un nuevo Año manteniendo al menos el 50% del dinero con el que empezaste el Año anterior.",
                "target": 1,
                "metric": "saved_half_year_money",
            },
            {
                "id": "avaricia_broker",
                "name": "Broker",
                "description": "Generar un acumulado de al menos $150K sumando ganancias de Eventos de Turno y Fase de Farmeo.",
                "target": 150000,
                "metric": "events_and_farm_earned",
            },
        ],
    },
    "envidia": {
        "key": "envidia",
        "name": "Orden del Despecho",
        "sin": "Envidia",
        "icon": "🎭",
        "color": "#a855f7",
        "mascot": "Mimikyu",
        "mascot_slug": "mimikyu-disguised",
        "legendary": "Chi-Yu",
        "legendary_slug": "chi-yu",
        "requires_marked_rival": True,
        "passive_title": "La Sombra del Rival",
        "passive_description": (
            "Eliges un Rival Marcado para toda la partida: puedes ver su mochila en todo momento "
            "y los objetos que él posea tienen un 20% de descuento para ti en la Tienda."
        ),
        "farming_passive_title": "Espionaje de Recursos",
        "farming_passive_description": (
            "Si farmeas en la misma zona que tu Rival Marcado, tus Pokémon ganan +15% de probabilidad de éxito."
        ),
        "missions": [
            {
                "id": "envidia_hurto_maestro",
                "name": "Hurto Maestro",
                "description": "Robar o copiar con éxito dinero u objetos a rivales al menos 1 vez (vía eventos o interacciones).",
                "target": 1,
                "metric": "successful_steals",
            },
            {
                "id": "envidia_espejo_tipos",
                "name": "El Espejo de Tipos",
                "description": "Tener en tu Caja al menos 2 Pokémon que compartan ambos tipos exactos con Pokémon de tu Rival Marcado.",
                "target": 2,
                "metric": "exact_dual_type_mirrors",
            },
            {
                "id": "envidia_ladron_cuotas",
                "name": "El Ladrón de Cuotas",
                "description": "Terminar una fase de subasta ganando al menos 3 Pokémon por encima de la cuota estándar por jugador.",
                "target": 1,
                "metric": "quota_overachieve_3",
            },
        ],
    },
    "ira": {
        "key": "ira",
        "name": "Orden de la Furia",
        "sin": "Ira",
        "icon": "💥",
        "color": "#ef4444",
        "mascot": "Annihilape",
        "mascot_slug": "annihilape",
        "legendary": "Heatran",
        "legendary_slug": "heatran",
        "requires_marked_rival": False,
        "passive_title": "Furia de Competidor",
        "passive_description": (
            "El precio de Compra Directa (Buyout) escala según tu puesto en la tabla: "
            "30% más barato si vas último, 15% más barato en media tabla y +15% más caro si vas primero."
        ),
        "farming_passive_title": "Espíritu de Revancha",
        "farming_passive_description": (
            "Los Pokémon que hayan participado en tu último combate perdido obtienen +25% de probabilidad de éxito en farmeo, "
            "y los de tu último combate ganado obtienen +10%."
        ),
        "missions": [
            {
                "id": "ira_furia_compulsiva",
                "name": "Furia Compulsiva",
                "description": "Comprar al menos 2 Pokémon usando Compra Directa (Buyout) durante la campaña.",
                "target": 2,
                "metric": "buyout_purchases",
            },
            {
                "id": "ira_remontada",
                "name": "Remontada Furiosa",
                "description": "Cerrar el Año 2 habiendo escalado al menos 1 puesto respecto al Año 1 (o manteniendo el 1° lugar).",
                "target": 1,
                "metric": "rank_climbed_year2",
            },
            {
                "id": "ira_dominio_marcial",
                "name": "Dominio Marcial",
                "description": "Ganar al menos 3 combates PvP registrados durante la campaña.",
                "target": 3,
                "metric": "combats_won",
            },
        ],
    },
    "lujuria": {
        "key": "lujuria",
        "name": "Orden de la Pasión",
        "sin": "Lujuria",
        "icon": "💋",
        "color": "#ec4899",
        "mascot": "Milotic",
        "mascot_slug": "milotic",
        "legendary": "Enamorus",
        "legendary_slug": "enamorus-incarnate",
        "requires_marked_rival": False,
        "passive_title": "Alquimia Genética",
        "passive_description": (
            "Los DNA Splicers cuestan un 50% menos en la Tienda y al fusionar se sortean "
            "2 resultados posibles para que elijas cuál conservar."
        ),
        "farming_passive_title": "Afinidad Seductora",
        "farming_passive_description": (
            "Si envías 2 o más Pokémon a una misma zona de farmeo, reciben +15% de probabilidad de éxito mutuo."
        ),
        "missions": [
            {
                "id": "lujuria_quimera",
                "name": "Quimera Viviente",
                "description": "Crear una fusión con DNA Splicers y alinear a esa misma fusión en todos los combates PvP de un año completo (Año 1 o Año 2).",
                "target": 1,
                "metric": "chimera_all_pvp_y1_y2",
            },
            {
                "id": "lujuria_variedad",
                "name": "Variedad Seductora",
                "description": "Llegar a tener al menos 14 tipos elementales distintos representados en tu Caja de Pokémon.",
                "target": 14,
                "metric": "unique_types_in_box",
            },
            {
                "id": "lujuria_trio",
                "name": "Trío Apasionado",
                "description": "Enviar 3 Pokémon a la misma zona de farmeo y lograr que los 3 tengan éxito simultáneamente al menos 2 veces.",
                "target": 2,
                "metric": "farming_trio_sweeps",
            },
        ],
    },
    "gula": {
        "key": "gula",
        "name": "Orden del Apetito",
        "sin": "Gula",
        "icon": "🍔",
        "color": "#f97316",
        "mascot": "Snorlax",
        "mascot_slug": "snorlax",
        "legendary": "Yveltal",
        "legendary_slug": "yveltal",
        "requires_marked_rival": False,
        "passive_title": "Apetito Voraz",
        "passive_description": (
            "15% de descuento en Ruletas, 20% de probabilidad de tirada gratis y Re-roll Glotón: "
            "puedes devorar un premio de ruleta que no te guste y volver a girar gratis (máx. 2 veces por Año)."
        ),
        "farming_passive_title": "Doble Ración",
        "farming_passive_description": (
            "Cada éxito en zonas de recolección tiene un 30% de probabilidad de duplicar el objeto obtenido."
        ),
        "missions": [
            {
                "id": "gula_ludopatia",
                "name": "Ludopatía",
                "description": "Girar un acumulado de al menos 6 ruletas en la Tienda durante la campaña.",
                "target": 6,
                "metric": "roulettes_spun",
            },
            {
                "id": "gula_acaparador",
                "name": "Gran Acaparador",
                "description": "Comprar un acumulado de al menos 6 artículos en la Tienda durante la campaña.",
                "target": 6,
                "metric": "shop_items_bought",
            },
            {
                "id": "gula_cosecha",
                "name": "Cosecha Voraz",
                "description": "Conseguir con éxito al menos 5 objetos en la Fase de Farmeo.",
                "target": 5,
                "metric": "farming_items_found",
            },
        ],
    },
    "pereza": {
        "key": "pereza",
        "name": "Orden de la Apatía",
        "sin": "Pereza",
        "icon": "💤",
        "color": "#6366f1",
        "mascot": "Slaking",
        "mascot_slug": "slaking",
        "legendary": "Darkrai",
        "legendary_slug": "darkrai",
        "requires_marked_rival": False,
        "passive_title": "Beneficio de la Inacción",
        "passive_description": (
            "En la fase de eventos puedes elegir 'Saltar Evento': si es positivo o neutral cobras +$25K; "
            "si es negativo evitas el castigo sin cobrar bono."
        ),
        "farming_passive_title": "Siesta Remunerada",
        "farming_passive_description": (
            "Recibes $15K por cada Pokémon que no envíes a farmear (máx. 8 Pokémon). Si descansa todo tu equipo (Pereza Total), "
            "ganas un bono escalable (+$40K A1, +$80K A2, +$120K A3)."
        ),
        "missions": [
            {
                "id": "pereza_inercia",
                "name": "Inercia en la Subasta",
                "description": "Terminar una fase de subasta ganando la mitad o menos de la cuota estándar de Pokémon (excluyendo megas/legendarios).",
                "target": 1,
                "metric": "auction_half_or_less_quota",
            },
            {
                "id": "pereza_total",
                "name": "Pereza Total",
                "description": "Activar el bono de Pereza Total (no mandar a ningún Pokémon a farmear) en al menos 1 Año.",
                "target": 1,
                "metric": "total_laziness_triggered",
            },
            {
                "id": "pereza_apatia",
                "name": "Apatía ante la Fortuna",
                "description": "Utilizar la opción 'Saltar Evento' en al menos 2 eventos POSITIVOS durante la partida.",
                "target": 2,
                "metric": "positive_events_skipped",
            },
        ],
    },
}


ORDER_EXCLUSIVE_EVENTS: Dict[str, Dict[str, Dict[str, Any]]] = {
    "soberbia": {
        "positive": {
            "id": "ev_soberbia_pos",
            "order_key": "soberbia",
            "is_order_exclusive": True,
            "requires_next_year": True,
            "category": "positive",
            "title": "👑 Visión del Monarca",
            "description": "Te revela con antelación el primer Pokémon de la subasta del próximo año (stats, habilidad y naturaleza) y recibes +$75K.",
            "type": "order_vision_monarca",
        },
        "neutral": {
            "id": "ev_soberbia_neu",
            "order_key": "soberbia",
            "is_order_exclusive": True,
            "requires_next_year": True,
            "category": "neutral",
            "title": "👑 Desafío de Sangre Azul",
            "description": "Elige un rival: si al inicio del próximo año tienes más dinero que él, ganas +$75K; si él tiene más que tú, le pagas $40K.",
            "type": "order_desafio_sangre_azul",
        },
        "negative": {
            "id": "ev_soberbia_neg",
            "order_key": "soberbia",
            "is_order_exclusive": True,
            "requires_next_year": True,
            "category": "negative",
            "title": "👑 Orgullo Cegador",
            "description": "En las primeras 3 rondas de subasta del próximo año no podrás ver quiénes pujan ni el historial (solo la puja actual y si vas ganando).",
            "type": "order_orgullo_cegador",
        },
    },
    "avaricia": {
        "positive": {
            "id": "ev_avaricia_pos",
            "order_key": "avaricia",
            "is_order_exclusive": True,
            "category": "positive",
            "title": "💰 Fiebre del Oro",
            "description": "Encuentras un lingote dorado: recibes +$80K al instante y tu interés bancario al cambiar de año sube del 10% al 20%.",
            "type": "order_fiebre_oro",
        },
        "neutral": {
            "id": "ev_avaricia_neu",
            "order_key": "avaricia",
            "is_order_exclusive": True,
            "requires_next_year": True,
            "category": "neutral",
            "title": "💰 Préstamo Usurero",
            "description": "Recibes +$200K inmediatos. Al inicio del próximo año deberás devolver $250K (si no te alcanza, te embargan ítems al azar tasados al 50% de su valor).",
            "type": "order_prestamo_usurero",
        },
        "negative": {
            "id": "ev_avaricia_neg",
            "order_key": "avaricia",
            "is_order_exclusive": True,
            "category": "negative",
            "title": "💰 Auditoría Fiscal",
            "description": "Hacienda revisa tus cuentas: pierdes el 15% de tu saldo actual (mínimo $30K) y la tienda te aplica un recargo del 10% el próximo año (o este año en Año 3).",
            "type": "order_auditoria_fiscal",
        },
    },
    "envidia": {
        "positive": {
            "id": "ev_envidia_pos",
            "order_key": "envidia",
            "is_order_exclusive": True,
            "category": "positive",
            "title": "🎭 Disfraz Imitador",
            "description": "Elige un objeto competitivo o baya que posea cualquier rival y recibe una copia idéntica gratis en tu inventario.",
            "type": "order_disfraz_imitador",
        },
        "neutral": {
            "id": "ev_envidia_neu",
            "order_key": "envidia",
            "is_order_exclusive": True,
            "category": "neutral",
            "title": "🎭 Hurto Envidioso",
            "description": "Intentas robar $50K a un rival. Si tiene más dinero que tú, el robo es un éxito; si tiene igual o menos, te descubren y le pagas $35K.",
            "type": "order_hurto_envidioso",
        },
        "negative": {
            "id": "ev_envidia_neg",
            "order_key": "envidia",
            "is_order_exclusive": True,
            "requires_next_year": True,
            "category": "negative",
            "title": "🎭 Complejo de Inferioridad",
            "description": "Durante las primeras 4 rondas de subasta del próximo año tienes estrictamente prohibido contrapujar a tu Rival Marcado si él lidera un lote.",
            "type": "order_complejo_inferioridad",
        },
    },
    "ira": {
        "positive": {
            "id": "ev_ira_pos",
            "order_key": "ira",
            "is_order_exclusive": True,
            "requires_next_year": True,
            "category": "positive",
            "title": "💥 Puño Furia",
            "description": "Tu próximo Pokémon ganado en subasta recibe automáticamente un objeto ofensivo de combate Tier S (Choice Band, Life Orb o Choice Specs).",
            "type": "order_puno_furia",
        },
        "neutral": {
            "id": "ev_ira_neu",
            "order_key": "ira",
            "is_order_exclusive": True,
            "requires_next_year": True,
            "category": "neutral",
            "title": "💥 Duelo a Muerte",
            "description": "En la próxima subasta donde compitas contra otro jugador, el perdedor del lote (quien pujó justo antes del ganador) pagará $50K al vencedor.",
            "type": "order_duelo_muerte",
        },
        "negative": {
            "id": "ev_ira_neg",
            "order_key": "ira",
            "is_order_exclusive": True,
            "requires_next_year": True,
            "category": "negative",
            "title": "💥 Furia Descontrolada",
            "description": "En la primera subasta donde pujes el próximo año, tu incremento mínimo pasa a $20K y no puedes retirarte hasta alcanzar el reveal price o ganar.",
            "type": "order_furia_descontrolada",
        },
    },
    "lujuria": {
        "positive": {
            "id": "ev_lujuria_pos",
            "order_key": "lujuria",
            "is_order_exclusive": True,
            "category": "positive",
            "title": "💋 Feromonas Irresistibles",
            "description": "Recibes gratis 1 DNA Splicers, 1 Cápsula Habilidad y 1 Cambio de Naturaleza (Menta) para perfeccionar tu colección.",
            "type": "order_feromonas_irresistibles",
        },
        "neutral": {
            "id": "ev_lujuria_neu",
            "order_key": "lujuria",
            "is_order_exclusive": True,
            "category": "neutral",
            "title": "💋 Pacto de Alquimia Prohibida",
            "description": "Fusiona 2 de tus Pokémon sin gastar DNA Splicers; se sortean 2 resultados posibles para que elijas cuál conservar. También puedes rechazarlo.",
            "type": "order_alquimia_prohibida",
        },
        "negative": {
            "id": "ev_lujuria_neg",
            "order_key": "lujuria",
            "is_order_exclusive": True,
            "requires_next_year": True,
            "category": "negative",
            "title": "💋 Fascinación Tóxica",
            "description": "En la próxima subasta, si ganas un Pokémon que no comparta tipo elemental con ninguno de tu caja, pagas una multa de $35K.",
            "type": "order_fascinacion_toxica",
        },
    },
    "gula": {
        "positive": {
            "id": "ev_gula_pos",
            "order_key": "gula",
            "is_order_exclusive": True,
            "category": "positive",
            "title": "🍔 Banquete Pantagruélico",
            "description": "Recibes 2 bayas competitivas aleatorias y 1 cupón de tirada de ruleta gratis en la tienda.",
            "type": "order_banquete_pantagruelico",
        },
        "neutral": {
            "id": "ev_gula_neu",
            "order_key": "gula",
            "is_order_exclusive": True,
            "category": "neutral",
            "title": "🍔 Todo o Nada en el Bufé",
            "description": "Giras una ruleta de alto riesgo: 20% +$150K, 17.5% Master Ball (Buyout gratis) o 17.5% Leftovers, pero hay 45% de Empacho (-$50K).",
            "type": "order_bufe_gambling",
        },
        "negative": {
            "id": "ev_gula_neg",
            "order_key": "gula",
            "is_order_exclusive": True,
            "category": "negative",
            "title": "🍔 Indigestión Glotona",
            "description": "En tu próxima fase de compras, todos los objetos de la tienda te costarán un 25% más caros debido a tu empacho.",
            "type": "order_indigestion_glotona",
        },
    },
    "pereza": {
        "positive": {
            "id": "ev_pereza_pos",
            "order_key": "pereza",
            "is_order_exclusive": True,
            "category": "positive",
            "title": "💤 Golpe de Suerte del Flojo",
            "description": "Sin mover un dedo encuentras +$75K en el sofá y un cupón para 1 objeto gratis en tu próxima compra de la tienda.",
            "type": "order_golpe_suerte_flojo",
        },
        "neutral": {
            "id": "ev_pereza_neu",
            "order_key": "pereza",
            "is_order_exclusive": True,
            "requires_next_year": True,
            "category": "neutral",
            "title": "💤 Huelga de Brazos Caídos",
            "description": "Puedes elegir quedarte dormido y no participar en la primera mitad de la subasta del próximo año a cambio de +$100K limpios al instante.",
            "type": "order_huelga_brazos",
        },
        "negative": {
            "id": "ev_pereza_neg",
            "order_key": "pereza",
            "is_order_exclusive": True,
            "requires_next_year": True,
            "category": "negative",
            "title": "💤 Apatía Extrema",
            "description": "En la subasta del próximo año, tras pujar no puedes volver a pujar hasta que todos los demás jugadores activos hayan pujado al menos una vez.",
            "type": "order_apatia_extrema",
        },
    },
}


def get_order_info(order_key: Optional[str]) -> Optional[Dict[str, Any]]:
    if not order_key:
        return None
    data = ORDERS_CATALOG.get(str(order_key).strip().lower())
    return copy.deepcopy(data) if data else None


def get_order_mission(order_key: Optional[str], mission_id: Optional[str]) -> Optional[Dict[str, Any]]:
    order = ORDERS_CATALOG.get(str(order_key or "").strip().lower())
    if not order or not mission_id:
        return None
    for m in order.get("missions", []):
        if m["id"] == mission_id:
            return copy.deepcopy(m)
    return None


def get_order_exclusive_event(
    order_key: Optional[str],
    category: str,
    year: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    order_events = ORDER_EXCLUSIVE_EVENTS.get(str(order_key or "").strip().lower())
    if not order_events:
        return None
    ev = order_events.get(category)
    if not ev:
        return None
    if year is not None and int(year) >= 3 and ev.get("requires_next_year"):
        return None
    return copy.deepcopy(ev)


def generate_order_draft_offers(player_usernames: List[str], offers_per_player: int = 3) -> Dict[str, List[str]]:
    """Genera 3 órdenes aleatorias distintas para cada jugador al inicio del Año 1."""
    all_keys = list(ORDERS_CATALOG.keys())
    count = min(offers_per_player, len(all_keys))
    offers: Dict[str, List[str]] = {}
    for username in player_usernames:
        offers[username] = random.sample(all_keys, count)
    return offers


def create_empty_player_order_state(draft_offers: List[str]) -> Dict[str, Any]:
    """Estructura por defecto del estado de Orden y Misión de un jugador."""
    return {
        "draft_offers": list(draft_offers),
        "order_key": None,
        "mission_id": None,
        "marked_rival": None,
        "confirmed": False,
        "mission_progress": 0,
        "mission_target": 1,
        "mission_completed": False,
        "mascot_claimed": False,
        "legendary_claimed": False,
        "exclusive_events_used": {
            "positive": False,
            "neutral": False,
            "negative": False,
        },
        "metrics": {
            "unrevealed_auction_wins": 0,
            "highest_bst_year3": 0,
            "most_expensive_lot_won": 0,
            "shop_spent_total": 0,
            "saved_half_year_money": 0,
            "events_and_farm_earned": 0,
            "successful_steals": 0,
            "exact_dual_type_mirrors": 0,
            "quota_overachieve_3": 0,
            "buyout_purchases": 0,
            "rank_climbed_year2": 0,
            "combats_won": 0,
            "chimera_all_pvp_y1_y2": 0,
            "unique_types_in_box": 0,
            "farming_trio_sweeps": 0,
            "roulettes_spun": 0,
            "shop_items_bought": 0,
            "farming_items_found": 0,
            "auction_half_or_less_quota": 0,
            "total_laziness_triggered": 0,
            "positive_events_skipped": 0,
        },
        # Campos auxiliares para pasivas / eventos de orden
        "interest_rate_override": None,
        "pending_usury_debt": 0,
        "usury_debt_year": None,
        "shop_tax_multiplier_year": None,
        "shop_tax_multiplier": 1.0,
        "blind_bidders_rounds_left": 0,
        "blood_challenge_rival": None,
        "blood_challenge_year": None,
        "no_counterbid_rival_year": None,
        "no_counterbid_rival_rounds_left": 0,
        "puno_furia_pending": False,
        "duelo_muerte_active": False,
        "furia_descontrolada_year": None,
        "furia_descontrolada_lot_active": False,
        "fascinacion_toxica_year": None,
        "free_roulette_tickets": 0,
        "free_shop_item_tickets": 0,
        "huelga_skip_lots_remaining": 0,
        "apatia_extrema_year": None,
        "last_combat_lost_pokemon_names": [],
        "last_combat_won_pokemon_names": [],
        "chimera_fusion_name": None,
        "chimera_pvp_failed": False,
        "chimera_pvp_failed_years": [],
        "chimera_pvp_played_years": [],
        "year1_rank": None,
        "pending_roulette_reroll": None,
        "gula_rerolls_used_by_year": {},
    }


def calculate_pokemon_bst(pokemon: Dict[str, Any]) -> int:
    stats = pokemon.get("stats") or {}
    if isinstance(stats, dict):
        return sum(int(v) for v in stats.values() if isinstance(v, (int, float)))
    return 0


def calculate_box_bst(pokemon_list: List[Dict[str, Any]]) -> int:
    return sum(calculate_pokemon_bst(p) for p in (pokemon_list or []))


def count_unique_types_in_box(pokemon_list: List[Dict[str, Any]]) -> int:
    found = set()
    for p in pokemon_list or []:
        for t in p.get("types") or []:
            norm = str(t).strip().lower()
            if norm in ALL_18_POKEMON_TYPES:
                found.add(norm)
    return len(found)


def count_exact_dual_type_mirrors(
    player_pokemon: List[Dict[str, Any]],
    rival_pokemon: List[Dict[str, Any]],
) -> int:
    """Cuenta cuántos Pokémon del jugador comparten exactamente la combinación de tipos
    (ambos tipos elementales) con al menos un Pokémon del Rival Marcado.
    """
    rival_type_sets = set()
    for rp in rival_pokemon or []:
        types = tuple(sorted({str(t).strip().lower() for t in (rp.get("types") or []) if t}))
        if types:
            rival_type_sets.add(types)

    matches = 0
    for pp in player_pokemon or []:
        types = tuple(sorted({str(t).strip().lower() for t in (pp.get("types") or []) if t}))
        if types and types in rival_type_sets:
            matches += 1
    return matches


def serialize_order_public_catalog() -> Dict[str, Any]:
    """Devuelve el catálogo completo listo para serializar al frontend en el draft de Órdenes."""
    result = {}
    for key, order in ORDERS_CATALOG.items():
        entry = copy.deepcopy(order)
        entry["exclusive_events"] = copy.deepcopy(ORDER_EXCLUSIVE_EVENTS.get(key, {}))
        result[key] = entry
    return result
