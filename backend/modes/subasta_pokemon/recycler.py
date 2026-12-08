"""
backend/modes/subasta_pokemon/recycler.py

Sistema de Reciclador (3 ítems -> 1 mejora) para Subasta Pokémon V2.0.
Soporta dos vertientes simultáneas:
  1. Recetas exactas (3 ítems de la misma familia -> resultado exacto o controlado).
  2. Mezcla libre (3 ítems mezclados -> pool aleatoria escalada por Año 1, 2 o 3).
"""

import random
from typing import Any, Dict, List, Optional, Tuple

from backend.modes.subasta_pokemon import events_data, poke_api

NON_RECYCLABLE_ITEMS = {
    "Master Ball",
}

SPECIAL_UTILITY_ITEMS = {
    "DNA Splicers",
    "Capsula Habilidad",
    "Cambia Formas",
    "Cable Link",
    "OmniPiedra",
}

MINT_SET = {f"{n} Mint" for n in poke_api.POKEMON_NATURES}
PLATE_SET = set(events_data.PLATES_POOL)
STONE_SET = set(events_data.EVOLUTION_STONES_POOL)
OP_TM_SET = set(events_data.OP_TMS_POOL)

TIER_S_HELD_ITEMS = [
    "Leftovers",
    "Life Orb",
    "Choice Band",
    "Choice Specs",
    "Choice Scarf",
    "Assault Vest",
    "Focus Sash",
]

RANDOM_COMPETITIVE_BY_YEAR: Dict[int, List[str]] = {
    1: ["Eviolite", "Rocky Helmet", "Heavy-Duty Boots", "Flame Orb", "Focus Sash", "Sitrus Berry"],
    2: ["Assault Vest", "Focus Sash", "Rocky Helmet", "Heavy-Duty Boots", "Flame Orb", "Life Orb"],
    3: list(TIER_S_HELD_ITEMS),
}


def is_recyclable_item(item_name: str) -> bool:
    name = str(item_name or "").strip()
    if not name or name in NON_RECYCLABLE_ITEMS:
        return False
    return True


def classify_item_family(item_name: str) -> str:
    """Clasifica un ítem en su familia para detectar recetas exactas."""
    name = str(item_name or "").strip()
    if not name:
        return "unknown"
    if name in MINT_SET or name.endswith(" Mint"):
        return "mint"
    if name.startswith("MT ") or name in poke_api.TM_MOVES or name in OP_TM_SET:
        return "tm"
    if name in STONE_SET:
        return "stone"
    if name in PLATE_SET or name.endswith(" Plate"):
        return "plate"
    if name.endswith(" Berry") or name in events_data.COMPETITIVE_BERRIES_POOL:
        return "berry"
    if name in SPECIAL_UTILITY_ITEMS:
        return "special"
    return "held_item"


def detect_exact_recipe(items: List[str]) -> Optional[Dict[str, Any]]:
    """Devuelve metadatos de la receta exacta si los 3 ítems pertenecen a la misma familia."""
    if not isinstance(items, list) or len(items) != 3:
        return None
    families = [classify_item_family(i) for i in items]
    if len(set(families)) != 1:
        return None

    fam = families[0]
    if fam == "mint":
        return {
            "recipe_key": "exact_mint",
            "family": "mint",
            "requires_choice": True,
            "choice_kind": "mint",
            "label": "3× Mentas → Menta a elección",
        }
    if fam == "tm":
        return {
            "recipe_key": "exact_tm_op",
            "family": "tm",
            "requires_choice": False,
            "choice_kind": None,
            "label": "3× MTs → 1× MT OP aleatoria",
        }
    if fam == "stone":
        return {
            "recipe_key": "exact_omnipiedra",
            "family": "stone",
            "requires_choice": False,
            "choice_kind": None,
            "label": "3× Piedras Evolutivas → 1× OmniPiedra",
        }
    if fam == "plate":
        return {
            "recipe_key": "exact_plate",
            "family": "plate",
            "requires_choice": True,
            "choice_kind": "plate",
            "label": "3× Tablas → Tabla elemental a elección",
        }
    if fam == "berry":
        return {
            "recipe_key": "exact_sitrus",
            "family": "berry",
            "requires_choice": False,
            "choice_kind": None,
            "label": "3× Bayas → 1× Sitrus Berry",
        }
    if fam == "held_item":
        return {
            "recipe_key": "exact_tier_s",
            "family": "held_item",
            "requires_choice": False,
            "choice_kind": None,
            "label": "3× Objetos de Combate → 1× Objeto Tier S aleatorio",
        }
    return None


def _pick_avoiding_inputs(pool: List[str], input_items: List[str], rng: Any) -> str:
    input_set = set(input_items)
    filtered = [x for x in pool if x not in input_set]
    candidates = filtered if filtered else list(pool)
    return rng.choice(candidates)


def resolve_recycle(
    items: List[str],
    year: int = 1,
    choice_item: Optional[str] = None,
    rng: Optional[Any] = None,
) -> Tuple[bool, Dict[str, Any]]:
    """
    Resuelve un reciclaje de 3 ítems.
    Retorna `(True, result_dict)` si es válido, o `(False, {"error": msg})`.
    """
    if not isinstance(items, list) or len(items) != 3:
        return False, {"error": "Debes seleccionar exactamente 3 objetos para reciclar."}

    cleaned = [str(i or "").strip() for i in items]
    for name in cleaned:
        if not is_recyclable_item(name):
            return False, {"error": f"El objeto '{name}' no se puede reciclar."}

    rand_obj = rng or random
    y = max(1, min(3, int(year or 1)))
    exact = detect_exact_recipe(cleaned)

    if exact:
        key = exact["recipe_key"]
        if key == "exact_mint":
            chosen = str(choice_item or "").strip()
            if chosen not in MINT_SET:
                return False, {"error": "Elige una Menta válida para completar la receta."}
            reward = chosen
        elif key == "exact_plate":
            chosen = str(choice_item or "").strip()
            if chosen not in PLATE_SET:
                return False, {"error": "Elige una Tabla elemental válida para completar la receta."}
            reward = chosen
        elif key == "exact_omnipiedra":
            reward = events_data.OMNIPIEDRA_ITEM
        elif key == "exact_sitrus":
            reward = "Sitrus Berry"
        elif key == "exact_tm_op":
            reward = _pick_avoiding_inputs(events_data.OP_TMS_POOL, cleaned, rand_obj)
        elif key == "exact_tier_s":
            reward = _pick_avoiding_inputs(TIER_S_HELD_ITEMS, cleaned, rand_obj)
        else:
            reward = _pick_avoiding_inputs(TIER_S_HELD_ITEMS, cleaned, rand_obj)

        return True, {
            "reward_item": reward,
            "consumed_items": cleaned,
            "is_exact": True,
            "recipe_key": key,
            "recipe_label": exact["label"],
            "tier_label": "Receta Exacta",
        }

    # Mezcla libre escalada por año
    roll = rand_obj.random()
    all_tms = list(poke_api.TM_MOVES.keys())
    all_mints = sorted(MINT_SET)

    if y == 1:
        if roll < 0.40:
            reward = _pick_avoiding_inputs(RANDOM_COMPETITIVE_BY_YEAR[1], cleaned, rand_obj)
            tier_label = "Objeto Competitivo (A1)"
        elif roll < 0.70:
            reward = _pick_avoiding_inputs(all_tms, cleaned, rand_obj)
            tier_label = "MT Aleatoria"
        elif roll < 0.90:
            util_pool = list(events_data.EVOLUTION_STONES_POOL) + all_mints + [events_data.FORM_CHANGE_ITEM]
            reward = _pick_avoiding_inputs(util_pool, cleaned, rand_obj)
            tier_label = "Utilidad"
        else:
            reward = _pick_avoiding_inputs([events_data.ABILITY_CAPSULE_ITEM, "Leftovers"], cleaned, rand_obj)
            tier_label = "Jackpot"
    elif y == 2:
        if roll < 0.40:
            reward = _pick_avoiding_inputs(RANDOM_COMPETITIVE_BY_YEAR[2], cleaned, rand_obj)
            tier_label = "Objeto Competitivo (A2)"
        elif roll < 0.65:
            tm_pool = events_data.OP_TMS_POOL if rand_obj.random() < 0.50 else all_tms
            reward = _pick_avoiding_inputs(tm_pool, cleaned, rand_obj)
            tier_label = "MT Aleatoria"
        elif roll < 0.85:
            util_pool = [events_data.FORM_CHANGE_ITEM] + all_mints + list(events_data.EVOLUTION_STONES_POOL)
            reward = _pick_avoiding_inputs(util_pool, cleaned, rand_obj)
            tier_label = "Utilidad"
        else:
            reward = _pick_avoiding_inputs([events_data.ABILITY_CAPSULE_ITEM, "Leftovers"], cleaned, rand_obj)
            tier_label = "Jackpot"
    else:
        if roll < 0.40:
            reward = _pick_avoiding_inputs(RANDOM_COMPETITIVE_BY_YEAR[3], cleaned, rand_obj)
            tier_label = "Objeto Tier S"
        elif roll < 0.65:
            reward = _pick_avoiding_inputs(events_data.OP_TMS_POOL, cleaned, rand_obj)
            tier_label = "MT OP"
        elif roll < 0.85:
            util_pool = all_mints + [events_data.OMNIPIEDRA_ITEM]
            reward = _pick_avoiding_inputs(util_pool, cleaned, rand_obj)
            tier_label = "Utilidad Final"
        else:
            reward = _pick_avoiding_inputs([events_data.ABILITY_CAPSULE_ITEM, events_data.OMNIPIEDRA_ITEM], cleaned, rand_obj)
            tier_label = "Jackpot"

    return True, {
        "reward_item": reward,
        "consumed_items": cleaned,
        "is_exact": False,
        "recipe_key": "random_mix",
        "recipe_label": f"Mezcla Libre (Año {y})",
        "tier_label": tier_label,
    }
