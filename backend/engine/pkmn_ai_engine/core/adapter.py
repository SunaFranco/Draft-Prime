"""
backend/engine/pkmn_ai_engine/core/adapter.py
Adaptador para transformar cualquier formato de Pokémon de Draft-Prime / Subasta
en un PokemonState oficial y totalmente jugable en el motor de combate.
"""

import math
from typing import Dict, Any, List, Optional
from .models import PokemonState, StatBlock, StatBoosts, MoveState
from .moves_db import resolve_move
from .megas import check_can_mega, MEGA_DATABASE
from .text_es import get_ability_text_es

DEFAULT_SPECIES_ABILITIES: Dict[str, str] = {
    "charizard": "Blaze",
    "blastoise": "Torrent",
    "venusaur": "Chlorophyll",
    "pikachu": "Static",
    "gengar": "Levitate",
    "gyarados": "Intimidate",
    "salamence": "Intimidate",
    "arcanine": "Intimidate",
    "staraptor": "Intimidate",
    "luxray": "Intimidate",
    "krookodile": "Intimidate",
    "tyranitar": "Sand Stream",
    "hippowdon": "Sand Stream",
    "gigalith": "Sand Stream",
    "pelipper": "Drizzle",
    "politoed": "Drizzle",
    "torkoal": "Drought",
    "ninetales": "Drought",
    "abomasnow": "Snow Warning",
    "scizor": "Technician",
    "breloom": "Technician",
    "blaziken": "Speed Boost",
    "yanmega": "Speed Boost",
    "dragonite": "Multiscale",
    "garchomp": "Rough Skin",
    "ferrothorn": "Iron Barbs",
    "gliscor": "Poison Heal",
    "toxapex": "Regenerator",
    "slowbro": "Regenerator",
    "amoonguss": "Regenerator",
    "alakazam": "Magic Guard",
    "clefable": "Magic Guard",
    "reuniclus": "Magic Guard",
    "golem": "Sturdy",
    "onix": "Sturdy",
    "geodude": "Sturdy",
    "skarmory": "Sturdy",
    "magnezone": "Sturdy",
    "forretress": "Sturdy",
    "donphan": "Sturdy",
    "lucario": "Inner Focus",
    "togekiss": "Serene Grace",
    "jirachi": "Serene Grace",
    "azumarill": "Huge Power",
    "mawile": "Intimidate",
    "machamp": "Guts",
    "conkeldurr": "Guts",
    "heracross": "Guts",
    "ursaring": "Guts",
    "excadrill": "Sand Rush",
    "kingdra": "Swift Swim",
    "kabutops": "Swift Swim",
    "omastar": "Swift Swim",
    "ludicolo": "Swift Swim",
    "snorlax": "Thick Fat",
    "mamoswine": "Thick Fat",
    "lapras": "Water Absorb",
    "vaporeon": "Water Absorb",
    "jolteon": "Volt Absorb",
    "flareon": "Flash Fire",
    "chandelure": "Flash Fire",
    "heatran": "Flash Fire",
    "rotom": "Levitate",
    "rotom-wash": "Levitate",
    "rotom-heat": "Levitate",
    "flygon": "Levitate",
    "hydreigon": "Levitate",
    "latios": "Levitate",
    "latias": "Levitate",
    "weezing": "Levitate",
    "bronzong": "Levitate",
    "espeon": "Magic Bounce",
    "hatterene": "Magic Bounce",
    "sableye": "Prankster",
    "grimmsnarl": "Prankster",
    "whimsicott": "Prankster",
    "talonflame": "Gale Wings",
    "aerodactyl": "Rock Head",
    "aggron": "Rock Head",
    "roserade": "Natural Cure",
    "blissey": "Natural Cure",
    "chansey": "Natural Cure",
    "starmie": "Natural Cure",
    "milotic": "Marvel Scale",
    "spiritomb": "Pressure",
}

DEFAULT_TYPE_ABILITIES: Dict[str, str] = {
    "Fire": "Blaze",
    "Water": "Torrent",
    "Grass": "Overgrow",
    "Electric": "Static",
    "Ice": "Ice Body",
    "Fighting": "Inner Focus",
    "Poison": "Poison Point",
    "Ground": "Sand Veil",
    "Flying": "Keen Eye",
    "Psychic": "Synchronize",
    "Bug": "Swarm",
    "Rock": "Sturdy",
    "Ghost": "Levitate",
    "Dragon": "Inner Focus",
    "Steel": "Sturdy",
    "Dark": "Pressure",
    "Fairy": "Cute Charm",
    "Normal": "Keen Eye",
}

DEFAULT_TYPE_MOVES: Dict[str, List[str]] = {
    "Fire": ["Flamethrower", "Fire Blast", "Will-O-Wisp", "Protect"],
    "Water": ["Scald", "Hydro Pump", "Ice Beam", "Protect"],
    "Grass": ["Giga Drain", "Energy Ball", "Toxic", "Synthesis"],
    "Electric": ["Thunderbolt", "Volt Switch", "Thunder Wave", "Protect"],
    "Psychic": ["Psychic", "Psyshock", "Calm Mind", "Recover"],
    "Dragon": ["Draco Meteor", "Dragon Pulse", "Dragon Dance", "Earthquake"],
    "Ghost": ["Shadow Ball", "Will-O-Wisp", "Shadow Sneak", "Protect"],
    "Dark": ["Dark Pulse", "Knock Off", "Sucker Punch", "Taunt"],
    "Steel": ["Flash Cannon", "Iron Head", "Stealth Rock", "Roost"],
    "Fighting": ["Close Combat", "Drain Punch", "Mach Punch", "Swords Dance"],
    "Ground": ["Earthquake", "Earth Power", "Bulldoze", "Protect"],
    "Rock": ["Stone Edge", "Rock Slide", "Stealth Rock", "Earthquake"],
    "Flying": ["Air Slash", "Brave Bird", "Roost", "Protect"],
    "Ice": ["Ice Beam", "Blizzard", "Ice Shard", "Protect"],
    "Bug": ["Bug Buzz", "U-turn", "X-Scissor", "Roost"],
    "Poison": ["Sludge Bomb", "Poison Jab", "Toxic", "Protect"],
    "Fairy": ["Moonblast", "Dazzling Gleam", "Play Rough", "Protect"],
    "Normal": ["Body Slam", "Quick Attack", "Swords Dance", "Protect"],
}


NATURES_MODIFIERS: Dict[str, tuple[Optional[str], Optional[str]]] = {
    "hardy": (None, None), "docile": (None, None), "serious": (None, None), "bashful": (None, None), "quirky": (None, None),
    "lonely": ("atk", "def"), "brave": ("atk", "spe"), "adamant": ("atk", "spa"), "naughty": ("atk", "spd"),
    "bold": ("def", "atk"), "relaxed": ("def", "spe"), "impish": ("def", "spa"), "lax": ("def", "spd"),
    "timid": ("spe", "atk"), "hasty": ("spe", "def"), "jolly": ("spe", "spa"), "naive": ("spe", "spd"),
    "modest": ("spa", "atk"), "mild": ("spa", "def"), "quiet": ("spa", "spe"), "rash": ("spa", "spd"),
    "calm": ("spd", "atk"), "gentle": ("spd", "def"), "sassy": ("spd", "spe"), "careful": ("spd", "spa"),
}

# Pesos de referencia en kg (Showdown pokedex) para Low Kick, Grass Knot, Heavy Slam, Heat Crash
SPECIES_WEIGHTS_KG: Dict[str, float] = {
    "pikachu": 6.0, "gastly": 0.1, "haunter": 0.1, "gengar": 40.5, "alakazam": 48.0,
    "charizard": 90.5, "blastoise": 85.5, "venusaur": 100.0, "gyarados": 235.0, "lapras": 220.0,
    "snorlax": 460.0, "dragonite": 210.0, "mewtwo": 122.0, "tyranitar": 202.0, "scizor": 118.0,
    "blissey": 46.8, "skarmory": 50.5, "swampert": 81.9, "blaziken": 52.0, "sceptile": 52.2,
    "gardevoir": 48.4, "salamence": 102.6, "metagross": 550.0, "aggron": 360.0, "groudon": 950.0,
    "kyogre": 352.0, "rayquaza": 206.5, "garchomp": 95.0, "lucario": 54.0, "togekiss": 38.0,
    "milotic": 162.0, "roserade": 14.5, "spiritomb": 108.0, "geodude": 20.0, "onix": 210.0,
    "golem": 300.0, "kabutops": 40.5, "omastar": 35.0, "aerodactyl": 59.0, "jolteon": 24.5,
    "excadrill": 40.4, "ferrothorn": 110.0, "gliscor": 42.5, "hippowdon": 300.0, "celesteela": 999.9,
    "cosmoem": 999.9, "kartana": 0.1, "wailord": 398.0, "steelix": 400.0, "dialga": 683.0,
    "palkia": 336.0, "giratina": 750.0, "arceus": 320.0, "mudsdale": 920.0, "copperajah": 650.0,
    "shedinja": 1.2, "rotom": 0.3, "chansey": 34.6, "volcarona": 46.0, "dragapult": 50.0,
    "kingambit": 120.0, "gholdengo": 30.0, "great-tusk": 320.0, "flutter-mane": 4.0,
}


EV_STAT_KEYS = ("hp", "atk", "def", "spa", "spd", "spe")
MAX_EV_PER_STAT = 252
MAX_EV_TOTAL_CAP = 510


def get_ev_cap_for_year(year: Optional[int]) -> int:
    """Devuelve el tope máximo de EVs distribuibles según el año de la subasta."""
    if year is None:
        return MAX_EV_TOTAL_CAP
    y = int(year)
    if y <= 1:
        return 100
    if y == 2:
        return 300
    return MAX_EV_TOTAL_CAP


def normalize_evs(raw_evs: Optional[Dict[str, Any]], max_total: Optional[int] = MAX_EV_TOTAL_CAP) -> Dict[str, int]:
    """
    Normaliza un diccionario de EVs asegurando:
    - Solo claves válidas (hp, atk, def, spa, spd, spe)
    - Cada stat en [0, 252]
    - La suma total no supera max_total (por defecto 510).
    """
    src = raw_evs if isinstance(raw_evs, dict) else {}

    def _read(keys: tuple[str, ...]) -> int:
        for k in keys:
            if k in src and src[k] is not None:
                try:
                    return max(0, min(MAX_EV_PER_STAT, int(src[k])))
                except (TypeError, ValueError):
                    return 0
        return 0

    evs: Dict[str, int] = {
        "hp": _read(("hp",)),
        "atk": _read(("atk", "attack")),
        "def": _read(("def", "def_", "defense")),
        "spa": _read(("spa", "special-attack")),
        "spd": _read(("spd", "special-defense")),
        "spe": _read(("spe", "speed")),
    }

    cap = MAX_EV_TOTAL_CAP if max_total is None else max(0, min(MAX_EV_TOTAL_CAP, int(max_total)))
    total = sum(evs.values())
    if total > cap:
        if cap == 0:
            return {k: 0 for k in EV_STAT_KEYS}
        # Escalar proporcionalmente manteniendo múltiplos de 4 cuando sea posible y ajustando el sobrante
        scale = cap / total
        scaled = {k: min(MAX_EV_PER_STAT, int(evs[k] * scale)) for k in EV_STAT_KEYS}
        overflow = sum(scaled.values()) - cap
        if overflow > 0:
            for k in sorted(EV_STAT_KEYS, key=lambda key: scaled[key], reverse=True):
                take = min(overflow, scaled[k])
                scaled[k] -= take
                overflow -= take
                if overflow <= 0:
                    break
        evs = scaled

    return evs


def get_nature_multiplier(nature: Optional[str], stat_key: str) -> float:
    """Devuelve 1.1, 0.9 o 1.0 según la naturaleza oficial de Pokémon Showdown."""
    if not nature:
        return 1.0
    inc, dec = NATURES_MODIFIERS.get(str(nature).strip().lower(), (None, None))
    if inc == stat_key:
        return 1.1
    if dec == stat_key:
        return 0.9
    return 1.0


def calculate_showdown_stats(
    base_stats: StatBlock,
    level: int = 50,
    nature: str = "Hardy",
    species: str = "",
    ivs: Optional[Dict[str, int]] = None,
    evs: Optional[Dict[str, int]] = None,
) -> StatBlock:
    """
    Fórmula oficial de Pokémon Showdown (Gen 9).
    Por defecto usa 0 IVs y 0 EVs en todas las estadísticas.
    """
    lvl = max(1, min(100, int(level or 50)))
    iv_map = ivs or {}
    ev_map = evs or {}

    def _iv(k: str) -> int:
        return max(0, min(31, int(iv_map.get(k, 0))))

    def _ev(k: str) -> int:
        return max(0, min(252, int(ev_map.get(k, 0))))

    if "shedinja" in str(species or "").lower():
        calc_hp = 1
    else:
        calc_hp = math.floor(((2 * base_stats.hp + _iv("hp") + (_ev("hp") // 4)) * lvl) / 100.0) + lvl + 10

    def _calc_other(base_val: int, stat_key: str) -> int:
        raw = math.floor(((2 * base_val + _iv(stat_key) + (_ev(stat_key) // 4)) * lvl) / 100.0) + 5
        return math.floor(raw * get_nature_multiplier(nature, stat_key))

    return StatBlock(
        hp=calc_hp,
        atk=_calc_other(base_stats.atk, "atk"),
        def_=_calc_other(base_stats.def_, "def"),
        spa=_calc_other(base_stats.spa, "spa"),
        spd=_calc_other(base_stats.spd, "spd"),
        spe=_calc_other(base_stats.spe, "spe"),
    )


def normalize_stats(
    raw_stats: Any,
    level: int = 50,
    nature: str = "Hardy",
    species: str = "",
) -> tuple[StatBlock, int]:
    """
    Normaliza estadísticas base desde PokeAPI (nombres largos como special-attack)
    o formato abreviado (spa, spd).
    Calcula las estadísticas oficiales de Showdown con 0 IVs y 0 EVs.
    Devuelve (StatBlock_calculado, max_hp_calculado).
    """
    if not isinstance(raw_stats, dict):
        base_block = StatBlock(hp=80, atk=80, def_=80, spa=80, spd=80, spe=80)
    else:
        base_block = StatBlock(
            hp=int(raw_stats.get("hp", 80)),
            atk=int(raw_stats.get("attack", raw_stats.get("atk", 80))),
            def_=int(raw_stats.get("defense", raw_stats.get("def", raw_stats.get("def_", 80)))),
            spa=int(raw_stats.get("special-attack", raw_stats.get("spa", 80))),
            spd=int(raw_stats.get("special-defense", raw_stats.get("spd", 80))),
            spe=int(raw_stats.get("speed", raw_stats.get("spe", 80))),
        )

    calc_block = calculate_showdown_stats(
        base_stats=base_block,
        level=level,
        nature=nature,
        species=species,
    )
    return calc_block, calc_block.hp


def adapt_draft_pokemon(
    data: Dict[str, Any],
    override_level: Optional[int] = None,
    max_ev_total: Optional[int] = None,
) -> PokemonState:
    """
    Convierte un Pokémon de la subasta draft en un PokemonState listo para combate PVE/PVP.
    Garantiza que siempre tenga 4 movimientos con poder y stats oficiales de Showdown (0 IV / EVs configurados).
    Si se especifica override_level (ej. 20 en Año 1, 40 en Año 2, 100 en Año 3),
    escala el nivel, HP y estadísticas del Pokémon a ese nivel.
    Si se especifica max_ev_total (ej. 100 en Año 1, 300 en Año 2, 510 en Año 3),
    limita los EVs aplicados a ese máximo.
    """
    raw_name = data.get("name") or data.get("species") or "Pikachu"
    species = str(raw_name).strip()
    slug = species.lower().replace(" ", "-")

    level = int(override_level) if override_level is not None else int(data.get("level", 50))
    nature = str(data.get("nature") or "Hardy").strip() or "Hardy"

    # 1. Normalizar tipos
    raw_types = data.get("types") or [data.get("primary_type", "Normal")]
    if isinstance(raw_types, str):
        types_list = [raw_types]
    elif isinstance(raw_types, list):
        types_list = [t.capitalize() for t in raw_types if t]
    else:
        types_list = ["Normal"]

    if not types_list:
        types_list = ["Normal"]
    primary_type = types_list[0]

    # 2. Normalizar estadísticas base y calcular stats Showdown (0 IVs, 0 EVs)
    raw_base_src = data.get("base_stats") or data.get("stats")
    if isinstance(raw_base_src, dict):
        base_block = StatBlock(
            hp=int(raw_base_src.get("hp", 80)),
            atk=int(raw_base_src.get("attack", raw_base_src.get("atk", 80))),
            def_=int(raw_base_src.get("defense", raw_base_src.get("def", raw_base_src.get("def_", 80)))),
            spa=int(raw_base_src.get("special-attack", raw_base_src.get("spa", 80))),
            spd=int(raw_base_src.get("special-defense", raw_base_src.get("spd", 80))),
            spe=int(raw_base_src.get("speed", raw_base_src.get("spe", 80))),
        )
    else:
        base_block = StatBlock(hp=80, atk=80, def_=80, spa=80, spd=80, spe=80)

    ev_map = normalize_evs(data.get("evs"), max_total=max_ev_total)

    stat_block = calculate_showdown_stats(
        base_stats=base_block,
        level=level,
        nature=nature,
        species=species,
        evs=ev_map,
    )
    max_hp = stat_block.hp
    if override_level is not None or data.get("current_hp") is None:
        current_hp = max_hp
    else:
        raw_cur = int(data.get("current_hp", max_hp))
        raw_max = int(data.get("max_hp", max_hp) or max_hp)
        if raw_max > 0 and raw_cur < raw_max:
            current_hp = max(0, min(max_hp, math.floor(max_hp * (raw_cur / raw_max))))
        else:
            current_hp = max_hp

    # Peso del Pokémon en kg (PokeAPI suele guardarlo en hectogramos en "weight")
    weight_kg = data.get("weight_kg")
    if weight_kg is None:
        if data.get("weight") is not None:
            w_val = float(data.get("weight"))
            weight_kg = round(w_val / 10.0, 2) if w_val > 1000 or isinstance(data.get("weight"), int) else w_val
        else:
            weight_kg = SPECIES_WEIGHTS_KG.get(slug, 50.0)

    # 3. Normalizar Movimientos (selected_moves de la subasta)
    raw_moves = data.get("selected_moves") or data.get("moves") or []
    if not raw_moves:
        raw_moves = DEFAULT_TYPE_MOVES.get(primary_type, DEFAULT_TYPE_MOVES["Normal"])

    resolved_moves: List[MoveState] = []
    for rm in raw_moves[:4]:
        resolved_moves.append(resolve_move(rm, fallback_type=primary_type))

    # Rellenar hasta 4 si tuviera menos
    while len(resolved_moves) < 4:
        defaults = DEFAULT_TYPE_MOVES.get(primary_type, DEFAULT_TYPE_MOVES["Normal"])
        missing_move = defaults[len(resolved_moves) % len(defaults)]
        resolved_moves.append(resolve_move(missing_move, fallback_type=primary_type))

    # 4. Normalizar Ítem y Megaevolución
    item = data.get("item") or data.get("held_item")
    is_mega = bool(data.get("is_mega", False))
    can_mega = bool(data.get("can_mega", False))
    mega_stone = data.get("mega_stone")

    # Detección inteligente de Mega Piedra
    if item and "ite" in str(item).lower():
        mega_stone = str(item)
        can_mega = True

    # 5. Imagen / Sprite oficial
    image_url = data.get("image_url") or data.get("sprite")
    if not image_url:
        clean_slug = slug.replace("mega-", "").replace("-mega", "").replace("-x", "").replace("-y", "")
        image_url = f"https://play.pokemonshowdown.com/sprites/gen5/{clean_slug}.png"

    poke_id = str(data.get("id") or f"{slug}-{data.get('acquisition_year', 1)}")

    resolved_ability = (
        data.get("ability")
        or DEFAULT_SPECIES_ABILITIES.get(slug)
        or DEFAULT_TYPE_ABILITIES.get(primary_type, "Inner Focus")
    )

    possible_abilities: List[Dict[str, Any]] = []
    raw_possible = data.get("possible_abilities")
    if isinstance(raw_possible, list) and raw_possible:
        for idx, entry in enumerate(raw_possible):
            if isinstance(entry, dict) and entry.get("name"):
                ab_name = str(entry["name"])
                slot = int(entry.get("slot") or (idx + 1))
                is_hid = bool(entry.get("is_hidden", slot == 3))
                possible_abilities.append({
                    "name": ab_name,
                    "name_es": entry.get("name_es") or get_ability_text_es(ab_name)["es"],
                    "slot": slot,
                    "is_hidden": is_hid,
                })
    elif isinstance(data.get("abilities"), list) and data.get("abilities"):
        raw_abs = data.get("abilities") or []
        raw_slots = data.get("ability_slots") or []
        for idx, ab_name in enumerate(raw_abs):
            if not ab_name:
                continue
            ab_str = str(ab_name)
            slot = int(raw_slots[idx]) if idx < len(raw_slots) and raw_slots[idx] is not None else (idx + 1)
            is_hid = (slot == 3)
            possible_abilities.append({
                "name": ab_str,
                "name_es": get_ability_text_es(ab_str)["es"],
                "slot": slot,
                "is_hidden": is_hid,
            })
    elif is_mega and mega_stone and str(mega_stone).lower() in MEGA_DATABASE:
        mega_ab = MEGA_DATABASE[str(mega_stone).lower()].get("ability")
        if mega_ab:
            possible_abilities.append({
                "name": mega_ab,
                "name_es": get_ability_text_es(mega_ab)["es"],
                "slot": 1,
                "is_hidden": False,
            })

    return PokemonState(
        id=poke_id,
        species=species,
        types=tuple(types_list),
        level=level,
        current_hp=current_hp,
        max_hp=max_hp,
        stats=stat_block,
        base_stats=base_block,
        evs=ev_map,
        nature=nature,
        weight_kg=float(weight_kg),
        boosts=StatBoosts.from_dict(data.get("boosts")),
        status=data.get("status"),
        item=item,
        ability=resolved_ability,
        possible_abilities=possible_abilities,
        moves=resolved_moves,
        is_fainted=data.get("is_fainted", current_hp <= 0),
        is_mega=is_mega,
        can_mega=can_mega,
        mega_stone=mega_stone,
        image_url=image_url,
    )
