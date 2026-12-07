"""
backend/modes/cube_draft_yugioh/thematic_packs.py

Definición y resolución de sobres temáticos asociados a cada Cube.
Consulta primero Supabase (tablas `cube_packs` y `cube_pack_cards`) y utiliza
definiciones embebidas de respaldo (como el Edison Cube) si las tablas aún no
fueron migradas o pobladas.
"""

from typing import Callable, Dict, List, Optional
import backend.database as database
from backend.modes.cube_draft_yugioh.card_api import build_card_from_name


EDISON_THEMATIC_PACKS: List[dict] = [
    {
        "id": "edison-furia-salvaje",
        "slug": "furia-salvaje",
        "name": "Furia Salvaje",
        "description": "Sables-X + Bestias Gladiador: enjambre de Bestias/Guerreros-Bestia, Rescue Cat y control en Battle Phase.",
        "cover_card": "Gladiator Beast Gyzarus",
        "accent_color": "#d97706",
        "sort_order": 1,
        "cards": [
            "X-Saber Airbellum", "X-Saber Pashuul", "X-Saber Urbellum", "X-Saber Wayne",
            "XX-Saber Boggart Knight", "XX-Saber Darksoul", "XX-Saber Emmersblade",
            "XX-Saber Faultroll", "XX-Saber Fulhelmknight", "XX-Saber Gottoms",
            "XX-Saber Hyunlei", "XX-Saber Ragigura",
            "Gladiator Beast Bestiari", "Gladiator Beast Essedarii", "Gladiator Beast Gyzarus",
            "Gladiator Beast Heraklinos", "Gladiator Beast Hoplomus", "Gladiator Beast Laquari",
            "Gladiator Beast Murmillo", "Gladiator Beast Samnite", "Gladiator Beast Secutor",
            "Gladiator Beast War Chariot", "Gladiator Proving Ground", "Test Tiger",
            "Rescue Cat", "Super-Nimble Mega Hamster", "Giant Rat", "Ape Fighter",
            "Des Koala", "Manticore of Darkness", "Waboku", "Elemental HERO Prisma",
            "Koa'ki Meiru Bergzak", "The Warrior Returning Alive", "Reinforcement of the Army",
            "Goyo Guardian", "Book of Moon", "Shrink",
        ],
    },
    {
        "id": "edison-marea-heroica",
        "slug": "marea-heroica",
        "name": "Marea Heroica",
        "description": "HÉROES + Agua/Diva + Ninjas: combos de Diva HERO hacia Absolute Zero, Miracle Fusion y búsqueda de Guerreros.",
        "cover_card": "Elemental HERO Absolute Zero",
        "accent_color": "#0284c7",
        "sort_order": 2,
        "cards": [
            "Elemental HERO Absolute Zero", "Elemental HERO Escuridao", "Elemental HERO Gaia",
            "Elemental HERO Great Tornado", "Elemental HERO Ice Edge", "Elemental HERO Neos Alius",
            "Elemental HERO Ocean", "Elemental HERO Prisma", "Elemental HERO Stratos",
            "Elemental HERO Wildheart", "Destiny HERO - Dasher", "Destiny HERO - Diamond Dude",
            "Destiny HERO - Malicious", "Destiny HERO - Plasma", "Evil HERO Infernal Prodigy",
            "Miracle Fusion", "Future Fusion", "Skyscraper", "Skyscraper 2 - Hero City",
            "Deep Sea Diva", "Spined Gillman", "Mermaid Archer", "Abyss Soldier",
            "Mother Grizzly", "Snowman Eater", "Treeborn Frog", "Sinister Serpent",
            "Brionac, Dragon of the Ice Barrier", "Genex Undine",
            "Ninja Grandmaster Hanzo", "Ninja Grandmaster Sasuke", "Masked Ninja Ebisu",
            "Upstart Golden Ninja", "Strike Ninja", "Ninjitsu Art of Transformation",
            "Ninjitsu Art of Super-Transformation",
            "Reinforcement of the Army", "The Warrior Returning Alive", "Exiled Force",
            "D.D. Warrior Lady", "Neo-Spacian Grand Mole", "White Night Dragon",
        ],
    },
    {
        "id": "edison-sombra-ultratumba",
        "slug": "sombra-ultratumba",
        "name": "Sombra & Ultratumba",
        "description": "Alas Negras + Zombis: motores de OSCURIDAD, cementerio explosivo y Synchros de tempo.",
        "cover_card": "Blackwing Armor Master",
        "accent_color": "#7c3aed",
        "sort_order": 3,
        "cards": [
            "Black Whirlwind", "Blackwing - Blizzard the Far North", "Blackwing - Bora the Spear",
            "Blackwing - Elphin the Raven", "Blackwing - Gale the Whirlwind",
            "Blackwing - Kalut the Moon Shadow", "Blackwing - Kris the Crack of Dawn",
            "Blackwing - Shura the Blue Flame", "Blackwing - Silverwind the Ascendant",
            "Blackwing - Sirocco the Dawn", "Blackwing - Vayu the Emblem of Honor",
            "Blackwing - Zephyros the Elite", "Blackwing Armed Wing", "Blackwing Armor Master",
            "Icarus Attack", "Dark Simorgh", "Mist Valley Falcon", "Mist Valley Soldier",
            "Book of Life", "Doomkaiser Dragon", "Goblin Zombie", "Il Blud",
            "Malevolent Mech - Goku En", "Paladin of the Cursed Dragon", "Plaguespreader Zombie",
            "Pyramid Turtle", "Red-Eyes Zombie Dragon", "Revived King Ha Des", "Ryu Kokki",
            "Vampire Lord", "Zombie Master", "Zombie World",
            "Allure of Darkness", "Armageddon Knight", "Dark Armed Dragon", "Dark End Dragon",
            "Dark Grepher", "Dark Nephthys", "Mystic Tomato", "Foolish Burial",
            "Phantom of Chaos", "The Dark Creator", "Sangan", "Witch of the Black Forest",
            "Sphere of Chaos", "Doomcaliber Knight",
        ],
    },
    {
        "id": "edison-juicio-del-caos",
        "slug": "juicio-del-caos",
        "name": "Juicio del Caos",
        "description": "Luminosos + Monarcas + Caos: milleo, invocación por tributo y payoffs de Luz/Oscuridad.",
        "cover_card": "Judgment Dragon",
        "accent_color": "#eab308",
        "sort_order": 4,
        "cards": [
            "Celestia, Lightsworn Angel", "Charge of the Light Brigade", "Ehren, Lightsworn Monk",
            "Jain, Lightsworn Paladin", "Judgment Dragon", "Lumina, Lightsworn Summoner",
            "Lyla, Lightsworn Sorceress", "Raiden, Hand of the Lightsworn", "Ryko, Lightsworn Hunter",
            "Solar Recharge", "Wulf, Lightsworn Beast", "Honest", "Necro Gardna",
            "Chaos Sorcerer", "Dimensional Alchemist", "Shining Angel", "Soul of Purity and Light",
            "D.D. Warrior Lady", "D.D. Crow", "D.D.R. - Different Dimension Reincarnation",
            "Bazoo the Soul-Eater", "Soul Release", "Thunder King Rai-Oh", "Fossil Dyna Pachycephalo",
            "Caius the Shadow Monarch", "Raiza the Storm Monarch", "Mobius the Frost Monarch",
            "Thestalos the Firestorm Monarch", "Granmarg the Rock Monarch", "Kuraz the Light Monarch",
            "Battle Fader", "Tragoedia", "Treeborn Frog", "Dark Dust Spirit",
            "Mausoleum of the Emperor", "Prime Material Dragon", "Scapegoat", "Enemy Controller",
            "Brain Control", "Card Trooper", "Magical Merchant", "Monster Reincarnation",
            "Ancient Sacred Wyvern", "Avenging Knight Parshath", "Evilswarm Mandragora",
        ],
    },
    {
        "id": "edison-forja-de-sincronia",
        "slug": "forja-de-sincronia",
        "name": "Forja de Sincronía",
        "description": "Plantas/Quickdraw + Fuego (Flamvell & Volcánicos): motores Synchro, Rekindling y descarte de valor.",
        "cover_card": "Black Rose Dragon",
        "accent_color": "#dc2626",
        "sort_order": 5,
        "cards": [
            "Dandylion", "Lonefire Blossom", "Tytannial, Princess of Camellias", "Spore",
            "Botanical Girl", "Botanical Lion", "Cactus Bouncer", "Cherry Inmato",
            "Gigaplant", "Koa'ki Meiru Gravirose", "Miracle Fertilizer", "Super Solar Nutrient",
            "Black Garden", "Naturia Cherries", "Naturia Cosmobeet", "Black Rose Dragon",
            "Debris Dragon", "Quickdraw Synchron", "Junk Synchron", "Unknown Synchron",
            "Tuning", "Drill Warrior", "Junk Archer", "Junk Warrior", "Nitro Warrior",
            "Crane Crane", "Card Trooper", "Eccentric Boy", "Pilica, Descendant of Gusto",
            "Flying Kamakiri #1", "Ancient Forest", "Ancient Fairy Dragon",
            "Flamvell Archer", "Flamvell Baby", "Flamvell Firedog", "Flamvell Magician",
            "Flamvell Poun", "Flamvell Uruquizas", "Rekindling",
            "Blaze Accelerator", "Volcanic Queen", "Volcanic Rocket", "Volcanic Shell",
            "UFO Turtle", "Lava Golem", "Sacred Phoenix of Nephthys", "Hand of Nephthys",
            "Pot of Avarice", "Limit Reverse",
        ],
    },
    {
        "id": "edison-circuito-psiquico",
        "slug": "circuito-psiquico",
        "name": "Circuito Psíquico",
        "description": "Psíquicos + Máquinas/Genex: Emergency Teleport, Machina Fortress, Black Salvo y Synchros tech.",
        "cover_card": "Machina Fortress",
        "accent_color": "#0d9488",
        "sort_order": 6,
        "cards": [
            "Emergency Teleport", "Esper Girl", "Doctor Cranium", "Destructotron",
            "Hushed Psychic Cleric", "Hyper Psychic Blaster", "Krebons", "Magical Android",
            "Mind Master", "Overdrive Teleporter", "Psychic Commander", "Psychic Jumper",
            "Psychic Lifetrancer", "Psychic Nightmare", "Psychic Overload", "Psychic Snail",
            "Psychokinesis", "Serene Psychic Witch", "Silent Psychic Wizard",
            "Telekinetic Power Well", "Thought Ruler Archfiend", "HTS Psyhemuth",
            "Machina Fortress", "Machina Gearframe", "Machina Peacekeeper",
            "Cyber Dragon", "Cyber Eltanin", "Cyber Valley", "Chimeratech Fortress Dragon",
            "Black Salvo", "Dekoichi the Battlechanted Locomotive", "Blowback Dragon",
            "Jinzo", "Ancient Gear Beast", "Limiter Removal", "Koa'ki Meiru Powerhand",
            'Karakuri Ninja mdl 339 "Sazank"', "Power Tool Dragon",
            "Genex Ally Birdman", "Genex Ally Crusher", "Genex Ally Duradark",
            "Genex Controller", "Genex Neutron", "Genex Undine", "Gigantes",
        ],
    },
    {
        "id": "edison-arcano-invasion",
        "slug": "arcano-invasion",
        "name": "Arcano & Invasión",
        "description": "Magos/Cuidadores de Tumbas + Alienígenas/Reptiles: control de campo, contadores y trampas clave.",
        "cover_card": "Cosmic Fortress Gol'gar",
        "accent_color": "#059669",
        "sort_order": 7,
        "cards": [
            "Gravekeeper's Assailant", "Gravekeeper's Commandant", "Gravekeeper's Descendant",
            "Gravekeeper's Guard", "Gravekeeper's Recruiter", "Gravekeeper's Spy", "Necrovalley",
            "Apprentice Magician", "Arcanite Magician", "Breaker the Magical Warrior",
            "Chaos Command Magician", "Crystal Seer", "Dark Magician of Chaos", "Dark Renewal",
            "Kycoo the Ghost Destroyer", "Magic Gate of Miracles", "Magical Dimension",
            "Magical Exemplar", "Magician of Faith", "Magician's Circle", "Night's End Sorcerer",
            "Old Vindictive Magician", "Summoner Monk", "Tempest Magician", "Tsukuyomi",
            "Wonder Wand", "Mask of Darkness", "Night Assailant", "Terraforming",
            '"A" Cell Recombination Device', "Alien Ammonite", "Alien Brain", "Alien Dog",
            "Alien Grey", "Alien Overlord", "Alien Shocktrooper", "Alien Stealthbuster",
            "Alien Telepath", "Alien Warrior", "Code A Ancient Ruins", "Cosmic Fortress Gol'gar",
            "Planet Pollutant Virus", "Damage = Reptile", "Evil Dragon Ananta", "Gale Lizard",
            "Offering to the Snake Deity", "Oshaleon", "Skelesaurus",
        ],
    },
    {
        "id": "edison-arsenal-edison",
        "slug": "arsenal-edison",
        "name": "Arsenal Edison",
        "description": "Extra Deck Genérico + Staples: Synchros universales, removal y trampas esenciales para cerrar tu mazo.",
        "cover_card": "Stardust Dragon",
        "accent_color": "#4f46e5",
        "sort_order": 8,
        "cards": [
            "Ally of Justice Catastor", "Stardust Dragon", "Black Rose Dragon", "Colossal Fighter",
            "Gaia Knight, the Force of Earth", "Red Dragon Archfiend", "Goyo Guardian",
            "Armory Arm", "Ancient Fairy Dragon", "Dark End Dragon", "Iron Chain Dragon",
            "Mist Wurm", "Brionac, Dragon of the Ice Barrier", "Giganticastle",
            "Mist Bird Clausolas", "Underworld Fighter Balmung",
            "Book of Moon", "Bottomless Trap Hole", "Compulsory Evacuation Device",
            "Dimensional Prison", "Fiendish Chain", "Mystical Space Typhoon",
            "Phoenix Wing Wind Blast", "Raigeki Break", "Sakuretsu Armor", "Smashing Ground",
            "Trap Hole", "Solemn Judgment", "Mirror Force", "Giant Trunade", "Dust Tornado",
            "Shrink", "Windstorm of Etaqua", "Gold Sarcophagus", "Torrential Tribute",
            "Call of the Haunted", "Brain Control", "Heavy Storm", "Ring of Destruction",
            "Starlight Road", "Lightning Vortex", "Nobleman of Crossout",
            "Nobleman of Extermination", "Shield Crush", "Tribute to the Doomed",
            "Back to Square One", "Black Horn of Heaven", "Horn of Heaven", "Ceasefire",
            "Creature Swap", "Malevolent Catastrophe", "Mage Power", "Megamorph",
            "Messenger of Peace", "Mirror Wall", "Needle Ceiling", "Premature Burial",
            "Snatch Steal", "Swords of Concealing Light", "Swords of Revealing Light",
            "Ultimate Offering", "United We Stand", "Wave-Motion Cannon",
        ],
    },
]

FALLBACK_PACKS_BY_CUBE_TITLE: Dict[str, List[dict]] = {
    "edison cube": EDISON_THEMATIC_PACKS,
}


def _normalize_pack_record(pack: dict) -> dict:
    raw_cards = pack.get("cards") or []
    # Deduplicar manteniendo orden para sorteo uniforme sobre cartas únicas
    seen = set()
    unique_cards: List[str] = []
    for name in raw_cards:
        if name and name not in seen:
            seen.add(name)
            unique_cards.append(name)

    return {
        "id": str(pack["id"]),
        "slug": pack.get("slug") or str(pack["id"]),
        "name": pack["name"],
        "description": pack.get("description", ""),
        "cover_card": pack.get("cover_card", ""),
        "accent_color": pack.get("accent_color") or "#f59e0b",
        "sort_order": int(pack.get("sort_order", 0) or 0),
        "cards": unique_cards,
    }


def get_thematic_packs_for_cube(
    cube_id: str,
    cube_title: Optional[str] = None,
    get_cube_packs_fn: Optional[Callable] = None,
) -> List[dict]:
    """
    Devuelve la colección de sobres temáticos asociados a un cubo.
    1. Intenta cargarlos desde Supabase (`cube_packs` + `cube_pack_cards`).
    2. Si la DB no tiene registros (o aún no se corrió la migración), usa el
       catálogo embebido de respaldo por título del cubo (ej. Edison Cube).
    """
    fn = get_cube_packs_fn or database.get_cube_packs_by_cube_id
    db_packs = fn(cube_id) if cube_id else []
    if db_packs:
        return sorted(
            [_normalize_pack_record(p) for p in db_packs if p.get("cards")],
            key=lambda item: (item["sort_order"], item["name"]),
        )

    title_key = (cube_title or "").strip().lower()
    fallback = FALLBACK_PACKS_BY_CUBE_TITLE.get(title_key, [])
    return sorted(
        [_normalize_pack_record(p) for p in fallback if p.get("cards")],
        key=lambda item: (item["sort_order"], item["name"]),
    )


def serialize_pack_catalog_for_ui(packs: List[dict], resolve_cover_images: bool = True) -> List[dict]:
    """Serializa el catálogo de sobres para el frontend, incluyendo artwork recortado y pool de cartas."""
    catalog: List[dict] = []
    for pack in packs:
        cover_image_url = ""
        if resolve_cover_images and pack.get("cover_card"):
            cover_card_data = build_card_from_name(pack["cover_card"])
            cover_image_url = (
                cover_card_data.get("image_url_cropped")
                or cover_card_data.get("image_url")
                or ""
            )
        sorted_cards = sorted(pack["cards"], key=str.casefold)
        catalog.append({
            "id": pack["id"],
            "slug": pack["slug"],
            "name": pack["name"],
            "description": pack["description"],
            "cover_card": pack["cover_card"],
            "cover_image_url": cover_image_url,
            "accent_color": pack["accent_color"],
            "card_count": len(sorted_cards),
            "cards": sorted_cards,
        })
    return catalog
