"""
backend/modes/subasta_pokemon/poke_api.py - Integración con PokeAPI y sistema de pistas por subasta
"""

import json
import random
import ssl
import urllib.error
import urllib.parse
import urllib.request
from collections import OrderedDict
from typing import Callable, Dict, List, Any, Optional

POKEAPI_BASE_URL = "https://pokeapi.co/api/v2/pokemon"
MAX_POKE_CACHE = 32
POKE_CACHE: OrderedDict[str, dict] = OrderedDict()
POKEMON_COLOR_CACHE: OrderedDict[str, Optional[str]] = OrderedDict()


class PokemonNotFoundError(LookupError):
    """Indica que PokeAPI respondió que la especie solicitada no existe."""

    def __init__(self, name: str):
        self.pokemon_name = name
        super().__init__(f"Pokémon '{name}' no encontrado en PokeAPI.")


POKEMON_TYPES = [
    "Normal", "Fire", "Water", "Electric", "Grass", "Ice", "Fighting", "Poison",
    "Ground", "Flying", "Psychic", "Bug", "Rock", "Ghost", "Dragon", "Dark",
    "Steel", "Fairy",
]

POKEMON_NATURES = [
    "Hardy", "Lonely", "Brave", "Adamant", "Naughty",
    "Bold", "Docile", "Relaxed", "Impish", "Lax",
    "Timid", "Hasty", "Serious", "Jolly", "Naive",
    "Modest", "Mild", "Quiet", "Bashful", "Rash",
    "Calm", "Gentle", "Sassy", "Careful", "Quirky",
]

TM_MOVES = {
    "MT Earthquake": "Earthquake",
    "MT Ice Beam": "Ice Beam",
    "MT Flamethrower": "Flamethrower",
    "MT Thunderbolt": "Thunderbolt",
    "MT Psychic": "Psychic",
    "MT Shadow Ball": "Shadow Ball",
    "MT Protect": "Protect",
    "MT Substitute": "Substitute",
    "MT Swords Dance": "Swords Dance",
    "MT Calm Mind": "Calm Mind",
    "MT Surf": "Surf",
    "MT Dragon Claw": "Dragon Claw",
    "MT Stone Edge": "Stone Edge",
    "MT U-turn": "U Turn",
    "MT Volt Switch": "Volt Switch",
    "MT Stealth Rock": "Stealth Rock",
    "MT Spikes": "Spikes",
    "MT Toxic": "Toxic",
    "MT Roost": "Roost",
    "MT Iron Head": "Iron Head",
    "MT Close Combat": "Close Combat",
    "MT Dazzling Gleam": "Dazzling Gleam",
    "MT Energy Ball": "Energy Ball",
    "MT Dark Pulse": "Dark Pulse",
    "MT Sludge Bomb": "Sludge Bomb",
    "MT Focus Blast": "Focus Blast",
    "MT Thunder Wave": "Thunder Wave",
    "MT Will-O-Wisp": "Will O Wisp",
    "MT Taunt": "Taunt",
    "MT Trick Room": "Trick Room",
    "MT Giga Drain": "Giga Drain",
    "MT Brick Break": "Brick Break",
    "MT Knock Off": "Knock Off",
    "MT Ice Spinner": "Ice Spinner",
    "MT Fire Punch": "Fire Punch",
    "MT Thunder Punch": "Thunder Punch",
    "MT Ice Punch": "Ice Punch",
}

# Mapeo completo de Pokémon Mega / Primigenios a su especie base y Mega Piedra / Objeto
MEGA_DATA = {
    "venusaur-mega": ("Venusaur", "Venusaurite"),
    "charizard-mega-x": ("Charizard", "Charizardite X"),
    "charizard-mega-y": ("Charizard", "Charizardite Y"),
    "blastoise-mega": ("Blastoise", "Blastoisinite"),
    "beedrill-mega": ("Beedrill", "Beedrillite"),
    "pidgeot-mega": ("Pidgeot", "Pidgeotite"),
    "alakazam-mega": ("Alakazam", "Alakazite"),
    "slowbro-mega": ("Slowbro", "Slowbronite"),
    "gengar-mega": ("Gengar", "Gengarite"),
    "kangaskhan-mega": ("Kangaskhan", "Kangaskhanite"),
    "pinsir-mega": ("Pinsir", "Pinsirite"),
    "gyarados-mega": ("Gyarados", "Gyaradosite"),
    "aerodactyl-mega": ("Aerodactyl", "Aerodactylite"),
    "mewtwo-mega-x": ("Mewtwo", "Mewtwonite X"),
    "mewtwo-mega-y": ("Mewtwo", "Mewtwonite Y"),
    "ampharos-mega": ("Ampharos", "Ampharosite"),
    "steelix-mega": ("Steelix", "Steelixite"),
    "scizor-mega": ("Scizor", "Scizorite"),
    "heracross-mega": ("Heracross", "Heracronite"),
    "houndoom-mega": ("Houndoom", "Houndoominite"),
    "tyranitar-mega": ("Tyranitar", "Tyranitarite"),
    "sceptile-mega": ("Sceptile", "Sceptilite"),
    "blaziken-mega": ("Blaziken", "Blazikenite"),
    "swampert-mega": ("Swampert", "Swampertite"),
    "gardevoir-mega": ("Gardevoir", "Gardevoirite"),
    "sableye-mega": ("Sableye", "Sablenite"),
    "mawile-mega": ("Mawile", "Mawilite"),
    "aggron-mega": ("Aggron", "Aggronite"),
    "medicham-mega": ("Medicham", "Medichamite"),
    "manectric-mega": ("Manectric", "Manectite"),
    "sharpedo-mega": ("Sharpedo", "Sharpedonite"),
    "camerupt-mega": ("Camerupt", "Cameruptite"),
    "altaria-mega": ("Altaria", "Altarianite"),
    "banette-mega": ("Banette", "Banettite"),
    "absol-mega": ("Absol", "Absolite"),
    "glalie-mega": ("Glalie", "Glalitite"),
    "salamence-mega": ("Salamence", "Salamencite"),
    "metagross-mega": ("Metagross", "Metagrossite"),
    "latias-mega": ("Latias", "Latiasite"),
    "latios-mega": ("Latios", "Latiosite"),
    "kyogre-primal": ("Kyogre", "Blue Orb"),
    "groudon-primal": ("Groudon", "Red Orb"),
    "rayquaza-mega": ("Rayquaza", "Life Orb"),
    "lopunny-mega": ("Lopunny", "Lopunnite"),
    "garchomp-mega-z": ("Garchomp", "Garchompite Z"),
    "lucario-mega-z": ("Lucario", "Lucarionite Z"),
    "abomasnow-mega": ("Abomasnow", "Abomasite"),
    "gallade-mega": ("Gallade", "Galladite"),
    "audino-mega": ("Audino", "Audinite"),
    "diancie-mega": ("Diancie", "Diancite"),
    "clefable-mega": ("Clefable", "Clefablite"),
    "victreebel-mega": ("Victreebel", "Victreebelite"),
    "starmie-mega": ("Starmie", "Starmite"),
    "dragonite-mega": ("Dragonite", "Dragoninite"),
    "meganium-mega": ("Meganium", "Meganiumite"),
    "feraligatr-mega": ("Feraligatr", "Feraligatite"),
    "skarmory-mega": ("Skarmory", "Skarmorite"),
    "froslass-mega": ("Froslass", "Froslassite"),
    "emboar-mega": ("Emboar", "Emboarite"),
    "excadrill-mega": ("Excadrill", "Excadrillite"),
    "scolipede-mega": ("Scolipede", "Scolipite"),
    "scrafty-mega": ("Scrafty", "Scraftite"),
    "eelektross-mega": ("Eelektross", "Eelektrossite"),
    "chandelure-mega": ("Chandelure", "Chandelurite"),
    "chesnaught-mega": ("Chesnaught", "Chesnaughtite"),
    "delphox-mega": ("Delphox", "Delphoxite"),
    "greninja-mega": ("Greninja", "Greninjite"),
    "pyroar-mega": ("Pyroar", "Pyroarite"),
    "malamar-mega": ("Malamar", "Malamarite"),
    "barbaracle-mega": ("Barbaracle", "Barbaracite"),
    "dragalge-mega": ("Dragalge", "Dragalgite"),
    "hawlucha-mega": ("Hawlucha", "Hawluchanite"),
    "drampa-mega": ("Drampa", "Drampanite"),
    "falinks-mega": ("Falinks", "Falinksite"),
    "raichu-mega-x": ("Raichu", "Raichunite X"),
    "raichu-mega-y": ("Raichu", "Raichunite Y"),
    "chimecho-mega": ("Chimecho", "Chimechonite"),
    "staraptor-mega": ("Staraptor", "Staraptorite"),
    "golurk-mega": ("Golurk", "Golurkite"),
    "meowstic-mega": ("Meowstic", "Meowsticite"),
    "crabominable-mega": ("Crabominable", "Crabominite"),
    "golisopod-mega": ("Golisopod", "Golisopodite"),
    "scovillain-mega": ("Scovillain", "Scovillainite"),
    "baxcalibur-mega": ("Baxcalibur", "Baxcalibrite"),
}


def normalize_mega_slug(name: str) -> str:
    import re
    slug = re.sub(r'[^a-zA-Z0-9]+', '-', str(name).strip().lower()).strip('-')
    if slug.startswith("mega-"):
        parts = slug.split("-")
        if len(parts) == 2:
            slug = f"{parts[1]}-mega"
        elif len(parts) >= 3:
            slug = f"{parts[1]}-mega-{'-'.join(parts[2:])}"
    elif slug.startswith("primal-"):
        parts = slug.split("-")
        if len(parts) >= 2:
            slug = f"{parts[1]}-primal"
    return slug


def get_mega_info(poke_or_name: Any) -> Optional[Dict[str, Any]]:
    if not poke_or_name:
        return None
    if isinstance(poke_or_name, dict):
        if poke_or_name.get("is_mega") and poke_or_name.get("base_species") and poke_or_name.get("mega_stone"):
            return {
                "is_mega": True,
                "base_name": poke_or_name["base_species"],
                "mega_stone": poke_or_name["mega_stone"]
            }
        name = poke_or_name.get("name", "")
    else:
        name = str(poke_or_name or "")

    slug = normalize_mega_slug(name)
    if slug in MEGA_DATA:
        base_name, stone = MEGA_DATA[slug]
        return {
            "is_mega": True,
            "base_name": base_name,
            "mega_stone": stone
        }

    if "-mega" in slug or "mega-" in slug:
        clean_base = slug.replace("-mega", "").replace("mega-", "").replace("-", " ").title()
        return {
            "is_mega": True,
            "base_name": clean_base,
            "mega_stone": f"{clean_base}ite"
        }

    return None


def get_random_mega_form_choice(name: str) -> str:
    """Resuelve el nombre de la pool a una forma Mega válida de PokeAPI."""
    mega_slug = normalize_mega_slug(name)
    if mega_slug in MEGA_DATA:
        return mega_slug

    base_slug = clean_poke_api_name(name)
    matching_megas = [
        slug
        for slug, (base_name, _) in MEGA_DATA.items()
        if clean_poke_api_name(base_name) == base_slug
    ]
    if matching_megas:
        return random.choice(matching_megas)

    raise ValueError(f"No se encontró una forma Mega para '{name}' en MEGA_DATA.")


def is_mega_pokemon(poke_or_name: Any) -> bool:
    return get_mega_info(poke_or_name) is not None


def find_chain_node(chain_node: Optional[dict], target_slug: str) -> Optional[dict]:
    if not chain_node:
        return None
    sp_name = clean_poke_api_name((chain_node.get("species") or {}).get("name", ""))
    if sp_name == target_slug:
        return chain_node
    for child in chain_node.get("evolves_to", []):
        res = find_chain_node(child, target_slug)
        if res:
            return res
    return None


def get_pokemon_regional_form_options(poke_or_name: Any) -> List[Dict[str, str]]:
    """Devuelve las formas disponibles para un Pokémon (incluyendo la normal y variantes regionales), excluyendo la forma actual."""
    import re
    if isinstance(poke_or_name, dict):
        raw_name = poke_or_name.get("name") or ""
        base_name = poke_or_name.get("base_species") or raw_name
    else:
        raw_name = str(poke_or_name or "")
        base_name = raw_name

    raw_slug = clean_poke_api_name(raw_name)
    base_slug = clean_poke_api_name(base_name)
    current_form_slug = raw_slug or base_slug
    if not current_form_slug:
        return []

    reg_match = re.match(r'^(.*?)-(alola|galar|hisui|paldea|paldean)$', current_form_slug)
    if reg_match:
        species_slug = reg_match.group(1)
    else:
        base_reg_match = re.match(r'^(.*?)-(alola|galar|hisui|paldea|paldean)$', base_slug)
        species_slug = base_reg_match.group(1) if base_reg_match else base_slug

    species_url = f"https://pokeapi.co/api/v2/pokemon-species/{urllib.parse.quote(species_slug)}"

    try:
        req = urllib.request.Request(species_url, headers={"User-Agent": "DraftPrimeApp/1.0"})
        try:
            with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=5) as resp:
                species = json.loads(resp.read().decode())
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise
            pokemon_url = f"{POKEAPI_BASE_URL}/{urllib.parse.quote(current_form_slug)}"
            pokemon_req = urllib.request.Request(pokemon_url, headers={"User-Agent": "DraftPrimeApp/1.0"})
            with urllib.request.urlopen(pokemon_req, context=ssl.create_default_context(), timeout=5) as resp:
                pokemon_data = json.loads(resp.read().decode())
            species_slug = (pokemon_data.get("species") or {}).get("name") or species_slug
            species_url = f"https://pokeapi.co/api/v2/pokemon-species/{urllib.parse.quote(species_slug)}"
            species_req = urllib.request.Request(species_url, headers={"User-Agent": "DraftPrimeApp/1.0"})
            with urllib.request.urlopen(species_req, context=ssl.create_default_context(), timeout=5) as resp:
                species = json.loads(resp.read().decode())

        options: List[Dict[str, str]] = []
        seen = set()
        base_title = species_slug.replace("-", " ").title()

        for variety in species.get("varieties", []):
            variant_name = (variety.get("pokemon", {}) or {}).get("name", "")
            if not variant_name:
                continue

            variant_key = variant_name.lower()
            if variant_key == current_form_slug.lower():
                continue

            if variant_key == species_slug.lower():
                # Forma Normal disponible si actualmente se tiene una forma regional
                if variant_key not in seen:
                    seen.add(variant_key)
                    options.append({
                        "target_name": variant_name,
                        "display_name": f"{base_title} (Normal)",
                        "form_name": "normal",
                        "slug": variant_name,
                    })
                continue

            blocked_tokens = {"totem", "gmax", "cosplay", "starter", "cap", "busted", "gulping", "gorging", "eternamax"}
            variant_tokens = set(variant_key.split("-"))
            if variant_tokens & blocked_tokens:
                continue

            prefix = f"{species_slug.lower()}-"
            if not variant_key.startswith(prefix):
                continue
            suffix = variant_key[len(prefix):]
            valid_regional_suffixes = {
                "alola",
                "galar",
                "hisui",
                "paldea",
                "paldean",
                "paldea-combat-breed",
                "paldea-blaze-breed",
                "paldea-aqua-breed",
            }
            if suffix not in valid_regional_suffixes:
                continue
            form_name = suffix.split("-", 1)[0]

            if variant_key in seen:
                continue
            seen.add(variant_key)
            display_suffix = suffix.replace("-", " ").title()
            options.append({
                "target_name": variant_name,
                "display_name": f"{base_title} {display_suffix}",
                "form_name": form_name,
                "slug": variant_name,
            })
        return options
    except Exception:
        return []


def apply_regional_form(poke: Dict[str, Any], target_name: str) -> bool:
    """Cambia la forma de un Pokémon (regional o normal) conservando datos del jugador."""
    if not poke or not target_name:
        return False

    target_key = clean_poke_api_name(target_name)
    current_key = clean_poke_api_name(poke.get("name") or poke.get("base_species") or "")
    if not target_key or target_key == current_key:
        return False

    level = int(poke.get("level", 20))
    try:
        updated = fetch_pokemon_data(target_key, level_cap=level)
    except Exception:
        return False

    current_item = poke.get("item") or poke.get("held_item")
    current_nature = poke.get("nature")
    current_slot = poke.get("ability_slot", 1)
    is_shiny = bool(poke.get("is_shiny"))
    received_by_trade = bool(poke.get("received_by_trade"))
    is_hidden = bool(poke.get("is_hidden"))
    selected_moves = poke.get("selected_moves", [])
    learned_tm_moves = poke.get("learned_tm_moves", [])

    new_abilities = updated.get("abilities", [])
    new_slots = updated.get("ability_slots", [])
    if current_slot in new_slots:
        slot_idx = new_slots.index(current_slot)
        assigned_ability = new_abilities[slot_idx] if slot_idx < len(new_abilities) else (new_abilities[0] if new_abilities else "Desconocida")
        assigned_slot = current_slot
    else:
        assigned_ability = updated.get("ability") or (new_abilities[0] if new_abilities else "Desconocida")
        assigned_slot = updated.get("ability_slot") or 1

    updated["level"] = level
    updated["is_shiny"] = is_shiny
    if is_shiny and updated.get("shiny_image_url"):
        updated["image_url"] = updated["shiny_image_url"]
    updated["nature"] = current_nature or updated.get("nature", "Hardy")
    updated["ability"] = assigned_ability
    updated["ability_slot"] = assigned_slot
    updated["item"] = current_item
    updated["held_item"] = current_item
    updated["received_by_trade"] = received_by_trade
    updated["is_hidden"] = is_hidden
    updated["learned_tm_moves"] = learned_tm_moves

    new_valid_moves = [m["name"] for m in updated.get("level_up_moves", []) if m.get("level", 0) <= level] + learned_tm_moves
    valid_selected = [m for m in selected_moves if m in new_valid_moves]
    if len(valid_selected) == 4:
        updated["selected_moves"] = valid_selected
    else:
        updated["selected_moves"] = [m["name"] for m in updated.get("level_up_moves", []) if m.get("level", 0) <= level][-4:]

    updated["base_species"] = updated.get("base_species") or updated.get("name") or target_name
    updated["regional_form"] = target_name
    updated["regional_form_options"] = get_pokemon_regional_form_options(updated)
    poke.clear()
    poke.update(updated)
    return True


# Muestras base por Año y Tier para garantizar funcionamiento rápido y offline si la API no responde
SAMPLE_POKEMON_POOLS_BY_YEAR = {
    1: {
        "normal": [
            "bulbasaur", "charmander", "squirtle", "pikachu", "gastly", "abra",
            "ralts", "riolu", "dratini", "larvitar", "gible", "beldum",
            "eevee", "butterfree", "furret", "fearow", "sableye", "mawile",
        ],
    },
    2: {
        "normal": [
            "ivysaur", "charmeleon", "wartortle", "haunter", "kadabra", "dragonair",
            "pupitar", "gabite", "metang", "lapras", "heracross", "skarmory",
            "rotom", "azumarill", "clefable", "nidoking", "slowbro", "scrafty",
        ],
        "mega": [
            "beedrill-mega", "pidgeot-mega", "ampharos-mega", "steelix-mega",
            "houndoom-mega", "sceptile-mega", "aggron-mega", "manectric-mega",
            "sharpedo-mega", "camerupt-mega", "altaria-mega", "banette-mega",
            "absol-mega", "glalie-mega", "abomasnow-mega", "audino-mega",
        ],
    },
    3: {
        "normal": [
            "venusaur", "charizard", "blastoise", "gengar", "alakazam", "gyarados",
            "snorlax", "dragonite", "scizor", "tyranitar", "salamence", "metagross",
            "garchomp", "lucario", "gardevoir", "volcarona", "greninja", "dragapult",
        ],
        "mega": [
            "venusaur-mega", "charizard-mega-x", "charizard-mega-y", "blastoise-mega",
            "alakazam-mega", "slowbro-mega", "gengar-mega", "kangaskhan-mega",
            "pinsir-mega", "gyarados-mega", "aerodactyl-mega", "scizor-mega",
            "heracross-mega", "tyranitar-mega", "blaziken-mega", "swampert-mega",
            "gardevoir-mega", "sableye-mega", "mawile-mega", "medicham-mega",
            "salamence-mega", "metagross-mega", "lopunny-mega", "garchomp-mega",
            "lucario-mega", "gallade-mega",
        ],
        "legendary": [
            "mewtwo", "mew", "lugia", "ho-oh", "kyogre", "groudon", "rayquaza",
            "dialga", "palkia", "giratina", "arceus", "reshiram", "zekrom", "kyurem",
        ],
    },
}

SAMPLE_POKEMON_POOLS = {
    "normal": SAMPLE_POKEMON_POOLS_BY_YEAR[3]["normal"],
    "mega": list(MEGA_DATA),
    "legendary": SAMPLE_POKEMON_POOLS_BY_YEAR[3]["legendary"],
}


def get_local_sample_pool(tier: str = "normal", year: Optional[int] = None) -> List[str]:
    """Devuelve la pool local de respaldo correspondiente al año y tier solicitados."""
    clean_tier = (tier or "normal").strip().lower()
    if year is not None:
        year_map = SAMPLE_POKEMON_POOLS_BY_YEAR.get(int(year), {})
        if clean_tier in year_map:
            return year_map[clean_tier]
        if clean_tier == "mega" and int(year) == 1:
            return SAMPLE_POKEMON_POOLS_BY_YEAR[2]["mega"]
    return SAMPLE_POKEMON_POOLS.get(clean_tier, SAMPLE_POKEMON_POOLS["normal"])

# Mapeo aproximado de regiones por ID nacional de Pokémon
def get_region_by_id(poke_id: int) -> str:
    if 1 <= poke_id <= 151:
        return "Kanto"
    elif 152 <= poke_id <= 251:
        return "Johto"
    elif 252 <= poke_id <= 386:
        return "Hoenn"
    elif 387 <= poke_id <= 493:
        return "Sinnoh"
    elif 494 <= poke_id <= 649:
        return "Unova"
    elif 650 <= poke_id <= 721:
        return "Kalos"
    elif 722 <= poke_id <= 809:
        return "Alola"
    elif 810 <= poke_id <= 905:
        return "Galar"
    elif 906 <= poke_id <= 1025:
        return "Paldea"
    return "Desconocida"


def get_region_for_pokemon(name: str, pokemon_id: int, species_url: str = "") -> str:
    """Devuelve la región de la forma regional o, si no aplica, la de su especie."""
    regional_form_regions = {
        "alola": "Alola",
        "alolan": "Alola",
        "galar": "Galar",
        "galarian": "Galar",
        "hisui": "Hisui",
        "hisuian": "Hisui",
        "paldea": "Paldea",
        "paldean": "Paldea",
    }
    name_parts = clean_poke_api_name(name).split("-")
    for form_name, region in regional_form_regions.items():
        if form_name in name_parts:
            return region

    species_id = pokemon_id
    species_id_part = species_url.rstrip("/").rsplit("/", 1)[-1]
    if species_id_part.isdigit():
        species_id = int(species_id_part)
    return get_region_by_id(species_id)


def get_pokemon_species_color(species_url: str) -> Optional[str]:
    """Obtiene la categoría de color de la especie desde la API de PokeAPI."""
    if not species_url:
        return None
    if species_url in POKEMON_COLOR_CACHE:
        POKEMON_COLOR_CACHE.move_to_end(species_url)
        return POKEMON_COLOR_CACHE[species_url]

    try:
        req = urllib.request.Request(species_url, headers={"User-Agent": "DraftPrimeApp/1.0"})
        with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=5) as resp:
            species_data = json.loads(resp.read().decode())
        color_name = (species_data.get("color") or {}).get("name")
        color = color_name if isinstance(color_name, str) and color_name else None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        print(f"[WARNING] No se pudo cargar el color de la especie desde PokeAPI ({error}).")
        return None

    if len(POKEMON_COLOR_CACHE) >= MAX_POKE_CACHE:
        POKEMON_COLOR_CACHE.popitem(last=False)
    POKEMON_COLOR_CACHE[species_url] = color
    return color


def extract_level_up_moves(moves_data: List[dict]) -> List[dict]:
    """Extrae únicamente los movimientos aprendidos por nivel (level-up)."""
    level_moves = []
    seen = set()

    for m in moves_data:
        move_name = m.get("move", {}).get("name", "").replace("-", " ").title()
        if not move_name:
            continue

        for detail in m.get("version_group_details", []):
            method = detail.get("move_learn_method", {}).get("name")
            level = detail.get("level_learned_at", 1)
            if method == "level-up" and move_name not in seen:
                seen.add(move_name)
                level_moves.append({"name": move_name, "level": level})

    level_moves.sort(key=lambda x: x["level"])
    return level_moves


def extract_tm_moves(moves_data: List[dict]) -> List[str]:
    """Extrae los movimientos que el Pokémon puede aprender mediante MT."""
    tm_moves = []
    seen = set()
    for move_data in moves_data:
        move_name = move_data.get("move", {}).get("name", "").replace("-", " ").title()
        if not move_name or move_name in seen:
            continue
        if any(detail.get("move_learn_method", {}).get("name") == "machine" for detail in move_data.get("version_group_details", [])):
            seen.add(move_name)
            tm_moves.append(move_name)
    return tm_moves


def clean_poke_api_name(name: str) -> str:
    """Limpia caracteres especiales para generar slugs válidos de PokeAPI."""
    s = name.lower().strip()
    s = s.replace("farfetch'd", "farfetchd").replace("sirfetch'd", "sirfetchd")
    s = s.replace("mr. mime", "mr-mime").replace("mime jr.", "mime-jr").replace("mr. rime", "mr-rime")
    s = s.replace("type: null", "type-null").replace("tapu ", "tapu-")
    s = s.replace("é", "e").replace("'", "").replace(" ", "-")
    return s


def get_male_pokemon_slug(name_or_id: str) -> str:
    """Usa la forma por defecto (macho) cuando PokeAPI separa la forma hembra."""
    slug = clean_poke_api_name(name_or_id)
    species_slug = slug.removesuffix("-female").removesuffix("-male")
    gendered_species = {"jellicent", "oinkologne", "meowstic", "indeedee", "frillish", "basculegion", "pyroar"}
    if species_slug in gendered_species:
        return f"{species_slug}-male"
    default_forms = {
        "basculin": "basculin-red-striped",
        "deoxys": "deoxys-normal",
        "enamorus": "enamorus-incarnate",
        "keldeo": "keldeo-ordinary",
        "landorus": "landorus-incarnate",
        "meloetta": "meloetta-aria",
        "mimikyu": "mimikyu-disguised",
        "pumpkaboo": "pumpkaboo-average",
        "shaymin": "shaymin-land",
        "thundurus": "thundurus-incarnate",
        "tornadus": "tornadus-incarnate",
    }
    return default_forms.get(species_slug, species_slug)


def get_pokemon_all_evolution_options(name_or_id: str, max_level: int = 100) -> list:
    """Devuelve todas las opciones de evolución aplicables para el Pokémon, deduplicadas."""
    import re
    options = []
    seen = set()
    try:
        slug = clean_poke_api_name(name_or_id)
        reg_match = re.match(r'^(.*?)-(alola|galar|hisui|paldea|paldean)$', slug)
        if reg_match:
            base_species_slug = reg_match.group(1)
            regional_form = reg_match.group(2)
            if regional_form == "paldean":
                regional_form = "paldea"
        else:
            base_species_slug = slug
            regional_form = None

        species_url = f"https://pokeapi.co/api/v2/pokemon-species/{urllib.parse.quote(base_species_slug)}"
        req = urllib.request.Request(species_url, headers={"User-Agent": "DraftPrimeApp/1.0"})
        try:
            with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=5) as resp:
                species = json.loads(resp.read().decode())
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise

            pokemon_url = f"{POKEAPI_BASE_URL}/{urllib.parse.quote(slug)}"
            pokemon_req = urllib.request.Request(pokemon_url, headers={"User-Agent": "DraftPrimeApp/1.0"})
            with urllib.request.urlopen(pokemon_req, context=ssl.create_default_context(), timeout=5) as resp:
                pokemon_data = json.loads(resp.read().decode())
            base_species_slug = (pokemon_data.get("species") or {}).get("name") or base_species_slug
            if not regional_form and slug.startswith(f"{base_species_slug}-"):
                regional_form = slug[len(base_species_slug) + 1:]
                if regional_form == "paldean":
                    regional_form = "paldea"
            species_url = f"https://pokeapi.co/api/v2/pokemon-species/{urllib.parse.quote(base_species_slug)}"
            species_req = urllib.request.Request(species_url, headers={"User-Agent": "DraftPrimeApp/1.0"})
            with urllib.request.urlopen(species_req, context=ssl.create_default_context(), timeout=5) as resp:
                species = json.loads(resp.read().decode())

        chain_url = species.get("evolution_chain", {}).get("url")
        if not chain_url:
            return options

        chain_req = urllib.request.Request(chain_url, headers={"User-Agent": "DraftPrimeApp/1.0"})
        with urllib.request.urlopen(chain_req, context=ssl.create_default_context(), timeout=5) as chain_resp:
            evo_data = json.loads(chain_resp.read().decode())

        current = find_chain_node(evo_data.get("chain"), base_species_slug)
        if not current:
            return options

        candidates = current.get("evolves_to", [])
        any_candidate_matches_regional = False
        if regional_form:
            for cand in candidates:
                for d in (cand.get("evolution_details") or []):
                    req_name = (d.get("required_pokemon_form") or {}).get("name")
                    if req_name and (regional_form in req_name or slug == req_name):
                        any_candidate_matches_regional = True
                        break

        for candidate in candidates:
            target_name = candidate.get("species", {}).get("name")
            if not target_name:
                continue

            details_list = candidate.get("evolution_details") or [{}]
            cand_has_regional_match = any(
                regional_form and (d.get("required_pokemon_form") or {}).get("name") and (
                    regional_form in (d.get("required_pokemon_form") or {}).get("name") or
                    slug == (d.get("required_pokemon_form") or {}).get("name")
                )
                for d in details_list
            )

            for details in details_list:
                req_form = (details.get("required_pokemon_form") or {}).get("name")
                evolved_form = (details.get("evolved_pokemon_form") or {}).get("name")

                if regional_form:
                    if req_form:
                        if regional_form not in req_form and req_form != slug:
                            continue
                    else:
                        if cand_has_regional_match:
                            continue
                        if any_candidate_matches_regional and not evolved_form:
                            continue
                else:
                    if req_form:
                        continue

                target_slug = evolved_form or target_name
                if regional_form and not evolved_form:
                    regional_target_slug = f"{target_name}-{regional_form}"
                    target_species_url = f"https://pokeapi.co/api/v2/pokemon-species/{urllib.parse.quote(target_name)}"
                    target_species_req = urllib.request.Request(target_species_url, headers={"User-Agent": "DraftPrimeApp/1.0"})
                    try:
                        with urllib.request.urlopen(target_species_req, context=ssl.create_default_context(), timeout=5) as resp:
                            target_species = json.loads(resp.read().decode())
                        varieties = {
                            (variety.get("pokemon") or {}).get("name")
                            for variety in target_species.get("varieties", [])
                        }
                        if regional_target_slug in varieties:
                            target_slug = regional_target_slug
                    except Exception:
                        pass

                trigger = (details.get("trigger") or {}).get("name")
                min_level = details.get("min_level")
                item = details.get("item") or details.get("held_item") or {}
                item_name = item.get("name") if item else None
                is_trade = (trigger == "trade") or bool(details.get("trade_species"))
                is_friendship = bool(details.get("min_happiness") or details.get("min_affection"))

                formatted_item = item_name.replace("-", " ").title() if item_name else None

                opt_key = (
                    target_slug.lower(),
                    (formatted_item or "").lower(),
                    bool(is_trade),
                    bool(is_friendship),
                    min_level if min_level is not None else 0,
                )
                if opt_key not in seen:
                    seen.add(opt_key)
                    options.append({
                        "target": target_slug,
                        "level": int(min_level) if min_level is not None else None,
                        "item": formatted_item,
                        "trade": is_trade,
                        "friendship": is_friendship,
                    })

        return options
    except Exception:
        return options


def get_pokemon_evolution_details(name_or_id: str, max_level: int = 40) -> Optional[dict]:
    """Devuelve objetivo y condiciones de la primera evolución aplicable."""
    options = get_pokemon_all_evolution_options(name_or_id, max_level)
    return options[0] if options else None


def get_pokemon_evolution_target(name_or_id: str, max_level: int = 40) -> Optional[str]:
    details = get_pokemon_evolution_details(name_or_id, max_level)
    return details.get("target") if details else None


def get_pokemon_next_evolution_level(name_or_id: str) -> Optional[int]:
    """Devuelve el nivel mínimo de la siguiente evolución por level-up del Pokémon."""
    options = get_pokemon_all_evolution_options(name_or_id, max_level=100)
    for opt in options:
        if opt.get("level") is not None:
            return opt.get("level")
    return None


def fetch_pokemon_data(name_or_id: str, level_cap: int = 20) -> dict:
    """Consulta datos de Pokémon desde PokeAPI con fallback en caso de error/offline."""
    original_slug = clean_poke_api_name(name_or_id)
    api_slug = get_male_pokemon_slug(name_or_id)
    if api_slug != original_slug:
        canonical_name = original_slug.replace("-", " ").title()
    else:
        canonical_name = str(name_or_id).capitalize()
    cache_key = f"{api_slug}_{level_cap}"
    if cache_key in POKE_CACHE:
        POKE_CACHE.move_to_end(cache_key)
        return POKE_CACHE[cache_key].copy()

    url = f"{POKEAPI_BASE_URL}/{urllib.parse.quote(api_slug)}"
    try:
        ctx = ssl.create_default_context()
        req = urllib.request.Request(url, headers={"User-Agent": "DraftPrimeApp/1.0"})
        with urllib.request.urlopen(req, context=ctx, timeout=5) as resp:
            data = json.loads(resp.read().decode())
            poke_id = data.get("id", 1)
            name = canonical_name
            types = [t["type"]["name"].capitalize() for t in data.get("types", [])]
            ability_entries = data.get("abilities", [])
            abilities = [a["ability"]["name"].replace("-", " ").capitalize() for a in ability_entries]
            ability_slots = [a.get("slot") for a in ability_entries]
            stats = {s["stat"]["name"]: s["base_stat"] for s in data.get("stats", [])}

            # Asignar HABILIDAD FIJA aleatoria entre sus habilidades disponibles
            assigned_index = random.randrange(len(ability_entries)) if ability_entries else None
            assigned_ability = abilities[assigned_index] if assigned_index is not None else "Desconocida"
            ability_slot = ability_entries[assigned_index].get("slot") if assigned_index is not None else None
            assigned_nature = random.choice(POKEMON_NATURES)

            highest_stat_name = max(stats, key=stats.get) if stats else "hp"
            highest_stat_val = stats.get(highest_stat_name, 50)

            sprites = data.get("sprites", {})
            other_sprites = sprites.get("other", {})
            image_url = (
                other_sprites.get("official-artwork", {}).get("front_default")
                or other_sprites.get("dream_world", {}).get("front_default")
                or sprites.get("front_default")
                or ""
            )
            shiny_image_url = (
                other_sprites.get("official-artwork", {}).get("front_shiny")
                or sprites.get("front_shiny")
                or ""
            )

            level_up_moves = extract_level_up_moves(data.get("moves", []))
            tm_moves = extract_tm_moves(data.get("moves", []))
            if not level_up_moves:
                level_up_moves = [
                    {"name": "Tackle", "level": 1},
                    {"name": "Quick Attack", "level": 5},
                    {"name": "Thunderbolt", "level": 15},
                    {"name": "Iron Tail", "level": 20}
                ]

            evolution_options = get_pokemon_all_evolution_options(name, max_level=100)
            evolution_details = evolution_options[0] if evolution_options else None
            next_evolution = evolution_details.get("target") if evolution_details else None
            next_evolution_level = evolution_details.get("level") if evolution_details else None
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
            mega_info = get_mega_info(name_or_id) or get_mega_info(name)
            is_mega = bool(mega_info)
            base_species = mega_info["base_name"] if mega_info else name
            mega_stone = mega_info["mega_stone"] if mega_info else None
            if mega_info:
                base_pokemon = fetch_pokemon_data(base_species, level_cap)
                level_up_moves = base_pokemon["level_up_moves"]
                tm_moves = base_pokemon["tm_moves"]
                selected_moves = base_pokemon["selected_moves"]

            res = {
                "id": poke_id,
                "name": name,
                "region": get_region_for_pokemon(
                    api_slug,
                    poke_id,
                    (data.get("species") or {}).get("url", ""),
                ),
                "color": get_pokemon_species_color((data.get("species") or {}).get("url", "")),
                "types": types,
                "primary_type": types[0] if types else "Normal",
                "abilities": abilities,
                "ability_slots": ability_slots,
                "ability": assigned_ability,  # Habilidad Fija asignada en subasta
                "ability_slot": ability_slot,
                "nature": assigned_nature,
                "stats": stats,
                "highest_stat": f"{highest_stat_name.upper()} ({highest_stat_val})",
                "image_url": image_url,
                "shiny_image_url": shiny_image_url,
                "level": level_cap,
                "level_up_moves": level_up_moves,
                "tm_moves": tm_moves,
                "selected_moves": selected_moves if is_mega else [
                    m["name"] for m in level_up_moves if m["level"] <= level_cap
                ][-4:],
                "can_evolve": bool(next_evolution) if not is_mega else False,
                "evolution_target": next_evolution if not is_mega else None,
                "next_evolution_level": next_evolution_level if not is_mega else None,
                "evolution_item": evolution_details.get("item") if (evolution_details and not is_mega) else None,
                "evolution_trade": bool(evolution_details and evolution_details.get("trade")) if not is_mega else False,
                "evolution_options": formatted_options if not is_mega else [],
                "is_mega": is_mega,
                "base_species": base_species,
                "mega_stone": mega_stone,
                "item": None,
                "held_item": None,
            }
            if len(POKE_CACHE) >= MAX_POKE_CACHE:
                POKE_CACHE.popitem(last=False)
            POKE_CACHE[cache_key] = res
            return res.copy()
    except Exception as e:
        if isinstance(e, urllib.error.HTTPError) and e.code == 404:
            mega_info = get_mega_info(name_or_id)
            if not mega_info:
                raise PokemonNotFoundError(str(name_or_id)) from e

            base_pokemon = fetch_pokemon_data(mega_info["base_name"], level_cap)
            mega_name = " ".join(
                part.capitalize() for part in normalize_mega_slug(name_or_id).split("-")
            )
            base_pokemon.update({
                "name": mega_name,
                "is_mega": True,
                "base_species": mega_info["base_name"],
                "mega_stone": mega_info["mega_stone"],
                "can_evolve": False,
                "evolution_target": None,
                "next_evolution_level": None,
                "evolution_item": None,
                "evolution_trade": False,
                "evolution_options": [],
            })
            if len(POKE_CACHE) >= MAX_POKE_CACHE:
                POKE_CACHE.popitem(last=False)
            POKE_CACHE[cache_key] = base_pokemon
            return base_pokemon.copy()
        print(f"[WARNING] No se pudo cargar '{name_or_id}' ({api_slug}) desde PokeAPI ({e}). Usando fallback local.")
        # Fallback local
        name_clean = canonical_name
        mega_info = get_mega_info(name_or_id) or get_mega_info(name_clean)
        is_mega = bool(mega_info)
        base_species = mega_info["base_name"] if mega_info else name_clean
        mega_stone = mega_info["mega_stone"] if mega_info else None
        if mega_info:
            base_pokemon = fetch_pokemon_data(base_species, level_cap)
            default_moves = base_pokemon["level_up_moves"]
            tm_moves = base_pokemon["tm_moves"]
            selected_moves = base_pokemon["selected_moves"]

        else:
            default_moves = [
                {"name": "Tackle", "level": 1},
                {"name": "Quick Attack", "level": 5},
                {"name": "Bite", "level": 12},
                {"name": "Body Slam", "level": 20},
                {"name": "Hyper Beam", "level": 40}
            ]
        evolution_options = get_pokemon_all_evolution_options(name_clean, max_level=100)
        evolution_details = evolution_options[0] if evolution_options else None
        next_evolution = evolution_details.get("target") if evolution_details else None
        next_evolution_level = evolution_details.get("level") if evolution_details else None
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
        fallback_abilities = ["Overgrow", "Chlorophyll"]
        fallback_ability_index = random.randrange(len(fallback_abilities))
        res = {
            "id": random.randint(1, 151),
            "name": name_clean,
            "region": "Kanto",
            "color": None,
            "types": ["Normal"],
            "primary_type": "Normal",
            "abilities": fallback_abilities,
            "ability": fallback_abilities[fallback_ability_index],
            "ability_slots": [1, 3],
            "ability_slot": [1, 3][fallback_ability_index],
            "nature": random.choice(POKEMON_NATURES),
            "stats": {"hp": 60, "attack": 75, "defense": 70, "speed": 80},
            "highest_stat": "ATTACK (75)",
            "image_url": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/25.png",
            "shiny_image_url": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/shiny/25.png",
            "level": level_cap,
            "level_up_moves": default_moves,
            "tm_moves": tm_moves if is_mega else [],
            "selected_moves": selected_moves if is_mega else [
                m["name"] for m in default_moves if m["level"] <= level_cap
            ][-4:],
            "can_evolve": bool(next_evolution) if not is_mega else False,
            "evolution_target": next_evolution if not is_mega else None,
            "next_evolution_level": next_evolution_level if not is_mega else None,
            "evolution_item": evolution_details.get("item") if (evolution_details and not is_mega) else None,
            "evolution_trade": bool(evolution_details and evolution_details.get("trade")) if not is_mega else False,
            "evolution_options": formatted_options if not is_mega else [],
            "is_mega": is_mega,
            "base_species": base_species,
            "mega_stone": mega_stone,
            "item": None,
            "held_item": None,
        }
        if len(POKE_CACHE) >= MAX_POKE_CACHE:
            POKE_CACHE.popitem(last=False)
        POKE_CACHE[cache_key] = res
        return res.copy()


def get_random_pokemon_form_choice(base_name: str) -> str:
    """Elige entre la forma normal y sus variantes regionales con probabilidad igual entre todas las opciones."""
    variants = get_pokemon_regional_form_options(base_name)
    if not variants:
        return str(base_name)

    options = [str(base_name)]
    options.extend(option["target_name"] for option in variants)
    return random.choice(options)


def normalize_pool_exclusion_key(poke_or_name: Any, tier: Optional[str] = None) -> str:
    """Normaliza un Pokémon o nombre de pool a una clave estable para evitar repetidos en subasta."""
    import re
    clean_tier = (tier or "").strip().lower()
    if isinstance(poke_or_name, dict):
        is_mega = bool(poke_or_name.get("is_mega")) or clean_tier == "mega"
        raw_name = str(poke_or_name.get("name") or poke_or_name.get("base_species") or "")
    else:
        raw_name = str(poke_or_name or "")
        is_mega = clean_tier == "mega" or is_mega_pokemon(raw_name)

    if not raw_name:
        return ""

    if is_mega:
        return normalize_mega_slug(raw_name)

    slug = clean_poke_api_name(raw_name)
    slug = re.sub(
        r"-(alola|galar|hisui|paldea|paldean|paldea-combat-breed|paldea-blaze-breed|paldea-aqua-breed)$",
        "",
        slug,
    )
    return slug


def get_random_pokemon_from_tier(
    tier: str = "normal",
    year: Optional[int] = None,
    level_cap: int = 20,
    on_pokemon_not_found: Optional[Callable[[dict], None]] = None,
    excluded_names: Optional[Any] = None,
) -> dict:
    """Elige desde una pool y retira de la DB las especies que PokeAPI devuelve como inexistentes."""
    from backend import database
    unavailable_names = set()
    excluded_keys = {
        normalize_pool_exclusion_key(item, tier=tier)
        for item in (excluded_names or [])
        if item
    }
    excluded_keys.discard("")

    while True:
        if not unavailable_names and not excluded_keys:
            chosen_base_name = database.get_random_pokemon_from_db(
                year=year, auction_type=tier
            )
            selected_from_database = bool(chosen_base_name)
        else:
            raw_database_pool = database.get_pokemon_pools_from_db(year=year, auction_type=tier)
            database_pool = [
                name
                for name in raw_database_pool
                if name.casefold() not in unavailable_names
                and normalize_pool_exclusion_key(name, tier=tier) not in excluded_keys
            ]
            # Si ya salieron todos los Pokémon de esta pool en la partida, permitir reusar los válidos
            if not database_pool and raw_database_pool and excluded_keys:
                print(
                    f"[WARNING] Todos los Pokémon de la pool '{tier}' (Año {year}) ya salieron en esta partida. "
                    "Rehabilitando la pool para evitar bloqueo."
                )
                database_pool = [
                    name
                    for name in raw_database_pool
                    if name.casefold() not in unavailable_names
                ]

            if database_pool:
                available_pool = database_pool
                selected_from_database = True
            else:
                selected_from_database = False
                raw_local_pool = get_local_sample_pool(tier, year)
                available_pool = [
                    name
                    for name in raw_local_pool
                    if name.casefold() not in unavailable_names
                    and normalize_pool_exclusion_key(name, tier=tier) not in excluded_keys
                ]
                if not available_pool and raw_local_pool and excluded_keys:
                    available_pool = [
                        name
                        for name in raw_local_pool
                        if name.casefold() not in unavailable_names
                    ]
            if not available_pool:
                raise RuntimeError(
                    f"No quedan Pokémon disponibles para la pool '{tier}' del año {year}."
                )
            chosen_base_name = random.choice(available_pool)

        if not chosen_base_name:
            selected_from_database = False
            print(f"[INFO] [LOCAL] Usando pool estático por defecto (Año {year}, Tipo '{tier}').")
            local_pool = get_local_sample_pool(tier, year)
            available_pool = [
                name
                for name in local_pool
                if name.casefold() not in unavailable_names
                and normalize_pool_exclusion_key(name, tier=tier) not in excluded_keys
            ]
            if not available_pool and local_pool and excluded_keys:
                available_pool = [
                    name for name in local_pool if name.casefold() not in unavailable_names
                ]
            if not available_pool:
                raise RuntimeError(
                    f"No quedan Pokémon disponibles para la pool local '{tier}' del año {year}."
                )
            chosen_base_name = random.choice(available_pool)

        chosen_name = (
            get_random_mega_form_choice(chosen_base_name)
            if tier.lower() == "mega"
            else get_random_pokemon_form_choice(chosen_base_name)
        )
        try:
            pokemon = fetch_pokemon_data(chosen_name, level_cap=level_cap)
        except PokemonNotFoundError:
            unavailable_names.add(chosen_base_name.casefold())
            database_removed = database.remove_pokemon_from_db(
                chosen_base_name, year=year, auction_type=tier
            )
            print(
                f"[WARNING] PokeAPI no encontró '{chosen_name}'. "
                f"Eliminado de la base de datos: {'sí' if database_removed else 'no'}."
            )
            if on_pokemon_not_found:
                on_pokemon_not_found({
                    "pokemon_name": chosen_base_name,
                    "api_name": chosen_name,
                    "year": year,
                    "pool": tier,
                    "database_removed": database_removed,
                })
            continue

        if selected_from_database:
            print(f"[OK] [DATABASE] Pokémon aleatorio obtenido desde Supabase (Año {year}, Tipo '{tier}').")
        return pokemon



def get_auction_hints(poke_data: dict, current_bid: int, thresholds: dict) -> dict:
    """
    Retorna un diccionario de pistas acumulativas en función de la puja actual y los umbrales configurados:
      - primary_type: Tipo primario
      - secondary_type: Segundo tipo (o "No tiene")
      - ability: Habilidad asignada
      - nature: Naturaleza asignada
    """
    hints = {}
    types = poke_data.get("types", [])
    primary = poke_data.get("primary_type") or (types[0] if types else "Normal")
    secondary = types[1] if len(types) > 1 else "No tiene"
    ability = poke_data.get("ability", "Desconocida")
    nature = poke_data.get("nature", "Hardy")

    if current_bid >= thresholds.get("primary_type", 0):
        hints["primary_type"] = primary

    if current_bid >= thresholds.get("secondary_type", float("inf")):
        hints["secondary_type"] = secondary

    if current_bid >= thresholds.get("ability", float("inf")):
        hints["ability"] = ability

    if current_bid >= thresholds.get("nature", float("inf")):
        hints["nature"] = nature

    return hints


def get_hints_for_multiplier(poke_data: dict, multiplier: float) -> dict:
    """
    Retorna un diccionario de pistas acumulativas en función del multiplicador del precio inicial:
      - 1.0x: Tipo primario
      - 1.5x: Segundo tipo (o "No tiene")
      - 2.0x: Habilidad asignada
      - 2.5x: Naturaleza asignada
    """
    hints = {}
    types = poke_data.get("types", [])
    primary = poke_data.get("primary_type") or (types[0] if types else "Normal")
    secondary = types[1] if len(types) > 1 else "No tiene"
    ability = poke_data.get("ability", "Desconocida")
    nature = poke_data.get("nature", "Hardy")

    if multiplier >= 1.0:
        hints["primary_type"] = primary

    if multiplier >= 1.5:
        hints["secondary_type"] = secondary

    if multiplier >= 2.0:
        hints["ability"] = ability

    if multiplier >= 2.5:
        hints["nature"] = nature

    return hints
