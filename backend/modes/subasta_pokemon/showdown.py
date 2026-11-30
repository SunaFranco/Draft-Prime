"""
backend/modes/subasta_pokemon/showdown.py - Exportador de equipos a formato Pokémon Showdown
"""

from typing import List, Dict
from backend.modes.subasta_pokemon.poke_api import get_mega_info


def export_team_to_showdown(username: str, pokemon_list: List[dict], items_list: List[str] = None) -> str:
    """
    Convierte la lista de Pokémon de un jugador a la sintaxis estándar de Pokémon Showdown.
    Si el Pokémon es una forma Mega / Primigenia, se exporta con su nombre base y su
    Mega Piedra / objeto respectivo como ítem equipado.
    """
    items = items_list or []
    if isinstance(items, dict):
        items = [items.get(poke.get("name"), "Leftovers") for poke in pokemon_list] if False else []
    lines = [f"=== [gen9anythinggoes] Equipo de {username} ===", ""]

    for idx, poke in enumerate(pokemon_list):
        raw_name = poke.get("name", "Pikachu")
        level = poke.get("level", 40)
        ability = poke.get("ability", "Static")
        nature = poke.get("nature", "Hardy")
        primary_type = poke.get("primary_type", "Normal")

        mega_info = get_mega_info(poke)
        if mega_info:
            name = mega_info["base_name"]
            item = mega_info["mega_stone"]
        else:
            name = raw_name
            item = poke.get("item") or poke.get("held_item") or (items[idx] if idx < len(items) else "Leftovers")

        lines.append(f"{name} @ {item}")
        lines.append(f"Ability: {ability}")
        lines.append(f"Level: {level}")
        lines.append(f"Tera Type: {primary_type}")

        evs = poke.get("evs")
        if isinstance(evs, dict):
            ev_labels = [
                ("hp", "HP"),
                ("atk", "Atk"),
                ("def", "Def"),
                ("spa", "SpA"),
                ("spd", "SpD"),
                ("spe", "Spe"),
            ]
            ev_parts = [f"{int(evs[k])} {label}" for k, label in ev_labels if int(evs.get(k, 0) or 0) > 0]
            if ev_parts:
                lines.append(f"EVs: {' / '.join(ev_parts)}")

        lines.append(f"{nature} Nature")

        # Usar movimientos seleccionados por el jugador por nivel
        moves = poke.get("selected_moves")
        if not moves:
            moves = get_default_moves_for_type(primary_type)

        for move in moves[:4]:
            lines.append(f"- {move}")
        lines.append("")

    return "\n".join(lines)


def get_default_moves_for_type(primary_type: str) -> List[str]:
    """Genera 4 movimientos razonables según el tipo primario."""
    t = primary_type.capitalize()
    mapping = {
        "Fire": ["Flamethrower", "Fire Blast", "Will-O-Wisp", "Protect"],
        "Water": ["Scald", "Hydro Pump", "Ice Beam", "Protect"],
        "Grass": ["Giga Drain", "Energy Ball", "Toxic", "Synthesis"],
        "Electric": ["Thunderbolt", "Volt Switch", "Thunder Wave", "Protect"],
        "Psychic": ["Psychic", "Psyshock", "Calm Mind", "Recover"],
        "Dragon": ["Draco Meteor", "Dragon Pulse", "Dragon Dance", "Earthquake"],
        "Ghost": ["Shadow Ball", "Will-O-Wisp", "Hex", "Substitue"],
        "Dark": ["Dark Pulse", "Knock Off", "Sucker Punch", "Taunt"],
        "Steel": ["Flash Cannon", "Iron Head", "Stealth Rock", "Roost"],
        "Fighting": ["Close Combat", "Drain Punch", "Mach Punch", "Swords Dance"],
    }
    return mapping.get(t, ["Return", "Quick Attack", "Protect", "Toxic"])
