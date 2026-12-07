"""
backend/modes/subasta_pokemon/events_data.py - Eventos aleatorios por turno para los Años 1, 2 y 3 (V2.0)
"""

import random
from typing import Dict, List, Any, Optional
from backend.modes.subasta_pokemon.poke_api import TM_MOVES

ITEMS_POOL_YEAR_1 = [
    "Eviolite", "Rocky Helmet", "Heavy-Duty Boots", "Silk Scarf",
    "Sitrus Berry", "Flame Orb",
]

ITEMS_POOL_YEAR_2 = [
    "Assault Vest", "Focus Sash", "Rocky Helmet", "Heavy-Duty Boots",
    "Flame Orb", "Leftovers",
]

ITEMS_POOL_YEAR_3 = [
    "Leftovers", "Life Orb", "Choice Band", "Choice Specs", "Choice Scarf",
    "Assault Vest", "Focus Sash",
]

ITEMS_POOL = [
    "Leftovers", "Life Orb", "Choice Band", "Choice Specs", "Choice Scarf",
    "Focus Sash", "Assault Vest", "Heavy-Duty Boots", "Eviolite", "Rocky Helmet",
    "Silk Scarf", "Sitrus Berry", "Flame Orb",
]

COMPETITIVE_BERRIES_POOL = [
    "Sitrus Berry", "Lum Berry", "Chesto Berry", "Leppa Berry",
    "Figy Berry", "Wiki Berry", "Mago Berry", "Aguav Berry", "Iapapa Berry",
    "Liechi Berry", "Ganlon Berry", "Salac Berry", "Petaya Berry", "Apicot Berry",
    "Custap Berry", "Occa Berry", "Passho Berry", "Wacan Berry", "Rindo Berry",
    "Yache Berry", "Chople Berry", "Shuca Berry", "Coba Berry", "Haban Berry",
    "Colbur Berry", "Babiri Berry", "Roseli Berry",
]

# Alias de compatibilidad
BERRIES_POOL = list(COMPETITIVE_BERRIES_POOL)

TRASH_USEFUL_ITEMS_POOL = [
    "Sitrus Berry", "Lum Berry", "Focus Sash", "Eviolite",
]

EVOLUTION_STONES_POOL = [
    "Fire Stone", "Water Stone", "Thunder Stone", "Leaf Stone", "Moon Stone",
    "Sun Stone", "Shiny Stone", "Dusk Stone", "Dawn Stone", "Ice Stone",
]

PLATES_POOL = [
    "Fist Plate", "Sky Plate", "Flame Plate", "Splash Plate", "Zap Plate",
    "Meadow Plate", "Icicle Plate", "Toxic Plate", "Earth Plate", "Mind Plate",
    "Insect Plate", "Stone Plate", "Spooky Plate", "Draco Plate", "Dread Plate",
    "Iron Plate", "Pixie Plate",
]

OP_TMS_POOL = [
    "MT Earthquake", "MT Ice Beam", "MT Flamethrower", "MT Thunderbolt",
    "MT Shadow Ball", "MT Stone Edge", "MT U-turn", "MT Close Combat",
    "MT Energy Ball", "MT Dark Pulse", "MT Sludge Bomb", "MT Knock Off",
]

BLACK_MARKET_TIER_S_POOL = [
    "Leftovers", "Life Orb", "Choice Band", "Choice Specs", "Choice Scarf",
    "Assault Vest", "Focus Sash",
]

CHOICE_LIFE_ORB_POOL = [
    "Choice Band", "Choice Specs", "Choice Scarf", "Life Orb",
]

FARMING_ZONE_NAMES = {
    "minas": "Minas",
    "bosques": "Bosques",
    "ciudad": "Ciudad",
    "templo": "Templo",
    "casino": "Casino",
    "montanas_nevadas": "Montañas Nevadas",
}

CABLE_LINK_ITEM = "Cable Link"
ABILITY_CAPSULE_ITEM = "Capsula Habilidad"
DNA_SPLICERS_ITEM = "DNA Splicers"
FORM_CHANGE_ITEM = "Cambia Formas"
OMNIPIEDRA_ITEM = "OmniPiedra"
TM_BOOSTER_PACK_SIZE = 2


EVENTS_YEAR_1 = [
    # --- POSITIVOS (11) ---
    {
        "id": "e1_capsula_habilidad",
        "category": "positive",
        "title": "💊 Cápsula Habilidad",
        "description": "Encontraste una Cápsula Habilidad. Puedes usarla para cambiar la habilidad de uno de tus Pokémon.",
        "type": "item_grant",
        "granted_item": ABILITY_CAPSULE_ITEM,
    },
    {
        "id": "e1_cambio_naturaleza",
        "category": "positive",
        "title": "🌿 Cambio de Naturaleza",
        "description": "Un cuidador experto puede cambiar la naturaleza de uno de tus Pokémon al instante.",
        "type": "nature_change",
    },
    {
        "id": "e1_cable_link",
        "category": "positive",
        "title": "🔗 Cable Link",
        "description": "Encontraste un Cable Link. Puedes usarlo para intercambiar un Pokémon en la fase de preparación.",
        "type": "item_grant",
        "granted_item": CABLE_LINK_ITEM,
    },
    {
        "id": "e1_mt_booster_pack",
        "category": "positive",
        "title": "📦 MT Booster Pack",
        "description": "Encontraste un MT Booster Pack con 2 MTs aleatorias.",
        "type": "tm_booster_pack",
    },
    {
        "id": "e1_objeto",
        "category": "positive",
        "title": "🎁 Hallazgo de Objeto",
        "description": "Encontraste un objeto competitivo de Año 1 tirado en la ruta.",
        "type": "item_grant",
        "item_tier": 1,
    },
    {
        "id": "e1_rebuscar_basura",
        "category": "positive",
        "title": "🗑️ Rebuscar la Basura",
        "description": "Rebuscas en la basura y consigues 3 tiradas en la ruleta (15% Leftovers, 25% Objeto útil, 60% Baya competitiva).",
        "type": "trash_scavenge",
    },
    {
        "id": "e1_yacimiento_piedras",
        "category": "positive",
        "title": "💎 Yacimiento de Piedras",
        "description": "Descubres un filón mineral con 2 Piedras Evolutivas aleatorias.",
        "type": "stone_deposit",
        "deposit_year": 1,
    },
    {
        "id": "e1_brujula_farmeo",
        "category": "positive",
        "title": "🧭 Brújula de Farmeo",
        "description": "En la Fase de Farmeo de este año, todos tus Pokémon enviados obtienen +20% de probabilidad de éxito.",
        "type": "farming_compass",
    },
    {
        "id": "e1_cupon_vip",
        "category": "positive",
        "title": "🏷️ Cupón VIP de Tienda",
        "description": "Tu próxima compra en la Tienda (objetos o ruletas) tiene 50% de descuento (hasta $100K de ahorro).",
        "type": "shop_vip_coupon",
    },
    {
        "id": "e1_entrenamiento_intensivo",
        "category": "positive",
        "title": "🏋️ Entrenamiento Intensivo",
        "description": "Durante el torneo de este año, tu límite de EVs sube en +60 EVs (de 100 a 160 EVs).",
        "type": "ev_training_boost",
        "ev_delta": 60,
    },
    {
        "id": "e1_informante_subasta",
        "category": "positive",
        "title": "🔍 Informante de Subasta",
        "description": "En las primeras 3 rondas de la subasta del próximo año verás desbloqueada la pista de Habilidad desde el inicio.",
        "type": "auction_informant",
    },

    # --- NEUTRALES (8) ---
    {
        "id": "e1_intercambio_prodigioso",
        "category": "neutral",
        "title": "🔄 Intercambio Prodigioso",
        "description": "Intercambia uno de tus Pokémon por otro al azar del mismo tier y año.",
        "type": "wonder_trade",
    },
    {
        "id": "e1_coinflip",
        "category": "neutral",
        "title": "🪙 Coinflip",
        "description": "Apuesta hasta $100K. Si ganas, duplicas la apuesta; si pierdes, pierdes lo apostado. También puedes rechazar la oferta.",
        "type": "coinflip",
        "max_bet": 100000,
    },
    {
        "id": "e1_trafico_pokemon",
        "category": "neutral",
        "title": "🕶️ Tráfico Pokémon",
        "description": "Un comprador turbio te ofrece un pago misterioso entre $50K y $220K por uno de tus Pokémon. También puedes rechazar la oferta.",
        "type": "pokemon_traffic",
    },
    {
        "id": "e1_maestro_disco",
        "category": "neutral",
        "title": "💿 Maestro Disco",
        "description": "Paga $50K para recibir 1 MT aleatoria al instante y tener un 35% de probabilidad de conservar cada MT al usarla este año y el próximo. Rechazable.",
        "type": "master_disk",
    },
    {
        "id": "e1_pokeradar",
        "category": "neutral",
        "title": "📡 Pokeradar Calibrado",
        "description": "Elige 1 tipo elemental. En la próxima subasta, el primer Pokémon que ganes de ese tipo cuesta 40% menos; mientras no lo consigas, los de otro tipo cuestan +15% extra.",
        "type": "pokeradar",
    },
    {
        "id": "e1_mercado_negro",
        "category": "neutral",
        "title": "🎰 Fichas del Mercado Negro",
        "description": "Paga $60K por una Caja Sorpresa: 40% Objeto Tier S, 35% 2 MTs aleatorias o 25% 1 baya común. También puedes rechazar la oferta.",
        "type": "black_market_box",
    },
    {
        "id": "e1_expedicion_arriesgada",
        "category": "neutral",
        "title": "⛏️ Expedición Arriesgada",
        "description": "En el Farmeo de este año, la probabilidad de éxito de todos tus Pokémon se divide a la mitad (/2), pero cada éxito otorga doble recompensa. Rechazable.",
        "type": "risky_expedition",
    },
    {
        "id": "e1_intercambio_suministros",
        "category": "neutral",
        "title": "⚖️ Intercambio de Suministros",
        "description": "Entrega 1 objeto de tu inventario a cambio de $90K inmediatos. También puedes rechazar la oferta.",
        "type": "supply_liquidation",
    },

    # --- NEGATIVOS (7) ---
    {
        "id": "e1_no_se_contar",
        "category": "negative",
        "title": "🧮 No Sé Contar",
        "description": "Hasta que ganes una subasta del próximo año, tus pujas deben aumentar de $50K en $50K.",
        "type": "no_se_contar",
    },
    {
        "id": "e1_a_deuda",
        "category": "negative",
        "title": "💸 A Deuda",
        "description": "Hasta que ganes una subasta del próximo año, pagarás un 25% más por tu compra.",
        "type": "a_deuda",
    },
    {
        "id": "e1_pokemon_ciego",
        "category": "negative",
        "title": "🙈 El Pokémon Ciego",
        "description": "En las primeras 3 rondas de la subasta del próximo año no podrás ver las pistas ni el Pokémon revelado hasta que termine el lote.",
        "type": "pokemon_blind",
        "blind_rounds": 3,
    },
    {
        "id": "e1_se_mira_no_se_toca",
        "category": "negative",
        "title": "👀 Se Mira Pero NO se Toca",
        "description": "En las primeras 2 subastas del próximo año no podrás pujar, pero verás al Pokémon, sus stats y su habilidad desde el comienzo.",
        "type": "se_mira_no_se_toca",
    },
    {
        "id": "e1_clima_hostil",
        "category": "negative",
        "title": "🌧️ Clima Hostil",
        "description": "En la Fase de Farmeo de este año, todos tus Pokémon sufren -20% de probabilidad de éxito.",
        "type": "hostile_weather",
    },
    {
        "id": "e1_zona_clausurada",
        "category": "negative",
        "title": "🚫 Zona Clausurada",
        "description": "Una zona de farmeo aleatoria queda bloqueada para ti durante la Fase de Farmeo de este año.",
        "type": "closed_zone",
    },
    {
        "id": "e1_aduana_tienda",
        "category": "negative",
        "title": "🛃 Aduana de Tienda",
        "description": "Durante la preparación de este año, todos los precios de la Tienda te costarán un 20% más.",
        "type": "shop_customs",
    },
]


EVENTS_YEAR_2 = [
    # --- POSITIVOS (11) ---
    {
        "id": "e2_capsula_habilidad",
        "category": "positive",
        "title": "💊 Cápsula Habilidad",
        "description": "Encontraste una Cápsula Habilidad. Puedes usarla para cambiar la habilidad de uno de tus Pokémon.",
        "type": "item_grant",
        "granted_item": ABILITY_CAPSULE_ITEM,
    },
    {
        "id": "e2_cambio_naturaleza",
        "category": "positive",
        "title": "🌿 Cambio de Naturaleza",
        "description": "Un cuidador experto puede cambiar la naturaleza de uno de tus Pokémon al instante.",
        "type": "nature_change",
    },
    {
        "id": "e2_cable_link",
        "category": "positive",
        "title": "🔗 Cable Link",
        "description": "Encontraste un Cable Link. Puedes usarlo para intercambiar un Pokémon en la fase de preparación.",
        "type": "item_grant",
        "granted_item": CABLE_LINK_ITEM,
    },
    {
        "id": "e2_mt_booster_pack",
        "category": "positive",
        "title": "📦 MT Booster Pack",
        "description": "Encontraste un MT Booster Pack con 2 MTs aleatorias.",
        "type": "tm_booster_pack",
    },
    {
        "id": "e2_objeto",
        "category": "positive",
        "title": "🎁 Hallazgo de Objeto",
        "description": "Encontraste un objeto competitivo de Año 2 tirado en la ruta.",
        "type": "item_grant",
        "item_tier": 2,
    },
    {
        "id": "e2_rebuscar_basura",
        "category": "positive",
        "title": "🗑️ Rebuscar la Basura",
        "description": "Rebuscas en la basura y consigues 3 tiradas en la ruleta (15% Leftovers, 25% Objeto útil, 60% Baya competitiva).",
        "type": "trash_scavenge",
    },
    {
        "id": "e2_yacimiento_piedras",
        "category": "positive",
        "title": "💎 Yacimiento de Piedras",
        "description": "Encuentras 1 Piedra Evolutiva aleatoria y 1 ítem Cambia Formas.",
        "type": "stone_deposit",
        "deposit_year": 2,
    },
    {
        "id": "e2_brujula_farmeo",
        "category": "positive",
        "title": "🧭 Brújula de Farmeo",
        "description": "En la Fase de Farmeo de este año, todos tus Pokémon enviados obtienen +20% de probabilidad de éxito.",
        "type": "farming_compass",
    },
    {
        "id": "e2_cupon_vip",
        "category": "positive",
        "title": "🏷️ Cupón VIP de Tienda",
        "description": "Tu próxima compra en la Tienda (objetos o ruletas) tiene 50% de descuento (hasta $100K de ahorro).",
        "type": "shop_vip_coupon",
    },
    {
        "id": "e2_entrenamiento_intensivo",
        "category": "positive",
        "title": "🏋️ Entrenamiento Intensivo",
        "description": "Durante el torneo de este año, tu límite de EVs sube en +60 EVs (de 300 a 360 EVs).",
        "type": "ev_training_boost",
        "ev_delta": 60,
    },
    {
        "id": "e2_informante_subasta",
        "category": "positive",
        "title": "🔍 Informante de Subasta",
        "description": "En las primeras 3 rondas de la subasta del próximo año verás desbloqueada la pista de Habilidad desde el inicio.",
        "type": "auction_informant",
    },

    # --- NEUTRALES (9) ---
    {
        "id": "e2_intercambio_prodigioso",
        "category": "neutral",
        "title": "🔄 Intercambio Prodigioso",
        "description": "Intercambia uno de tus Pokémon por otro al azar del mismo tier y año.",
        "type": "wonder_trade",
    },
    {
        "id": "e2_coinflip",
        "category": "neutral",
        "title": "🪙 Coinflip",
        "description": "Apuesta hasta $150K. Si ganas, duplicas la apuesta; si pierdes, pierdes lo apostado. También puedes rechazar la oferta.",
        "type": "coinflip",
        "max_bet": 150000,
    },
    {
        "id": "e2_trafico_pokemon",
        "category": "neutral",
        "title": "🕶️ Tráfico Pokémon",
        "description": "Un comprador turbio te ofrece un pago misterioso entre $50K y $220K por uno de tus Pokémon. También puedes rechazar la oferta.",
        "type": "pokemon_traffic",
    },
    {
        "id": "e2_maestro_disco",
        "category": "neutral",
        "title": "💿 Maestro Disco",
        "description": "Paga $50K para recibir 1 MT aleatoria al instante y tener un 35% de probabilidad de conservar cada MT al usarla este año y el próximo. Rechazable.",
        "type": "master_disk",
    },
    {
        "id": "e2_pokeradar",
        "category": "neutral",
        "title": "📡 Pokeradar Calibrado",
        "description": "Elige 1 tipo elemental. En la próxima subasta, el primer Pokémon que ganes de ese tipo cuesta 40% menos; mientras no lo consigas, los de otro tipo cuestan +15% extra.",
        "type": "pokeradar",
    },
    {
        "id": "e2_mercado_negro",
        "category": "neutral",
        "title": "🎰 Fichas del Mercado Negro",
        "description": "Paga $60K por una Caja Sorpresa: 40% Objeto Tier S, 35% 2 MTs aleatorias o 25% 1 baya común. También puedes rechazar la oferta.",
        "type": "black_market_box",
    },
    {
        "id": "e2_expedicion_arriesgada",
        "category": "neutral",
        "title": "⛏️ Expedición Arriesgada",
        "description": "En el Farmeo de este año, la probabilidad de éxito de todos tus Pokémon se divide a la mitad (/2), pero cada éxito otorga doble recompensa. Rechazable.",
        "type": "risky_expedition",
    },
    {
        "id": "e2_intercambio_suministros",
        "category": "neutral",
        "title": "⚖️ Intercambio de Suministros",
        "description": "Entrega 1 objeto de tu inventario a cambio de $90K inmediatos. También puedes rechazar la oferta.",
        "type": "supply_liquidation",
    },
    {
        "id": "e2_dopaje_laboratorio",
        "category": "neutral",
        "title": "💉 Dopaje de Laboratorio",
        "description": "Paga $90K para inyectar +100 EVs de límite propio a uno de tus Pokémon durante el Año 2. También puedes rechazar la oferta.",
        "type": "lab_doping",
        "doping_year": 2,
    },

    # --- NEGATIVOS (10) ---
    {
        "id": "e2_no_se_contar",
        "category": "negative",
        "title": "🧮 No Sé Contar",
        "description": "Hasta que ganes una subasta del próximo año, tus pujas deben aumentar de $50K en $50K.",
        "type": "no_se_contar",
    },
    {
        "id": "e2_a_deuda",
        "category": "negative",
        "title": "💸 A Deuda",
        "description": "Hasta que ganes una subasta del próximo año, pagarás un 25% más por tu compra.",
        "type": "a_deuda",
    },
    {
        "id": "e2_pokemon_ciego",
        "category": "negative",
        "title": "🙈 El Pokémon Ciego",
        "description": "En las primeras 3 rondas de la subasta del próximo año no podrás ver las pistas ni el Pokémon revelado hasta que termine el lote.",
        "type": "pokemon_blind",
        "blind_rounds": 3,
    },
    {
        "id": "e2_se_mira_no_se_toca",
        "category": "negative",
        "title": "👀 Se Mira Pero NO se Toca",
        "description": "En las primeras 2 subastas del próximo año no podrás pujar, pero verás al Pokémon, sus stats y su habilidad desde el comienzo.",
        "type": "se_mira_no_se_toca",
    },
    {
        "id": "e2_clima_hostil",
        "category": "negative",
        "title": "🌧️ Clima Hostil",
        "description": "En la Fase de Farmeo de este año, todos tus Pokémon sufren -20% de probabilidad de éxito.",
        "type": "hostile_weather",
    },
    {
        "id": "e2_zona_clausurada",
        "category": "negative",
        "title": "🚫 Zona Clausurada",
        "description": "Una zona de farmeo aleatoria queda bloqueada para ti durante la Fase de Farmeo de este año.",
        "type": "closed_zone",
    },
    {
        "id": "e2_aduana_tienda",
        "category": "negative",
        "title": "🛃 Aduana de Tienda",
        "description": "Durante la preparación de este año, todos los precios de la Tienda te costarán un 20% más.",
        "type": "shop_customs",
    },
    {
        "id": "e2_mochila_rota",
        "category": "negative",
        "title": "🎒 Mochila Rota",
        "description": "Un agujero en tu mochila hace que pierdas 1 objeto aleatorio de tu inventario (si no tienes objetos, pierdes $50K).",
        "type": "broken_bag",
    },
    {
        "id": "e2_fatiga_entrenamiento",
        "category": "negative",
        "title": "🪫 Fatiga de Entrenamiento",
        "description": "Durante el torneo de este año, tu límite de EVs se reduce en -60 EVs (de 300 a 240 EVs).",
        "type": "ev_training_fatigue",
        "ev_delta": -60,
    },
    {
        "id": "e2_objetos_pegajosos",
        "category": "negative",
        "title": "🧲 Objetos Pegajosos",
        "description": "Todos los objetos que ya están equipados en tus Pokémon quedan pegados y no podrán desequiparse ni reemplazarse el resto de la partida.",
        "type": "sticky_items",
    },
]


EVENTS_YEAR_3 = [
    # --- POSITIVOS (9) ---
    {
        "id": "e3_capsula_habilidad",
        "category": "positive",
        "title": "💊 Cápsula Habilidad",
        "description": "Encontraste una Cápsula Habilidad. Puedes usarla para cambiar la habilidad de uno de tus Pokémon.",
        "type": "item_grant",
        "granted_item": ABILITY_CAPSULE_ITEM,
    },
    {
        "id": "e3_cambio_naturaleza",
        "category": "positive",
        "title": "🌿 Cambio de Naturaleza",
        "description": "Un cuidador experto puede cambiar la naturaleza de uno de tus Pokémon al instante.",
        "type": "nature_change",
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
        "id": "e3_mt_booster_pack",
        "category": "positive",
        "title": "📦 MT Booster Pack Élite",
        "description": "Encontraste un MT Booster Pack Élite con 2 MTs aleatorias y 1 MT OP garantizada.",
        "type": "tm_booster_pack",
        "include_op_tm": True,
    },
    {
        "id": "e3_objeto",
        "category": "positive",
        "title": "🎁 Hallazgo de Objeto Tier S",
        "description": "Encontraste un objeto competitivo de Tier S tirado en la ruta.",
        "type": "item_grant",
        "item_tier": 3,
    },
    {
        "id": "e3_cupon_vip",
        "category": "positive",
        "title": "🏷️ Cupón VIP de Tienda",
        "description": "Tu próxima compra en la Tienda del Año 3 (objetos o ruletas) tiene 50% de descuento (hasta $100K de ahorro).",
        "type": "shop_vip_coupon",
    },
    {
        "id": "e3_reliquia_campeon",
        "category": "positive",
        "title": "✨ Reliquia del Campeón",
        "description": "Elige tu recompensa final: 1 OmniPiedra, o 1 Menta a elección + $75K.",
        "type": "champion_relic",
    },
    {
        "id": "e3_kit_refuerzo_final",
        "category": "positive",
        "title": "💎 Kit de Refuerzo Final",
        "description": "Recibes 1 MT OP aleatoria y +$50K para terminar de armar tu equipo.",
        "type": "final_reinforcement_kit",
    },
    {
        "id": "e3_suministro_batalla",
        "category": "positive",
        "title": "🎯 Suministro de Batalla",
        "description": "Recibes 1 Tabla elemental aleatoria, 1 Baya competitiva aleatoria y +$50K.",
        "type": "battle_supply",
    },

    # --- NEUTRALES (7) ---
    {
        "id": "e3_intercambio_prodigioso",
        "category": "neutral",
        "title": "🔄 Intercambio Prodigioso",
        "description": "Intercambia uno de tus Pokémon por otro al azar del mismo tier y año.",
        "type": "wonder_trade",
    },
    {
        "id": "e3_coinflip",
        "category": "neutral",
        "title": "🪙 Coinflip",
        "description": "Apuesta hasta $200K. Si ganas, duplicas la apuesta; si pierdes, pierdes lo apostado. También puedes rechazar la oferta.",
        "type": "coinflip",
        "max_bet": 200000,
    },
    {
        "id": "e3_trafico_pokemon",
        "category": "neutral",
        "title": "🕶️ Tráfico Pokémon",
        "description": "Un comprador turbio te ofrece un pago misterioso entre $50K y $220K por uno de tus Pokémon. También puedes rechazar la oferta.",
        "type": "pokemon_traffic",
    },
    {
        "id": "e3_maestro_disco",
        "category": "neutral",
        "title": "💿 Maestro Disco",
        "description": "Paga $50K para recibir 1 MT aleatoria al instante y tener un 35% de probabilidad de conservar cada MT al usarla este año. Rechazable.",
        "type": "master_disk",
    },
    {
        "id": "e3_mercado_negro",
        "category": "neutral",
        "title": "🎰 Fichas del Mercado Negro",
        "description": "Paga $60K por una Caja Sorpresa: 40% Objeto Tier S, 35% 2 MTs aleatorias o 25% 1 baya común. También puedes rechazar la oferta.",
        "type": "black_market_box",
    },
    {
        "id": "e3_intercambio_suministros",
        "category": "neutral",
        "title": "⚖️ Intercambio de Suministros",
        "description": "Entrega 1 objeto de tu inventario a cambio de $90K inmediatos. También puedes rechazar la oferta.",
        "type": "supply_liquidation",
    },
    {
        "id": "e3_dopaje_laboratorio",
        "category": "neutral",
        "title": "💉 Dopaje de Laboratorio",
        "description": "Paga $90K para obtener un objeto ofensivo aleatorio (Choice Band, Choice Specs, Choice Scarf o Life Orb). También puedes rechazar la oferta.",
        "type": "lab_doping",
        "doping_year": 3,
    },

    # --- NEGATIVOS (6) ---
    {
        "id": "e3_aduana_tienda",
        "category": "negative",
        "title": "🛃 Aduana de Tienda",
        "description": "Durante la preparación del Año 3, todos los precios de la Tienda te costarán un 20% más.",
        "type": "shop_customs",
    },
    {
        "id": "e3_mochila_rota",
        "category": "negative",
        "title": "🎒 Mochila Rota",
        "description": "Un agujero en tu mochila hace que pierdas 1 objeto aleatorio de tu inventario (si no tienes objetos, pierdes $50K).",
        "type": "broken_bag",
    },
    {
        "id": "e3_fatiga_entrenamiento",
        "category": "negative",
        "title": "🪫 Fatiga de Entrenamiento",
        "description": "Durante el Torneo Final, tu límite de EVs se reduce en -60 EVs (de 510 a 450 EVs).",
        "type": "ev_training_fatigue",
        "ev_delta": -60,
    },
    {
        "id": "e3_objetos_pegajosos",
        "category": "negative",
        "title": "🧲 Objetos Pegajosos",
        "description": "Todos los objetos que ya están equipados en tus Pokémon quedan pegados y no podrán desequiparse ni reemplazarse el resto de la partida.",
        "type": "sticky_items",
    },
    {
        "id": "e3_impuesto_inscripcion",
        "category": "negative",
        "title": "🧾 Impuesto de Inscripción",
        "description": "Tasa obligatoria del Torneo Final: pagas $80K (si no te alcanza, pierdes todo tu saldo restante).",
        "type": "registration_tax",
        "tax_amount": 80000,
    },
    {
        "id": "e3_naturaleza_inestable",
        "category": "negative",
        "title": "🎲 Naturaleza Inestable",
        "description": "Una anomalía genética altera al azar la naturaleza de 6 Pokémon aleatorios de tu caja.",
        "type": "unstable_nature",
        "affected_count": 6,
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
    ev_type = event.get("type")

    if ev_type == "pokemon_traffic":
        event["traffic_amount"] = _generate_traffic_amount()
    elif ev_type == "trash_scavenge":
        spins = 3
        granted = []
        for _ in range(spins):
            roll = random.random()
            if roll < 0.15:
                granted.append("Leftovers")
            elif roll < 0.40:
                granted.append(random.choice(TRASH_USEFUL_ITEMS_POOL))
            else:
                granted.append(random.choice(COMPETITIVE_BERRIES_POOL))
        event["granted_items"] = granted
        event["reward_is_random"] = True
        event["roulette_pool"] = list(dict.fromkeys(["Leftovers"] + TRASH_USEFUL_ITEMS_POOL + COMPETITIVE_BERRIES_POOL))
    elif ev_type == "tm_booster_pack":
        all_tms = list(TM_MOVES)
        granted = random.sample(all_tms, min(TM_BOOSTER_PACK_SIZE, len(all_tms)))
        if event.get("include_op_tm"):
            op_candidates = [tm for tm in OP_TMS_POOL if tm not in granted] or list(OP_TMS_POOL)
            granted.append(random.choice(op_candidates))
        event["granted_items"] = granted
        event["reward_is_random"] = True
    elif ev_type == "stone_deposit":
        deposit_year = int(event.get("deposit_year", 1))
        if deposit_year == 2:
            event["granted_items"] = [random.choice(EVOLUTION_STONES_POOL), FORM_CHANGE_ITEM]
        else:
            event["granted_items"] = random.sample(EVOLUTION_STONES_POOL, min(2, len(EVOLUTION_STONES_POOL)))
        event["reward_is_random"] = True
    elif ev_type == "final_reinforcement_kit":
        event["granted_item"] = random.choice(OP_TMS_POOL)
        event["amount"] = 50000
        event["reward_is_random"] = True
    elif ev_type == "battle_supply":
        event["granted_items"] = [random.choice(PLATES_POOL), random.choice(COMPETITIVE_BERRIES_POOL)]
        event["amount"] = 50000
        event["reward_is_random"] = True
    elif ev_type == "closed_zone":
        zone_key = random.choice(list(FARMING_ZONE_NAMES.keys()))
        event["closed_zone_key"] = zone_key
        event["closed_zone_name"] = FARMING_ZONE_NAMES[zone_key]
        event["description"] = (
            f"La zona de farmeo {FARMING_ZONE_NAMES[zone_key]} queda clausurada para ti "
            "durante la Fase de Farmeo de este año."
        )
    elif ev_type in ("item_grant", "mixed_grant") and not event.get("granted_item"):
        tier = int(event.get("item_tier", 0) or 0)
        if tier == 1:
            pool = ITEMS_POOL_YEAR_1
        elif tier == 2:
            pool = ITEMS_POOL_YEAR_2
        elif tier == 3:
            pool = ITEMS_POOL_YEAR_3
        else:
            pool = ITEMS_POOL
        event["granted_item"] = random.choice(pool)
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
    """Genera un monto entre $50K y $220K en múltiplos de $5K (media ~$120K)."""
    # Distribución triangular entre 50K y 220K con moda en 105K -> media ~125K,
    # con chance real de sacar premios altos (180K-220K) o bajos (50K-80K).
    raw = random.triangular(50000, 220000, 105000)
    stepped = int(round(raw / 5000.0)) * 5000
    return max(50000, min(220000, stepped))


def _generate_casino_amount() -> int:
    """Genera un premio del Casino en farmeo ($0K a $125K con parada creciente)."""
    amount = 0
    step = 5000
    max_amount = 125000
    while amount < max_amount:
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
    """Aplica los efectos básicos de un evento al estado del jugador y retorna un resumen del impacto."""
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
        "pokemon_count": len(player_state.get("pokemon", [])),
    }
