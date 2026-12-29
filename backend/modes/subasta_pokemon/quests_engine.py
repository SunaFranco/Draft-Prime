"""
backend/modes/subasta_pokemon/quests_engine.py

Motor de Quests Generales para Subasta Pokémon.
Totalmente independiente del sistema de Órdenes:
- Cada quest solo puede ser completada por el PRIMER jugador que cumpla sus requisitos.
- Las quests secretas permanecen ocultas para un jugador hasta que obtiene su primer avance
  o alguien en la partida la completa.
"""

import random
import uuid
from typing import Any, Callable, Dict, List, Optional

from backend.modes.subasta_pokemon import quests_data


def _build_initial_quest_slot(quest_key: str, player_order: List[str]) -> dict:
    if quest_key == quests_data.LLAMADA_DIVINA_KEY:
        return {
            "completed_by": None,
            "completed_year": None,
            "plates_granted": [],
            "reward_pokemon_name": None,
            "reward_pokemon_image": None,
            "progress": {u: [] for u in player_order},
        }
    if quest_key == quests_data.PROYECTO_GENESIS_KEY:
        return {
            "completed_by": None,
            "completed_year": None,
            "drives_granted": [],
            "reward_pokemon_name": None,
            "reward_pokemon_image": None,
            "progress": {u: [] for u in player_order},
        }
    return {
        "completed_by": None,
        "completed_year": None,
        "progress": {u: 0 for u in player_order},
    }


def init_global_quests_state(subasta_state: dict, player_order: Optional[List[str]] = None) -> dict:
    """Inicializa el estado de Quests Generales dentro de `subasta_state`."""
    order = list(player_order or subasta_state.get("player_order") or subasta_state.get("players", {}).keys())
    quests_state = {
        "quests": {
            key: _build_initial_quest_slot(key, order)
            for key in quests_data.GLOBAL_QUESTS
        },
        "recent_completions": [],
    }
    subasta_state["global_quests"] = quests_state
    return quests_state


def ensure_global_quests_state(subasta_state: dict) -> dict:
    """Garantiza retrocompatibilidad con partidas ya iniciadas sin `global_quests`."""
    order = list(subasta_state.get("player_order") or subasta_state.get("players", {}).keys())
    gq = subasta_state.get("global_quests")
    if not isinstance(gq, dict):
        return init_global_quests_state(subasta_state, order)

    quests_map = gq.setdefault("quests", {})
    for key in quests_data.GLOBAL_QUESTS:
        slot = quests_map.setdefault(key, _build_initial_quest_slot(key, order))
        prog = slot.setdefault("progress", {})
        for u in order:
            if u not in prog:
                prog[u] = [] if key in (quests_data.LLAMADA_DIVINA_KEY, quests_data.PROYECTO_GENESIS_KEY) else 0
    gq.setdefault("recent_completions", [])
    return gq


def roll_farming_unown_drop(
    subasta_state: dict,
    username: str,
    rng: Optional[Any] = None,
    drop_chance: Optional[float] = None,
) -> Optional[str]:
    """
    Para la quest 'Llamada Divina':
    Con probabilidad fija igual en todas las zonas, encuentra una letra faltante de A-R-C-E-U-S.
    No otorga duplicados y deja de dropear en cuanto alguien completa la quest.
    """
    gq = ensure_global_quests_state(subasta_state)
    slot = gq["quests"].get(quests_data.LLAMADA_DIVINA_KEY)
    if not slot or slot.get("completed_by"):
        return None

    owned = list(slot.setdefault("progress", {}).setdefault(username, []))
    missing = [letter for letter in quests_data.LLAMADA_DIVINA_LETTERS if letter not in owned]
    if not missing:
        return None

    rand_obj = rng or random
    chance = quests_data.LLAMADA_DIVINA_UNOWN_DROP_CHANCE if drop_chance is None else float(drop_chance)
    if rand_obj.random() >= chance:
        return None

    found_letter = rand_obj.choice(missing)
    owned.append(found_letter)
    slot["progress"][username] = owned
    return found_letter


def try_complete_llamada_divina(
    subasta_state: dict,
    username: str,
    plate_items: List[str],
    add_item_fn: Callable[[dict, str, int], Any],
    fetch_pokemon_fn: Callable[[str, int], dict],
    level_cap: int,
    ensure_boxes_fn: Optional[Callable[[dict], Any]] = None,
    rng: Optional[Any] = None,
    tied_players: Optional[List[str]] = None,
) -> Optional[dict]:
    """
    Si `username` reunió las 6 letras de ARCEUS y nadie reclamó aún 'Llamada Divina',
    activa el evento: Arceus se une a su equipo y los 6 Unown se transforman en 6 Tablas de Tipo.
    Devuelve el dict del evento de completado o None.
    """
    gq = ensure_global_quests_state(subasta_state)
    slot = gq["quests"].get(quests_data.LLAMADA_DIVINA_KEY)
    if not slot or slot.get("completed_by"):
        return None

    owned = set(slot.get("progress", {}).get(username) or [])
    if not set(quests_data.LLAMADA_DIVINA_LETTERS).issubset(owned):
        return None

    player = subasta_state.get("players", {}).get(username)
    if not player:
        return None

    # 1. Crear a Arceus e incorporarlo al equipo del jugador
    arceus_data = fetch_pokemon_fn("Arceus", level_cap)
    if isinstance(arceus_data, dict):
        arceus_data = dict(arceus_data)
    else:
        arceus_data = {"name": "Arceus", "level": level_cap, "types": ["Normal"]}

    current_year = int(subasta_state.get("current_year", 1))
    arceus_data["level"] = level_cap
    arceus_data["acquisition_year"] = current_year
    arceus_data["acquisition_tier"] = "legendary"
    arceus_data["is_hidden"] = False
    arceus_data.setdefault(
        "image_url",
        "https://play.pokemonshowdown.com/sprites/gen5/arceus.png",
    )

    player.setdefault("pokemon", []).append(arceus_data)
    if ensure_boxes_fn:
        ensure_boxes_fn(player)

    # 2. Transformar los 6 Unown en 6 Tablas de Tipo aleatorias distintas
    rand_obj = rng or random
    pool = list(dict.fromkeys(plate_items or []))
    plate_count = min(quests_data.LLAMADA_DIVINA_PLATE_COUNT, len(pool))
    granted_plates = rand_obj.sample(pool, k=plate_count) if plate_count > 0 else []
    for plate_name in granted_plates:
        add_item_fn(player, plate_name, 1)

    # 3. Registrar completado único (solo el primero en lograrlo)
    slot["completed_by"] = username
    slot["completed_year"] = current_year
    slot["plates_granted"] = granted_plates
    slot["reward_pokemon_name"] = arceus_data.get("name", "Arceus")
    slot["reward_pokemon_image"] = arceus_data.get("image_url", "")

    tied_list = list(dict.fromkeys(tied_players or []))
    is_tie = len(tied_list) > 1
    if is_tie:
        tied_names = " y ".join(tied_list) if len(tied_list) == 2 else ", ".join(tied_list[:-1]) + f" y {tied_list[-1]}"
        completion_message = (
            f"¡Empate en Llamada Divina entre {tied_names} — Arceus eligió a {username}! "
            "Los 6 Unown se transformaron en 6 Tablas de Tipo y Arceus descendió del cielo para unirse a su equipo."
        )
    else:
        completion_message = (
            f"¡{username} reunió los 6 Unown (A·R·C·E·U·S) y completó Llamada Divina! "
            "Los 6 Unown se transformaron en 6 Tablas de Tipo y Arceus descendió del cielo para unirse a su equipo."
        )

    event_payload = {
        "event_id": str(uuid.uuid4()),
        "quest_key": quests_data.LLAMADA_DIVINA_KEY,
        "quest_name": quests_data.GLOBAL_QUESTS[quests_data.LLAMADA_DIVINA_KEY]["name"],
        "winner": username,
        "tied_players": tied_list if is_tie else [],
        "year": current_year,
        "letters": list(quests_data.LLAMADA_DIVINA_LETTERS),
        "pokemon": {
            "name": arceus_data.get("name", "Arceus"),
            "image_url": arceus_data.get("image_url", ""),
            "types": arceus_data.get("types", ["Normal"]),
            "nature": arceus_data.get("nature", "Hardy"),
            "ability": arceus_data.get("ability", "Multitype"),
            "level": level_cap,
        },
        "plates": granted_plates,
        "message": completion_message,
    }
    gq.setdefault("recent_completions", []).append(event_payload)
    return event_payload


def roll_recycle_genesect_drive(
    subasta_state: dict,
    username: str,
    rng: Optional[Any] = None,
    drop_chance: Optional[float] = None,
) -> Optional[str]:
    """
    Para la quest 'Proyecto Génesis':
    Cada vez que un jugador recicla, tiene una probabilidad baja de rescatar un Módulo
    faltante de Genesect (Burn/Chill/Douse/Shock Drive). Sin duplicados y se detiene
    en cuanto alguien completa la quest.
    """
    gq = ensure_global_quests_state(subasta_state)
    slot = gq["quests"].get(quests_data.PROYECTO_GENESIS_KEY)
    if not slot or slot.get("completed_by"):
        return None

    owned = list(slot.setdefault("progress", {}).setdefault(username, []))
    missing = [drive for drive in quests_data.PROYECTO_GENESIS_DRIVES if drive not in owned]
    if not missing:
        return None

    rand_obj = rng or random
    chance = quests_data.PROYECTO_GENESIS_DRIVE_DROP_CHANCE if drop_chance is None else float(drop_chance)
    if rand_obj.random() >= chance:
        return None

    found_drive = rand_obj.choice(missing)
    owned.append(found_drive)
    slot["progress"][username] = owned
    return found_drive


def try_complete_proyecto_genesis(
    subasta_state: dict,
    username: str,
    add_item_fn: Callable[[dict, str, int], Any],
    fetch_pokemon_fn: Callable[[str, int], dict],
    level_cap: int,
    ensure_boxes_fn: Optional[Callable[[dict], Any]] = None,
) -> Optional[dict]:
    """
    Si `username` reunió los 4 Módulos de Genesect y nadie completó aún 'Proyecto Génesis',
    reconstruye a Genesect (al nivel del año actual) y entrega los 4 Módulos al inventario.
    """
    gq = ensure_global_quests_state(subasta_state)
    slot = gq["quests"].get(quests_data.PROYECTO_GENESIS_KEY)
    if not slot or slot.get("completed_by"):
        return None

    owned = set(slot.get("progress", {}).get(username) or [])
    if not set(quests_data.PROYECTO_GENESIS_DRIVES).issubset(owned):
        return None

    player = subasta_state.get("players", {}).get(username)
    if not player:
        return None

    # 1. Crear a Genesect e incorporarlo al equipo del jugador
    genesect_data = fetch_pokemon_fn("Genesect", level_cap)
    if isinstance(genesect_data, dict):
        genesect_data = dict(genesect_data)
    else:
        genesect_data = {"name": "Genesect", "level": level_cap, "types": ["Bug", "Steel"]}

    current_year = int(subasta_state.get("current_year", 1))
    genesect_data["level"] = level_cap
    genesect_data["acquisition_year"] = current_year
    genesect_data["acquisition_tier"] = "legendary"
    genesect_data["is_hidden"] = False
    genesect_data.setdefault(
        "image_url",
        "https://play.pokemonshowdown.com/sprites/gen5/genesect.png",
    )

    player.setdefault("pokemon", []).append(genesect_data)
    if ensure_boxes_fn:
        ensure_boxes_fn(player)

    # 2. Entregar los 4 Módulos al inventario
    granted_drives = list(quests_data.PROYECTO_GENESIS_DRIVES)
    for drive_name in granted_drives:
        add_item_fn(player, drive_name, 1)

    # 3. Registrar completado único
    slot["completed_by"] = username
    slot["completed_year"] = current_year
    slot["drives_granted"] = granted_drives
    slot["reward_pokemon_name"] = genesect_data.get("name", "Genesect")
    slot["reward_pokemon_image"] = genesect_data.get("image_url", "")

    completion_message = (
        f"¡{username} reunió los 4 Módulos perdidos y completó Proyecto Génesis! "
        "Genesect fue reconstruido y se unió a su equipo junto con los 4 Módulos."
    )

    event_payload = {
        "event_id": str(uuid.uuid4()),
        "quest_key": quests_data.PROYECTO_GENESIS_KEY,
        "quest_name": quests_data.GLOBAL_QUESTS[quests_data.PROYECTO_GENESIS_KEY]["name"],
        "winner": username,
        "tied_players": [],
        "year": current_year,
        "drives": granted_drives,
        "pokemon": {
            "name": genesect_data.get("name", "Genesect"),
            "image_url": genesect_data.get("image_url", ""),
            "types": genesect_data.get("types", ["Bug", "Steel"]),
            "nature": genesect_data.get("nature", "Hardy"),
            "ability": genesect_data.get("ability", "Download"),
            "level": level_cap,
        },
        "message": completion_message,
    }
    gq.setdefault("recent_completions", []).append(event_payload)
    return event_payload


def build_client_quests_payload(subasta_state: dict, username: str) -> dict:
    """
    Construye el payload de Quests Generales para un jugador.
    Las quests secretas solo aparecen si el jugador ya tiene algún avance o si alguien la completó.
    """
    gq = ensure_global_quests_state(subasta_state)
    visible_quests: List[dict] = []

    for key, definition in quests_data.GLOBAL_QUESTS.items():
        slot = gq["quests"].get(key) or {}
        completed_by = slot.get("completed_by")

        if key == quests_data.LLAMADA_DIVINA_KEY:
            owned_letters = list(slot.get("progress", {}).get(username) or [])
            is_discovered = len(owned_letters) > 0 or bool(completed_by)
            if definition.get("secret", True) and not is_discovered:
                continue

            visible_quests.append({
                "key": key,
                "name": definition["name"],
                "subtitle": definition["subtitle"],
                "description": definition["description"],
                "reward_summary": definition["reward_summary"],
                "letters": list(definition["letters"]),
                "owned_letters": owned_letters,
                "progress_count": len(owned_letters),
                "target_count": definition["target_count"],
                "completed_by": completed_by,
                "completed_by_me": completed_by == username,
                "plates_granted": list(slot.get("plates_granted") or []) if completed_by == username else [],
                "reward_pokemon_name": slot.get("reward_pokemon_name"),
                "reward_pokemon_image": slot.get("reward_pokemon_image"),
            })
        elif key == quests_data.PROYECTO_GENESIS_KEY:
            owned_drives = list(slot.get("progress", {}).get(username) or [])
            is_discovered = len(owned_drives) > 0 or bool(completed_by)
            if definition.get("secret", True) and not is_discovered:
                continue

            visible_quests.append({
                "key": key,
                "name": definition["name"],
                "subtitle": definition["subtitle"],
                "description": definition["description"],
                "reward_summary": definition["reward_summary"],
                "drives": list(definition["drives"]),
                "owned_drives": owned_drives,
                "progress_count": len(owned_drives),
                "target_count": definition["target_count"],
                "completed_by": completed_by,
                "completed_by_me": completed_by == username,
                "drives_granted": list(slot.get("drives_granted") or []) if completed_by == username else [],
                "reward_pokemon_name": slot.get("reward_pokemon_name"),
                "reward_pokemon_image": slot.get("reward_pokemon_image"),
            })

    return {
        "has_visible_quests": len(visible_quests) > 0,
        "quests": visible_quests,
        "recent_completions": list(gq.get("recent_completions") or []),
    }
