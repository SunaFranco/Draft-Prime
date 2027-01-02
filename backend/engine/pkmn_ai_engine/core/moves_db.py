"""
backend/engine/pkmn_ai_engine/core/moves_db.py
Catálogo de movimientos basado en Pokémon Showdown (data/moves.ts) y sincronización con PokeAPI / Supabase.
Incluye efectos secundarios, cambios de estadísticas, climas, terrenos, hazards, pantallas, curaciones,
movimientos multi-golpe, pivots (U-turn/Volt Switch), phazing y estados volátiles.
"""

import json
import ssl
import urllib.parse
import urllib.request
from typing import Dict, Any, List, Optional
from .models import MoveState

POPULAR_MOVES: Dict[str, dict] = {
    # =========================================================================
    # FUEGO (Fire)
    # =========================================================================
    "flamethrower": {
        "name": "Flamethrower", "type": "Fire", "category": "special", "base_power": 90, "accuracy": 1.0, "pp": 15,
        "secondary": {"chance": 0.10, "status": "BRN"},
    },
    "fire-blast": {
        "name": "Fire Blast", "type": "Fire", "category": "special", "base_power": 110, "accuracy": 0.85, "pp": 5,
        "secondary": {"chance": 0.10, "status": "BRN"},
    },
    "flare-blitz": {
        "name": "Flare Blitz", "type": "Fire", "category": "physical", "base_power": 120, "accuracy": 1.0, "pp": 15,
        "recoil_percent": 0.33, "makes_contact": True,
        "secondary": {"chance": 0.10, "status": "BRN"},
    },
    "fire-punch": {
        "name": "Fire Punch", "type": "Fire", "category": "physical", "base_power": 75, "accuracy": 1.0, "pp": 15,
        "makes_contact": True, "secondary": {"chance": 0.10, "status": "BRN"},
    },
    "will-o-wisp": {
        "name": "Will-O-Wisp", "type": "Fire", "category": "status", "base_power": 0, "accuracy": 0.85, "pp": 15,
        "target_status": "BRN",
    },
    "lava-plume": {
        "name": "Lava Plume", "type": "Fire", "category": "special", "base_power": 80, "accuracy": 1.0, "pp": 15,
        "secondary": {"chance": 0.30, "status": "BRN"},
    },
    "overheat": {
        "name": "Overheat", "type": "Fire", "category": "special", "base_power": 130, "accuracy": 0.90, "pp": 5,
        "self_boosts": {"spa": -2},
    },
    "heat-wave": {
        "name": "Heat Wave", "type": "Fire", "category": "special", "base_power": 95, "accuracy": 0.90, "pp": 10,
        "secondary": {"chance": 0.10, "status": "BRN"},
    },
    "flame-charge": {
        "name": "Flame Charge", "type": "Fire", "category": "physical", "base_power": 50, "accuracy": 1.0, "pp": 20,
        "makes_contact": True, "self_boosts": {"spe": 1},
    },
    "sacred-fire": {
        "name": "Sacred Fire", "type": "Fire", "category": "physical", "base_power": 100, "accuracy": 0.95, "pp": 5,
        "secondary": {"chance": 0.50, "status": "BRN"},
    },
    "fire-spin": {
        "name": "Fire Spin", "type": "Fire", "category": "special", "base_power": 35, "accuracy": 0.85, "pp": 15,
        "volatile_status": "partially_trapped",
    },
    "sunny-day": {
        "name": "Sunny Day", "type": "Fire", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 5,
        "weather": "Sun",
    },

    # =========================================================================
    # AGUA (Water)
    # =========================================================================
    "surf": {
        "name": "Surf", "type": "Water", "category": "special", "base_power": 90, "accuracy": 1.0, "pp": 15,
    },
    "hydro-pump": {
        "name": "Hydro Pump", "type": "Water", "category": "special", "base_power": 110, "accuracy": 0.80, "pp": 5,
    },
    "scald": {
        "name": "Scald", "type": "Water", "category": "special", "base_power": 80, "accuracy": 1.0, "pp": 15,
        "secondary": {"chance": 0.30, "status": "BRN"},
    },
    "waterfall": {
        "name": "Waterfall", "type": "Water", "category": "physical", "base_power": 80, "accuracy": 1.0, "pp": 15,
        "makes_contact": True, "secondary": {"chance": 0.20, "flinch": True},
    },
    "liquidation": {
        "name": "Liquidation", "type": "Water", "category": "physical", "base_power": 85, "accuracy": 1.0, "pp": 10,
        "makes_contact": True, "secondary": {"chance": 0.20, "boosts": {"def": -1}},
    },
    "aqua-jet": {
        "name": "Aqua Jet", "type": "Water", "category": "physical", "base_power": 40, "accuracy": 1.0, "priority": 1, "pp": 20,
        "makes_contact": True,
    },
    "muddy-water": {
        "name": "Muddy Water", "type": "Water", "category": "special", "base_power": 90, "accuracy": 0.85, "pp": 10,
        "secondary": {"chance": 0.30, "boosts": {"accuracy": -1}},
    },
    "flip-turn": {
        "name": "Flip Turn", "type": "Water", "category": "physical", "base_power": 60, "accuracy": 1.0, "pp": 20,
        "makes_contact": True, "self_switch": True,
    },
    "wave-crash": {
        "name": "Wave Crash", "type": "Water", "category": "physical", "base_power": 120, "accuracy": 1.0, "pp": 10,
        "recoil_percent": 0.33, "makes_contact": True,
    },
    "rain-dance": {
        "name": "Rain Dance", "type": "Water", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 5,
        "weather": "Rain",
    },

    # =========================================================================
    # PLANTA (Grass)
    # =========================================================================
    "giga-drain": {
        "name": "Giga Drain", "type": "Grass", "category": "special", "base_power": 75, "accuracy": 1.0, "pp": 10,
        "drain_percent": 0.50,
    },
    "energy-ball": {
        "name": "Energy Ball", "type": "Grass", "category": "special", "base_power": 90, "accuracy": 1.0, "pp": 10,
        "secondary": {"chance": 0.10, "boosts": {"spd": -1}},
    },
    "leaf-blade": {
        "name": "Leaf Blade", "type": "Grass", "category": "physical", "base_power": 90, "accuracy": 1.0, "pp": 15,
        "crit_ratio": 2, "makes_contact": True,
    },
    "wood-hammer": {
        "name": "Wood Hammer", "type": "Grass", "category": "physical", "base_power": 120, "accuracy": 1.0, "pp": 15,
        "recoil_percent": 0.33, "makes_contact": True,
    },
    "power-whip": {
        "name": "Power Whip", "type": "Grass", "category": "physical", "base_power": 120, "accuracy": 0.85, "pp": 10,
        "makes_contact": True,
    },
    "leaf-storm": {
        "name": "Leaf Storm", "type": "Grass", "category": "special", "base_power": 130, "accuracy": 0.90, "pp": 5,
        "self_boosts": {"spa": -2},
    },
    "bullet-seed": {
        "name": "Bullet Seed", "type": "Grass", "category": "physical", "base_power": 25, "accuracy": 1.0, "pp": 30,
        "multi_hit": (2, 5),
    },
    "spore": {
        "name": "Spore", "type": "Grass", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 15,
        "target_status": "SLP",
    },
    "sleep-powder": {
        "name": "Sleep Powder", "type": "Grass", "category": "status", "base_power": 0, "accuracy": 0.75, "pp": 15,
        "target_status": "SLP",
    },
    "stun-spore": {
        "name": "Stun Spore", "type": "Grass", "category": "status", "base_power": 0, "accuracy": 0.75, "pp": 30,
        "target_status": "PAR",
    },
    "leech-seed": {
        "name": "Leech Seed", "type": "Grass", "category": "status", "base_power": 0, "accuracy": 0.90, "pp": 10,
        "volatile_status": "leech_seed",
    },
    "synthesis": {
        "name": "Synthesis", "type": "Grass", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 5,
        "heal_fraction": 0.50,
    },
    "grassy-terrain": {
        "name": "Grassy Terrain", "type": "Grass", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "terrain": "Grassy",
    },

    # =========================================================================
    # ELÉCTRICO (Electric)
    # =========================================================================
    "thunderbolt": {
        "name": "Thunderbolt", "type": "Electric", "category": "special", "base_power": 90, "accuracy": 1.0, "pp": 15,
        "secondary": {"chance": 0.10, "status": "PAR"},
    },
    "thunder": {
        "name": "Thunder", "type": "Electric", "category": "special", "base_power": 110, "accuracy": 0.70, "pp": 10,
        "secondary": {"chance": 0.30, "status": "PAR"},
    },
    "discharge": {
        "name": "Discharge", "type": "Electric", "category": "special", "base_power": 80, "accuracy": 1.0, "pp": 15,
        "secondary": {"chance": 0.30, "status": "PAR"},
    },
    "volt-switch": {
        "name": "Volt Switch", "type": "Electric", "category": "special", "base_power": 70, "accuracy": 1.0, "pp": 20,
        "self_switch": True,
    },
    "wild-charge": {
        "name": "Wild Charge", "type": "Electric", "category": "physical", "base_power": 90, "accuracy": 1.0, "pp": 15,
        "recoil_percent": 0.25, "makes_contact": True,
    },
    "thunder-wave": {
        "name": "Thunder Wave", "type": "Electric", "category": "status", "base_power": 0, "accuracy": 0.90, "pp": 20,
        "target_status": "PAR",
    },
    "thunder-punch": {
        "name": "Thunder Punch", "type": "Electric", "category": "physical", "base_power": 75, "accuracy": 1.0, "pp": 15,
        "makes_contact": True, "secondary": {"chance": 0.10, "status": "PAR"},
    },
    "volt-tackle": {
        "name": "Volt Tackle", "type": "Electric", "category": "physical", "base_power": 120, "accuracy": 1.0, "pp": 15,
        "recoil_percent": 0.33, "makes_contact": True, "secondary": {"chance": 0.10, "status": "PAR"},
    },
    "nuzzle": {
        "name": "Nuzzle", "type": "Electric", "category": "physical", "base_power": 20, "accuracy": 1.0, "pp": 20,
        "makes_contact": True, "secondary": {"chance": 1.0, "status": "PAR"},
    },
    "electric-terrain": {
        "name": "Electric Terrain", "type": "Electric", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "terrain": "Electric",
    },

    # =========================================================================
    # HIELO (Ice)
    # =========================================================================
    "ice-beam": {
        "name": "Ice Beam", "type": "Ice", "category": "special", "base_power": 90, "accuracy": 1.0, "pp": 10,
        "secondary": {"chance": 0.10, "status": "FRZ"},
    },
    "blizzard": {
        "name": "Blizzard", "type": "Ice", "category": "special", "base_power": 110, "accuracy": 0.70, "pp": 5,
        "secondary": {"chance": 0.10, "status": "FRZ"},
    },
    "ice-punch": {
        "name": "Ice Punch", "type": "Ice", "category": "physical", "base_power": 75, "accuracy": 1.0, "pp": 15,
        "makes_contact": True, "secondary": {"chance": 0.10, "status": "FRZ"},
    },
    "icicle-crash": {
        "name": "Icicle Crash", "type": "Ice", "category": "physical", "base_power": 85, "accuracy": 0.90, "pp": 10,
        "secondary": {"chance": 0.30, "flinch": True},
    },
    "ice-shard": {
        "name": "Ice Shard", "type": "Ice", "category": "physical", "base_power": 40, "accuracy": 1.0, "priority": 1, "pp": 30,
    },
    "freeze-dry": {
        "name": "Freeze-Dry", "type": "Ice", "category": "special", "base_power": 70, "accuracy": 1.0, "pp": 20,
        "secondary": {"chance": 0.10, "status": "FRZ"},
    },
    "icy-wind": {
        "name": "Icy Wind", "type": "Ice", "category": "special", "base_power": 55, "accuracy": 0.95, "pp": 15,
        "secondary": {"chance": 1.0, "boosts": {"spe": -1}},
    },
    "icicle-spear": {
        "name": "Icicle Spear", "type": "Ice", "category": "physical", "base_power": 25, "accuracy": 1.0, "pp": 30,
        "multi_hit": (2, 5),
    },
    "aurora-veil": {
        "name": "Aurora Veil", "type": "Ice", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "side_condition": "aurora_veil",
    },
    "snowscape": {
        "name": "Snowscape", "type": "Ice", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "weather": "Snow",
    },
    "hail": {
        "name": "Hail", "type": "Ice", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "weather": "Snow",
    },

    # =========================================================================
    # LUCHA (Fighting)
    # =========================================================================
    "close-combat": {
        "name": "Close Combat", "type": "Fighting", "category": "physical", "base_power": 120, "accuracy": 1.0, "pp": 5,
        "makes_contact": True, "self_boosts": {"def": -1, "spd": -1},
    },
    "aura-sphere": {
        "name": "Aura Sphere", "type": "Fighting", "category": "special", "base_power": 80, "accuracy": 1.0, "pp": 20,
        "never_miss": True,
    },
    "drain-punch": {
        "name": "Drain Punch", "type": "Fighting", "category": "physical", "base_power": 75, "accuracy": 1.0, "pp": 10,
        "drain_percent": 0.50, "makes_contact": True,
    },
    "focus-blast": {
        "name": "Focus Blast", "type": "Fighting", "category": "special", "base_power": 120, "accuracy": 0.70, "pp": 5,
        "secondary": {"chance": 0.10, "boosts": {"spd": -1}},
    },
    "mach-punch": {
        "name": "Mach Punch", "type": "Fighting", "category": "physical", "base_power": 40, "accuracy": 1.0, "priority": 1, "pp": 30,
        "makes_contact": True,
    },
    "superpower": {
        "name": "Superpower", "type": "Fighting", "category": "physical", "base_power": 120, "accuracy": 1.0, "pp": 5,
        "makes_contact": True, "self_boosts": {"atk": -1, "def": -1},
    },
    "body-press": {
        "name": "Body Press", "type": "Fighting", "category": "physical", "base_power": 80, "accuracy": 1.0, "pp": 10,
        "makes_contact": True, "override_offensive_stat": "def",
    },
    "bulk-up": {
        "name": "Bulk Up", "type": "Fighting", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "self_boosts": {"atk": 1, "def": 1},
    },

    # =========================================================================
    # VENENO (Poison)
    # =========================================================================
    "sludge-bomb": {
        "name": "Sludge Bomb", "type": "Poison", "category": "special", "base_power": 90, "accuracy": 1.0, "pp": 10,
        "secondary": {"chance": 0.30, "status": "PSN"},
    },
    "sludge-wave": {
        "name": "Sludge Wave", "type": "Poison", "category": "special", "base_power": 95, "accuracy": 1.0, "pp": 10,
        "secondary": {"chance": 0.10, "status": "PSN"},
    },
    "gunk-shot": {
        "name": "Gunk Shot", "type": "Poison", "category": "physical", "base_power": 120, "accuracy": 0.80, "pp": 5,
        "secondary": {"chance": 0.30, "status": "PSN"},
    },
    "poison-jab": {
        "name": "Poison Jab", "type": "Poison", "category": "physical", "base_power": 80, "accuracy": 1.0, "pp": 20,
        "makes_contact": True, "secondary": {"chance": 0.30, "status": "PSN"},
    },
    "toxic": {
        "name": "Toxic", "type": "Poison", "category": "status", "base_power": 0, "accuracy": 0.90, "pp": 10,
        "target_status": "TOX",
    },
    "toxic-spikes": {
        "name": "Toxic Spikes", "type": "Poison", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "side_condition": "toxic_spikes",
    },

    # =========================================================================
    # TIERRA (Ground)
    # =========================================================================
    "earthquake": {
        "name": "Earthquake", "type": "Ground", "category": "physical", "base_power": 100, "accuracy": 1.0, "pp": 10,
    },
    "earth-power": {
        "name": "Earth Power", "type": "Ground", "category": "special", "base_power": 90, "accuracy": 1.0, "pp": 10,
        "secondary": {"chance": 0.10, "boosts": {"spd": -1}},
    },
    "high-horsepower": {
        "name": "High Horsepower", "type": "Ground", "category": "physical", "base_power": 95, "accuracy": 0.95, "pp": 10,
        "makes_contact": True,
    },
    "bulldoze": {
        "name": "Bulldoze", "type": "Ground", "category": "physical", "base_power": 60, "accuracy": 1.0, "pp": 20,
        "secondary": {"chance": 1.0, "boosts": {"spe": -1}},
    },
    "spikes": {
        "name": "Spikes", "type": "Ground", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "side_condition": "spikes",
    },

    # =========================================================================
    # VOLADOR (Flying)
    # =========================================================================
    "air-slash": {
        "name": "Air Slash", "type": "Flying", "category": "special", "base_power": 75, "accuracy": 0.95, "pp": 15,
        "secondary": {"chance": 0.30, "flinch": True},
    },
    "brave-bird": {
        "name": "Brave Bird", "type": "Flying", "category": "physical", "base_power": 120, "accuracy": 1.0, "pp": 15,
        "recoil_percent": 0.33, "makes_contact": True,
    },
    "hurricane": {
        "name": "Hurricane", "type": "Flying", "category": "special", "base_power": 110, "accuracy": 0.70, "pp": 10,
        "secondary": {"chance": 0.30, "volatile_status": "confusion"},
    },
    "aerial-ace": {
        "name": "Aerial Ace", "type": "Flying", "category": "physical", "base_power": 60, "accuracy": 1.0, "pp": 20,
        "never_miss": True, "makes_contact": True,
    },
    "dual-wingbeat": {
        "name": "Dual Wingbeat", "type": "Flying", "category": "physical", "base_power": 40, "accuracy": 0.90, "pp": 10,
        "multi_hit": (2, 2), "makes_contact": True,
    },
    "roost": {
        "name": "Roost", "type": "Flying", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "heal_fraction": 0.50,
    },
    "acrobatics": {
        "name": "Acrobatics", "type": "Flying", "category": "physical", "base_power": 55, "accuracy": 1.0, "pp": 15,
        "makes_contact": True,
    },
    "defog": {
        "name": "Defog", "type": "Flying", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 15,
        "hazard_clear": "defog", "boosts": {"evasion": -1},
    },
    "tailwind": {
        "name": "Tailwind", "type": "Flying", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 15,
        "side_condition": "tailwind",
    },

    # =========================================================================
    # PSÍQUICO (Psychic)
    # =========================================================================
    "psychic": {
        "name": "Psychic", "type": "Psychic", "category": "special", "base_power": 90, "accuracy": 1.0, "pp": 10,
        "secondary": {"chance": 0.10, "boosts": {"spd": -1}},
    },
    "psyshock": {
        "name": "Psyshock", "type": "Psychic", "category": "special", "base_power": 80, "accuracy": 1.0, "pp": 10,
        "override_defensive_stat": "def",
    },
    "zen-headbutt": {
        "name": "Zen Headbutt", "type": "Psychic", "category": "physical", "base_power": 80, "accuracy": 0.90, "pp": 15,
        "makes_contact": True, "secondary": {"chance": 0.20, "flinch": True},
    },
    "calm-mind": {
        "name": "Calm Mind", "type": "Psychic", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "self_boosts": {"spa": 1, "spd": 1},
    },
    "agility": {
        "name": "Agility", "type": "Psychic", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 30,
        "self_boosts": {"spe": 2},
    },
    "reflect": {
        "name": "Reflect", "type": "Psychic", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "side_condition": "reflect",
    },
    "light-screen": {
        "name": "Light Screen", "type": "Psychic", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 30,
        "side_condition": "light_screen",
    },
    "trick-room": {
        "name": "Trick Room", "type": "Psychic", "category": "status", "base_power": 0, "accuracy": 1.0, "priority": -7, "pp": 5,
        "pseudo_weather": "trick_room",
    },
    "psychic-terrain": {
        "name": "Psychic Terrain", "type": "Psychic", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "terrain": "Psychic",
    },
    "rest": {
        "name": "Rest", "type": "Psychic", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "heal_fraction": 1.0,
    },

    # =========================================================================
    # BICHO (Bug)
    # =========================================================================
    "bug-buzz": {
        "name": "Bug Buzz", "type": "Bug", "category": "special", "base_power": 90, "accuracy": 1.0, "pp": 10,
        "sound_based": True, "secondary": {"chance": 0.10, "boosts": {"spd": -1}},
    },
    "u-turn": {
        "name": "U-turn", "type": "Bug", "category": "physical", "base_power": 70, "accuracy": 1.0, "pp": 20,
        "makes_contact": True, "self_switch": True,
    },
    "x-scissor": {
        "name": "X-Scissor", "type": "Bug", "category": "physical", "base_power": 80, "accuracy": 1.0, "pp": 15,
        "makes_contact": True,
    },
    "first-impression": {
        "name": "First Impression", "type": "Bug", "category": "physical", "base_power": 90, "accuracy": 1.0, "priority": 2, "pp": 10,
        "makes_contact": True,
    },
    "quiver-dance": {
        "name": "Quiver Dance", "type": "Bug", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "self_boosts": {"spa": 1, "spd": 1, "spe": 1},
    },
    "sticky-web": {
        "name": "Sticky Web", "type": "Bug", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "side_condition": "sticky_web",
    },

    # =========================================================================
    # ROCA (Rock)
    # =========================================================================
    "stone-edge": {
        "name": "Stone Edge", "type": "Rock", "category": "physical", "base_power": 100, "accuracy": 0.80, "pp": 5,
        "crit_ratio": 2,
    },
    "rock-slide": {
        "name": "Rock Slide", "type": "Rock", "category": "physical", "base_power": 75, "accuracy": 0.90, "pp": 10,
        "secondary": {"chance": 0.30, "flinch": True},
    },
    "power-gem": {
        "name": "Power Gem", "type": "Rock", "category": "special", "base_power": 80, "accuracy": 1.0, "pp": 20,
    },
    "stealth-rock": {
        "name": "Stealth Rock", "type": "Rock", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "side_condition": "stealth_rock",
    },
    "rock-tomb": {
        "name": "Rock Tomb", "type": "Rock", "category": "physical", "base_power": 60, "accuracy": 0.95, "pp": 15,
        "secondary": {"chance": 1.0, "boosts": {"spe": -1}},
    },
    "rock-blast": {
        "name": "Rock Blast", "type": "Rock", "category": "physical", "base_power": 25, "accuracy": 0.90, "pp": 10,
        "multi_hit": (2, 5),
    },
    "sandstorm": {
        "name": "Sandstorm", "type": "Rock", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "weather": "Sandstorm",
    },

    # =========================================================================
    # FANTASMA (Ghost)
    # =========================================================================
    "shadow-ball": {
        "name": "Shadow Ball", "type": "Ghost", "category": "special", "base_power": 80, "accuracy": 1.0, "pp": 15,
        "secondary": {"chance": 0.20, "boosts": {"spd": -1}},
    },
    "shadow-claw": {
        "name": "Shadow Claw", "type": "Ghost", "category": "physical", "base_power": 70, "accuracy": 1.0, "pp": 15,
        "crit_ratio": 2, "makes_contact": True,
    },
    "shadow-sneak": {
        "name": "Shadow Sneak", "type": "Ghost", "category": "physical", "base_power": 40, "accuracy": 1.0, "priority": 1, "pp": 30,
        "makes_contact": True,
    },
    "poltergeist": {
        "name": "Poltergeist", "type": "Ghost", "category": "physical", "base_power": 110, "accuracy": 0.90, "pp": 5,
    },
    "hex": {
        "name": "Hex", "type": "Ghost", "category": "special", "base_power": 65, "accuracy": 1.0, "pp": 10,
    },

    # =========================================================================
    # DRAGÓN (Dragon)
    # =========================================================================
    "dragon-claw": {
        "name": "Dragon Claw", "type": "Dragon", "category": "physical", "base_power": 80, "accuracy": 1.0, "pp": 15,
        "makes_contact": True,
    },
    "dragon-pulse": {
        "name": "Dragon Pulse", "type": "Dragon", "category": "special", "base_power": 85, "accuracy": 1.0, "pp": 10,
    },
    "draco-meteor": {
        "name": "Draco Meteor", "type": "Dragon", "category": "special", "base_power": 130, "accuracy": 0.90, "pp": 5,
        "self_boosts": {"spa": -2},
    },
    "outrage": {
        "name": "Outrage", "type": "Dragon", "category": "physical", "base_power": 120, "accuracy": 1.0, "pp": 10,
        "makes_contact": True, "rampage": True,
    },
    "dragon-dance": {
        "name": "Dragon Dance", "type": "Dragon", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "self_boosts": {"atk": 1, "spe": 1},
    },
    "dragon-tail": {
        "name": "Dragon Tail", "type": "Dragon", "category": "physical", "base_power": 60, "accuracy": 0.90, "priority": -6, "pp": 10,
        "makes_contact": True, "force_switch": True,
    },
    "scale-shot": {
        "name": "Scale Shot", "type": "Dragon", "category": "physical", "base_power": 25, "accuracy": 0.90, "pp": 20,
        "multi_hit": (2, 5), "self_boosts": {"def": -1, "spe": 1},
    },

    # =========================================================================
    # ACERO (Steel)
    # =========================================================================
    "flash-cannon": {
        "name": "Flash Cannon", "type": "Steel", "category": "special", "base_power": 80, "accuracy": 1.0, "pp": 10,
        "secondary": {"chance": 0.10, "boosts": {"spd": -1}},
    },
    "iron-head": {
        "name": "Iron Head", "type": "Steel", "category": "physical", "base_power": 80, "accuracy": 1.0, "pp": 15,
        "makes_contact": True, "secondary": {"chance": 0.30, "flinch": True},
    },
    "meteor-mash": {
        "name": "Meteor Mash", "type": "Steel", "category": "physical", "base_power": 90, "accuracy": 0.90, "pp": 10,
        "makes_contact": True, "secondary": {"chance": 0.20, "self_boosts": {"atk": 1}},
    },
    "bullet-punch": {
        "name": "Bullet Punch", "type": "Steel", "category": "physical", "base_power": 40, "accuracy": 1.0, "priority": 1, "pp": 30,
        "makes_contact": True,
    },
    "iron-defense": {
        "name": "Iron Defense", "type": "Steel", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 15,
        "self_boosts": {"def": 2},
    },

    # =========================================================================
    # SINIESTRO (Dark)
    # =========================================================================
    "dark-pulse": {
        "name": "Dark Pulse", "type": "Dark", "category": "special", "base_power": 80, "accuracy": 1.0, "pp": 15,
        "secondary": {"chance": 0.20, "flinch": True},
    },
    "crunch": {
        "name": "Crunch", "type": "Dark", "category": "physical", "base_power": 80, "accuracy": 1.0, "pp": 15,
        "makes_contact": True, "secondary": {"chance": 0.20, "boosts": {"def": -1}},
    },
    "knock-off": {
        "name": "Knock Off", "type": "Dark", "category": "physical", "base_power": 65, "accuracy": 1.0, "pp": 20,
        "makes_contact": True,
    },
    "sucker-punch": {
        "name": "Sucker Punch", "type": "Dark", "category": "physical", "base_power": 70, "accuracy": 1.0, "priority": 1, "pp": 5,
        "makes_contact": True,
    },
    "taunt": {
        "name": "Taunt", "type": "Dark", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "volatile_status": "taunt",
    },
    "nasty-plot": {
        "name": "Nasty Plot", "type": "Dark", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "self_boosts": {"spa": 2},
    },
    "parting-shot": {
        "name": "Parting Shot", "type": "Dark", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "boosts": {"atk": -1, "spa": -1}, "self_switch": True, "sound_based": True,
    },

    # =========================================================================
    # HADA (Fairy)
    # =========================================================================
    "moonblast": {
        "name": "Moonblast", "type": "Fairy", "category": "special", "base_power": 95, "accuracy": 1.0, "pp": 15,
        "secondary": {"chance": 0.30, "boosts": {"spa": -1}},
    },
    "dazzling-gleam": {
        "name": "Dazzling Gleam", "type": "Fairy", "category": "special", "base_power": 80, "accuracy": 1.0, "pp": 10,
    },
    "play-rough": {
        "name": "Play Rough", "type": "Fairy", "category": "physical", "base_power": 90, "accuracy": 0.90, "pp": 10,
        "makes_contact": True, "secondary": {"chance": 0.10, "boosts": {"atk": -1}},
    },
    "draining-kiss": {
        "name": "Draining Kiss", "type": "Fairy", "category": "special", "base_power": 50, "accuracy": 1.0, "pp": 10,
        "drain_percent": 0.75, "makes_contact": True,
    },
    "oblivion-wing": {
        "name": "Oblivion Wing", "type": "Flying", "category": "special", "base_power": 80, "accuracy": 1.0, "pp": 10,
        "drain_percent": 0.75,
    },
    "misty-terrain": {
        "name": "Misty Terrain", "type": "Fairy", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "terrain": "Misty",
    },

    # =========================================================================
    # NORMAL
    # =========================================================================
    "body-slam": {
        "name": "Body Slam", "type": "Normal", "category": "physical", "base_power": 85, "accuracy": 1.0, "pp": 15,
        "makes_contact": True, "secondary": {"chance": 0.30, "status": "PAR"},
    },
    "double-edge": {
        "name": "Double-Edge", "type": "Normal", "category": "physical", "base_power": 120, "accuracy": 1.0, "pp": 15,
        "recoil_percent": 0.33, "makes_contact": True,
    },
    "extreme-speed": {
        "name": "Extreme Speed", "type": "Normal", "category": "physical", "base_power": 80, "accuracy": 1.0, "priority": 2, "pp": 5,
        "makes_contact": True,
    },
    "quick-attack": {
        "name": "Quick Attack", "type": "Normal", "category": "physical", "base_power": 40, "accuracy": 1.0, "priority": 1, "pp": 30,
        "makes_contact": True,
    },
    "fake-out": {
        "name": "Fake Out", "type": "Normal", "category": "physical", "base_power": 40, "accuracy": 1.0, "priority": 3, "pp": 10,
        "makes_contact": True, "secondary": {"chance": 1.0, "flinch": True},
    },
    "rapid-spin": {
        "name": "Rapid Spin", "type": "Normal", "category": "physical", "base_power": 50, "accuracy": 1.0, "pp": 40,
        "makes_contact": True, "hazard_clear": "rapid_spin", "self_boosts": {"spe": 1},
    },
    "hyper-voice": {
        "name": "Hyper Voice", "type": "Normal", "category": "special", "base_power": 90, "accuracy": 1.0, "pp": 10,
        "sound_based": True,
    },
    "hyper-beam": {
        "name": "Hyper Beam", "type": "Normal", "category": "special", "base_power": 150, "accuracy": 0.90, "pp": 5,
        "must_recharge": True,
    },
    "giga-impact": {
        "name": "Giga Impact", "type": "Normal", "category": "physical", "base_power": 150, "accuracy": 0.90, "pp": 5,
        "makes_contact": True, "must_recharge": True,
    },
    "tackle": {
        "name": "Tackle", "type": "Normal", "category": "physical", "base_power": 40, "accuracy": 1.0, "pp": 35,
        "makes_contact": True,
    },
    "swords-dance": {
        "name": "Swords Dance", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "self_boosts": {"atk": 2},
    },
    "shell-smash": {
        "name": "Shell Smash", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 15,
        "self_boosts": {"def": -1, "spd": -1, "atk": 2, "spa": 2, "spe": 2},
    },
    "recover": {
        "name": "Recover", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "heal_fraction": 0.50,
    },
    "soft-boiled": {
        "name": "Soft-Boiled", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "heal_fraction": 0.50,
    },
    "slack-off": {
        "name": "Slack Off", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "heal_fraction": 0.50,
    },
    "protect": {
        "name": "Protect", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "priority": 4, "pp": 10,
        "volatile_status": "protect",
    },
    "detect": {
        "name": "Detect", "type": "Fighting", "category": "status", "base_power": 0, "accuracy": 1.0, "priority": 4, "pp": 5,
        "volatile_status": "protect",
    },
    "substitute": {
        "name": "Substitute", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "volatile_status": "substitute",
    },
    "roar": {
        "name": "Roar", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "priority": -6, "pp": 20,
        "force_switch": True, "never_miss": True, "sound_based": True,
    },
    "whirlwind": {
        "name": "Whirlwind", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "priority": -6, "pp": 20,
        "force_switch": True, "never_miss": True,
    },

    # =========================================================================
    # CAMBIOS DE ESTADÍSTICAS Y SOPORTE COMPETITIVO (Showdown Boosts & Utility)
    # =========================================================================
    "curse": {
        "name": "Curse", "type": "Ghost", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "self_boosts": {"spe": -1, "atk": 1, "def": 1},
    },
    "brick-break": {
        "name": "Brick Break", "type": "Fighting", "category": "physical", "base_power": 75, "accuracy": 1.0, "pp": 15,
        "makes_contact": True,
    },
    "psychic-fangs": {
        "name": "Psychic Fangs", "type": "Psychic", "category": "physical", "base_power": 85, "accuracy": 1.0, "pp": 10,
        "makes_contact": True,
    },
    "clear-smog": {
        "name": "Clear Smog", "type": "Poison", "category": "special", "base_power": 50, "accuracy": 1.0, "never_miss": True, "pp": 15,
    },
    "haze": {
        "name": "Haze", "type": "Ice", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 30,
    },
    "howl": {
        "name": "Howl", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 40,
        "self_boosts": {"atk": 1},
    },
    "growth": {
        "name": "Growth", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "self_boosts": {"atk": 1, "spa": 1},
    },
    "work-up": {
        "name": "Work Up", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 30,
        "self_boosts": {"atk": 1, "spa": 1},
    },
    "hone-claws": {
        "name": "Hone Claws", "type": "Dark", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 15,
        "self_boosts": {"atk": 1, "accuracy": 1},
    },
    "coil": {
        "name": "Coil", "type": "Poison", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "self_boosts": {"atk": 1, "def": 1, "accuracy": 1},
    },
    "cosmic-power": {
        "name": "Cosmic Power", "type": "Psychic", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "self_boosts": {"def": 1, "spd": 1},
    },
    "defend-order": {
        "name": "Defend Order", "type": "Bug", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "self_boosts": {"def": 1, "spd": 1},
    },
    "stockpile": {
        "name": "Stockpile", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "self_boosts": {"def": 1, "spd": 1},
    },
    "amnesia": {
        "name": "Amnesia", "type": "Psychic", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "self_boosts": {"spd": 2},
    },
    "acid-armor": {
        "name": "Acid Armor", "type": "Poison", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "self_boosts": {"def": 2},
    },
    "barrier": {
        "name": "Barrier", "type": "Psychic", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "self_boosts": {"def": 2},
    },
    "cotton-guard": {
        "name": "Cotton Guard", "type": "Grass", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "self_boosts": {"def": 3},
    },
    "tail-glow": {
        "name": "Tail Glow", "type": "Bug", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "self_boosts": {"spa": 3},
    },
    "rock-polish": {
        "name": "Rock Polish", "type": "Rock", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "self_boosts": {"spe": 2},
    },
    "autotomize": {
        "name": "Autotomize", "type": "Steel", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 15,
        "self_boosts": {"spe": 2},
    },
    "shift-gear": {
        "name": "Shift Gear", "type": "Steel", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "self_boosts": {"atk": 1, "spe": 2},
    },
    "victory-dance": {
        "name": "Victory Dance", "type": "Fighting", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "self_boosts": {"atk": 1, "def": 1, "spe": 1},
    },
    "tidy-up": {
        "name": "Tidy Up", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "self_boosts": {"atk": 1, "spe": 1}, "hazard_clear": "rapid_spin",
    },
    "take-heart": {
        "name": "Take Heart", "type": "Psychic", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 15,
        "self_boosts": {"spa": 1, "spd": 1},
    },
    "no-retreat": {
        "name": "No Retreat", "type": "Fighting", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 5,
        "self_boosts": {"atk": 1, "def": 1, "spa": 1, "spd": 1, "spe": 1},
    },
    "clangorous-soul": {
        "name": "Clangorous Soul", "type": "Dragon", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 5,
        "self_boosts": {"atk": 1, "def": 1, "spa": 1, "spd": 1, "spe": 1},
    },
    "fillet-away": {
        "name": "Fillet Away", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "self_boosts": {"atk": 2, "spa": 2, "spe": 2},
    },
    "belly-drum": {
        "name": "Belly Drum", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "self_boosts": {"atk": 6},
    },
    "harden": {
        "name": "Harden", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 30,
        "self_boosts": {"def": 1},
    },
    "withdraw": {
        "name": "Withdraw", "type": "Water", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 40,
        "self_boosts": {"def": 1},
    },
    "defense-curl": {
        "name": "Defense Curl", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 40,
        "self_boosts": {"def": 1},
    },
    "meditate": {
        "name": "Meditate", "type": "Psychic", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 40,
        "self_boosts": {"atk": 1},
    },
    "sharpen": {
        "name": "Sharpen", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 30,
        "self_boosts": {"atk": 1},
    },
    "double-team": {
        "name": "Double Team", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 15,
        "self_boosts": {"evasion": 1},
    },
    "minimize": {
        "name": "Minimize", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "self_boosts": {"evasion": 2},
    },
    "charge": {
        "name": "Charge", "type": "Electric", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "self_boosts": {"spd": 1},
    },
    "trailblaze": {
        "name": "Trailblaze", "type": "Grass", "category": "physical", "base_power": 50, "accuracy": 1.0, "pp": 20,
        "makes_contact": True, "self_boosts": {"spe": 1},
    },
    "aqua-step": {
        "name": "Aqua Step", "type": "Water", "category": "physical", "base_power": 80, "accuracy": 1.0, "pp": 10,
        "makes_contact": True, "self_boosts": {"spe": 1},
    },
    "torch-song": {
        "name": "Torch Song", "type": "Fire", "category": "special", "base_power": 80, "accuracy": 1.0, "pp": 10,
        "sound_based": True, "self_boosts": {"spa": 1},
    },
    "power-up-punch": {
        "name": "Power-Up Punch", "type": "Fighting", "category": "physical", "base_power": 40, "accuracy": 1.0, "pp": 20,
        "makes_contact": True, "self_boosts": {"atk": 1},
    },
    "esper-wing": {
        "name": "Esper Wing", "type": "Psychic", "category": "special", "base_power": 80, "accuracy": 1.0, "pp": 10,
        "crit_ratio": 2, "self_boosts": {"spe": 1},
    },
    "aura-wheel": {
        "name": "Aura Wheel", "type": "Electric", "category": "physical", "base_power": 110, "accuracy": 1.0, "pp": 10,
        "self_boosts": {"spe": 1},
    },
    "charge-beam": {
        "name": "Charge Beam", "type": "Electric", "category": "special", "base_power": 50, "accuracy": 0.90, "pp": 10,
        "secondary": {"chance": 0.70, "self_boosts": {"spa": 1}},
    },
    "fiery-dance": {
        "name": "Fiery Dance", "type": "Fire", "category": "special", "base_power": 80, "accuracy": 1.0, "pp": 10,
        "secondary": {"chance": 0.50, "self_boosts": {"spa": 1}},
    },
    "diamond-storm": {
        "name": "Diamond Storm", "type": "Rock", "category": "physical", "base_power": 100, "accuracy": 0.95, "pp": 5,
        "secondary": {"chance": 0.50, "self_boosts": {"def": 2}},
    },
    "ancient-power": {
        "name": "Ancient Power", "type": "Rock", "category": "special", "base_power": 60, "accuracy": 1.0, "pp": 5,
        "secondary": {"chance": 0.10, "self_boosts": {"atk": 1, "def": 1, "spa": 1, "spd": 1, "spe": 1}},
    },
    "silver-wind": {
        "name": "Silver Wind", "type": "Bug", "category": "special", "base_power": 60, "accuracy": 1.0, "pp": 5,
        "secondary": {"chance": 0.10, "self_boosts": {"atk": 1, "def": 1, "spa": 1, "spd": 1, "spe": 1}},
    },
    "ominous-wind": {
        "name": "Ominous Wind", "type": "Ghost", "category": "special", "base_power": 60, "accuracy": 1.0, "pp": 5,
        "secondary": {"chance": 0.10, "self_boosts": {"atk": 1, "def": 1, "spa": 1, "spd": 1, "spe": 1}},
    },
    "metal-claw": {
        "name": "Metal Claw", "type": "Steel", "category": "physical", "base_power": 50, "accuracy": 0.95, "pp": 35,
        "makes_contact": True, "secondary": {"chance": 0.10, "self_boosts": {"atk": 1}},
    },
    "steel-wing": {
        "name": "Steel Wing", "type": "Steel", "category": "physical", "base_power": 70, "accuracy": 0.90, "pp": 25,
        "makes_contact": True, "secondary": {"chance": 0.10, "self_boosts": {"def": 1}},
    },
    "charm": {
        "name": "Charm", "type": "Fairy", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "boosts": {"atk": -2},
    },
    "feather-dance": {
        "name": "Feather Dance", "type": "Flying", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 15,
        "boosts": {"atk": -2},
    },
    "scary-face": {
        "name": "Scary Face", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "boosts": {"spe": -2},
    },
    "fake-tears": {
        "name": "Fake Tears", "type": "Dark", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "boosts": {"spd": -2},
    },
    "metal-sound": {
        "name": "Metal Sound", "type": "Steel", "category": "status", "base_power": 0, "accuracy": 0.85, "pp": 40,
        "boosts": {"spd": -2},
    },
    "screech": {
        "name": "Screech", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 0.85, "pp": 40,
        "boosts": {"def": -2},
    },
    "leer": {
        "name": "Leer", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 30,
        "boosts": {"def": -1},
    },
    "tail-whip": {
        "name": "Tail Whip", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 30,
        "boosts": {"def": -1},
    },
    "growl": {
        "name": "Growl", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 40,
        "boosts": {"atk": -1},
    },
    "string-shot": {
        "name": "String Shot", "type": "Bug", "category": "status", "base_power": 0, "accuracy": 0.95, "pp": 40,
        "boosts": {"spe": -2},
    },
    "cotton-spore": {
        "name": "Cotton Spore", "type": "Grass", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 40,
        "boosts": {"spe": -2},
    },

    # =========================================================================
    # DAÑO FIJO, POR NIVEL, PESO, VELOCIDAD, HP Y MECÁNICAS ESPECIALES SHOWDOWN
    # =========================================================================
    "seismic-toss": {
        "name": "Seismic Toss", "type": "Fighting", "category": "physical", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "makes_contact": True, "fixed_damage": "level",
    },
    "night-shade": {
        "name": "Night Shade", "type": "Ghost", "category": "special", "base_power": 0, "accuracy": 1.0, "pp": 15,
        "fixed_damage": "level",
    },
    "dragon-rage": {
        "name": "Dragon Rage", "type": "Dragon", "category": "special", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "fixed_damage": "40",
    },
    "sonic-boom": {
        "name": "Sonic Boom", "type": "Normal", "category": "special", "base_power": 0, "accuracy": 0.90, "pp": 20,
        "fixed_damage": "20",
    },
    "super-fang": {
        "name": "Super Fang", "type": "Normal", "category": "physical", "base_power": 0, "accuracy": 0.90, "pp": 10,
        "makes_contact": True, "fixed_damage": "half_hp",
    },
    "natures-madness": {
        "name": "Nature's Madness", "type": "Fairy", "category": "special", "base_power": 0, "accuracy": 0.90, "pp": 10,
        "fixed_damage": "half_hp",
    },
    "ruination": {
        "name": "Ruination", "type": "Dark", "category": "special", "base_power": 0, "accuracy": 0.90, "pp": 10,
        "fixed_damage": "half_hp",
    },
    "endeavor": {
        "name": "Endeavor", "type": "Normal", "category": "physical", "base_power": 0, "accuracy": 1.0, "pp": 5,
        "makes_contact": True, "fixed_damage": "endeavor",
    },
    "final-gambit": {
        "name": "Final Gambit", "type": "Fighting", "category": "special", "base_power": 0, "accuracy": 1.0, "pp": 5,
        "fixed_damage": "final_gambit", "self_faint": True,
    },
    "counter": {
        "name": "Counter", "type": "Fighting", "category": "physical", "base_power": 0, "accuracy": 1.0, "priority": -5, "pp": 20,
        "makes_contact": True, "fixed_damage": "counter",
    },
    "mirror-coat": {
        "name": "Mirror Coat", "type": "Psychic", "category": "special", "base_power": 0, "accuracy": 1.0, "priority": -5, "pp": 20,
        "fixed_damage": "mirror_coat",
    },
    "metal-burst": {
        "name": "Metal Burst", "type": "Steel", "category": "physical", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "fixed_damage": "metal_burst",
    },
    "fissure": {
        "name": "Fissure", "type": "Ground", "category": "physical", "base_power": 0, "accuracy": 0.30, "pp": 5,
        "fixed_damage": "ohko",
    },
    "guillotine": {
        "name": "Guillotine", "type": "Normal", "category": "physical", "base_power": 0, "accuracy": 0.30, "pp": 5,
        "makes_contact": True, "fixed_damage": "ohko",
    },
    "horn-drill": {
        "name": "Horn Drill", "type": "Normal", "category": "physical", "base_power": 0, "accuracy": 0.30, "pp": 5,
        "makes_contact": True, "fixed_damage": "ohko",
    },
    "sheer-cold": {
        "name": "Sheer Cold", "type": "Ice", "category": "special", "base_power": 0, "accuracy": 0.30, "pp": 5,
        "fixed_damage": "ohko",
    },
    "low-kick": {
        "name": "Low Kick", "type": "Fighting", "category": "physical", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "makes_contact": True,
    },
    "grass-knot": {
        "name": "Grass Knot", "type": "Grass", "category": "special", "base_power": 0, "accuracy": 1.0, "pp": 20,
        "makes_contact": True,
    },
    "heavy-slam": {
        "name": "Heavy Slam", "type": "Steel", "category": "physical", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "makes_contact": True,
    },
    "heat-crash": {
        "name": "Heat Crash", "type": "Fire", "category": "physical", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "makes_contact": True,
    },
    "gyro-ball": {
        "name": "Gyro Ball", "type": "Steel", "category": "physical", "base_power": 0, "accuracy": 1.0, "pp": 5,
        "makes_contact": True,
    },
    "electro-ball": {
        "name": "Electro Ball", "type": "Electric", "category": "special", "base_power": 0, "accuracy": 1.0, "pp": 10,
    },
    "flail": {
        "name": "Flail", "type": "Normal", "category": "physical", "base_power": 0, "accuracy": 1.0, "pp": 15,
        "makes_contact": True,
    },
    "reversal": {
        "name": "Reversal", "type": "Fighting", "category": "physical", "base_power": 0, "accuracy": 1.0, "pp": 15,
        "makes_contact": True,
    },
    "eruption": {
        "name": "Eruption", "type": "Fire", "category": "special", "base_power": 150, "accuracy": 1.0, "pp": 5,
    },
    "water-spout": {
        "name": "Water Spout", "type": "Water", "category": "special", "base_power": 150, "accuracy": 1.0, "pp": 5,
    },
    "dragon-energy": {
        "name": "Dragon Energy", "type": "Dragon", "category": "special", "base_power": 150, "accuracy": 1.0, "pp": 5,
    },
    "stored-power": {
        "name": "Stored Power", "type": "Psychic", "category": "special", "base_power": 20, "accuracy": 1.0, "pp": 10,
    },
    "power-trip": {
        "name": "Power Trip", "type": "Dark", "category": "physical", "base_power": 20, "accuracy": 1.0, "pp": 10,
        "makes_contact": True,
    },
    "foul-play": {
        "name": "Foul Play", "type": "Dark", "category": "physical", "base_power": 95, "accuracy": 1.0, "pp": 15,
        "makes_contact": True, "use_target_atk": True,
    },
    "weather-ball": {
        "name": "Weather Ball", "type": "Normal", "category": "special", "base_power": 50, "accuracy": 1.0, "pp": 10,
    },
    "hydro-steam": {
        "name": "Hydro Steam", "type": "Water", "category": "special", "base_power": 80, "accuracy": 1.0, "pp": 15,
    },
    "flying-press": {
        "name": "Flying Press", "type": "Fighting", "category": "physical", "base_power": 100, "accuracy": 0.95, "pp": 10,
        "makes_contact": True,
    },
    "avalanche": {
        "name": "Avalanche", "type": "Ice", "category": "physical", "base_power": 60, "accuracy": 1.0, "priority": -4, "pp": 10,
        "makes_contact": True,
    },
    "revenge": {
        "name": "Revenge", "type": "Fighting", "category": "physical", "base_power": 60, "accuracy": 1.0, "priority": -4, "pp": 10,
        "makes_contact": True,
    },
    "payback": {
        "name": "Payback", "type": "Dark", "category": "physical", "base_power": 50, "accuracy": 1.0, "pp": 10,
        "makes_contact": True,
    },
    "pursuit": {
        "name": "Pursuit", "type": "Dark", "category": "physical", "base_power": 40, "accuracy": 1.0, "pp": 20,
        "makes_contact": True,
    },
    "assurance": {
        "name": "Assurance", "type": "Dark", "category": "physical", "base_power": 60, "accuracy": 1.0, "pp": 10,
        "makes_contact": True,
    },
    "focus-punch": {
        "name": "Focus Punch", "type": "Fighting", "category": "physical", "base_power": 150, "accuracy": 1.0, "priority": -3, "pp": 20,
        "makes_contact": True,
    },
    "fishious-rend": {
        "name": "Fishious Rend", "type": "Water", "category": "physical", "base_power": 85, "accuracy": 1.0, "pp": 10,
        "makes_contact": True,
    },
    "bolt-beak": {
        "name": "Bolt Beak", "type": "Electric", "category": "physical", "base_power": 85, "accuracy": 1.0, "pp": 10,
        "makes_contact": True,
    },
    "thief": {
        "name": "Thief", "type": "Dark", "category": "physical", "base_power": 60, "accuracy": 1.0, "pp": 25,
        "makes_contact": True,
    },
    "covet": {
        "name": "Covet", "type": "Normal", "category": "physical", "base_power": 60, "accuracy": 1.0, "pp": 25,
        "makes_contact": True,
    },
    "trick": {
        "name": "Trick", "type": "Psychic", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
    },
    "switcheroo": {
        "name": "Switcheroo", "type": "Dark", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
    },
    "incinerate": {
        "name": "Incinerate", "type": "Fire", "category": "special", "base_power": 60, "accuracy": 1.0, "pp": 15,
    },
    "bug-bite": {
        "name": "Bug Bite", "type": "Bug", "category": "physical", "base_power": 60, "accuracy": 1.0, "pp": 20,
        "makes_contact": True,
    },
    "pluck": {
        "name": "Pluck", "type": "Flying", "category": "physical", "base_power": 60, "accuracy": 1.0, "pp": 20,
        "makes_contact": True,
    },
    "brine": {
        "name": "Brine", "type": "Water", "category": "special", "base_power": 65, "accuracy": 1.0, "pp": 10,
    },
    "return": {
        "name": "Return", "type": "Normal", "category": "physical", "base_power": 102, "accuracy": 1.0, "pp": 20,
        "makes_contact": True,
    },
    "frustration": {
        "name": "Frustration", "type": "Normal", "category": "physical", "base_power": 102, "accuracy": 1.0, "pp": 20,
        "makes_contact": True,
    },
    "psystrike": {
        "name": "Psystrike", "type": "Psychic", "category": "special", "base_power": 100, "accuracy": 1.0, "pp": 10,
        "override_defensive_stat": "def",
    },
    "secret-sword": {
        "name": "Secret Sword", "type": "Fighting", "category": "special", "base_power": 85, "accuracy": 1.0, "pp": 10,
        "override_defensive_stat": "def",
    },
    "sacred-sword": {
        "name": "Sacred Sword", "type": "Fighting", "category": "physical", "base_power": 90, "accuracy": 1.0, "pp": 15,
        "makes_contact": True, "ignore_defensive_boosts": True,
    },
    "darkest-lariat": {
        "name": "Darkest Lariat", "type": "Dark", "category": "physical", "base_power": 85, "accuracy": 1.0, "pp": 10,
        "makes_contact": True, "ignore_defensive_boosts": True,
    },
    "wicked-blow": {
        "name": "Wicked Blow", "type": "Dark", "category": "physical", "base_power": 75, "accuracy": 1.0, "pp": 5,
        "makes_contact": True, "crit_ratio": 4,
    },
    "surging-strikes": {
        "name": "Surging Strikes", "type": "Water", "category": "physical", "base_power": 25, "accuracy": 1.0, "pp": 5,
        "makes_contact": True, "multi_hit": (3, 3), "crit_ratio": 4,
    },
    "flower-trick": {
        "name": "Flower Trick", "type": "Grass", "category": "physical", "base_power": 70, "accuracy": 1.0, "never_miss": True, "pp": 10,
        "crit_ratio": 4,
    },
    "frost-breath": {
        "name": "Frost Breath", "type": "Ice", "category": "special", "base_power": 60, "accuracy": 0.90, "pp": 10,
        "crit_ratio": 4,
    },
    "triple-axel": {
        "name": "Triple Axel", "type": "Ice", "category": "physical", "base_power": 20, "accuracy": 0.90, "pp": 10,
        "makes_contact": True, "multi_hit": (3, 3),
    },
    "population-bomb": {
        "name": "Population Bomb", "type": "Normal", "category": "physical", "base_power": 20, "accuracy": 0.90, "pp": 10,
        "makes_contact": True, "multi_hit": (10, 10),
    },
    "dragon-darts": {
        "name": "Dragon Darts", "type": "Dragon", "category": "physical", "base_power": 50, "accuracy": 1.0, "pp": 10,
        "multi_hit": (2, 2),
    },
    "dual-wingbeat": {
        "name": "Dual Wingbeat", "type": "Flying", "category": "physical", "base_power": 40, "accuracy": 0.90, "pp": 10,
        "makes_contact": True, "multi_hit": (2, 2),
    },
    "bonemerang": {
        "name": "Bonemerang", "type": "Ground", "category": "physical", "base_power": 50, "accuracy": 0.90, "pp": 10,
        "multi_hit": (2, 2),
    },
    "double-kick": {
        "name": "Double Kick", "type": "Fighting", "category": "physical", "base_power": 30, "accuracy": 1.0, "pp": 30,
        "makes_contact": True, "multi_hit": (2, 2),
    },
    "explosion": {
        "name": "Explosion", "type": "Normal", "category": "physical", "base_power": 250, "accuracy": 1.0, "pp": 5,
        "self_faint": True,
    },
    "self-destruct": {
        "name": "Self-Destruct", "type": "Normal", "category": "physical", "base_power": 200, "accuracy": 1.0, "pp": 5,
        "self_faint": True,
    },
    "misty-explosion": {
        "name": "Misty Explosion", "type": "Fairy", "category": "special", "base_power": 100, "accuracy": 1.0, "pp": 5,
        "self_faint": True,
    },
    "memento": {
        "name": "Memento", "type": "Dark", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "boosts": {"atk": -2, "spa": -2}, "self_faint": True,
    },
    "healing-wish": {
        "name": "Healing Wish", "type": "Psychic", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "self_faint": True,
    },
    "lunar-dance": {
        "name": "Lunar Dance", "type": "Psychic", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "self_faint": True,
    },
    "mind-blown": {
        "name": "Mind Blown", "type": "Fire", "category": "special", "base_power": 150, "accuracy": 1.0, "pp": 5,
    },
    "steel-beam": {
        "name": "Steel Beam", "type": "Steel", "category": "special", "base_power": 140, "accuracy": 0.95, "pp": 5,
    },
    "chloroblast": {
        "name": "Chloroblast", "type": "Grass", "category": "special", "base_power": 150, "accuracy": 0.95, "pp": 5,
    },
    "v-create": {
        "name": "V-create", "type": "Fire", "category": "physical", "base_power": 180, "accuracy": 0.95, "pp": 5,
        "makes_contact": True, "self_boosts": {"def": -1, "spd": -1, "spe": -1},
    },
    "superpower": {
        "name": "Superpower", "type": "Fighting", "category": "physical", "base_power": 120, "accuracy": 1.0, "pp": 5,
        "makes_contact": True, "self_boosts": {"atk": -1, "def": -1},
    },
    "headlong-rush": {
        "name": "Headlong Rush", "type": "Ground", "category": "physical", "base_power": 120, "accuracy": 1.0, "pp": 5,
        "makes_contact": True, "self_boosts": {"def": -1, "spd": -1},
    },
    "armor-cannon": {
        "name": "Armor Cannon", "type": "Fire", "category": "special", "base_power": 120, "accuracy": 1.0, "pp": 5,
        "self_boosts": {"def": -1, "spd": -1},
    },
    "make-it-rain": {
        "name": "Make It Rain", "type": "Steel", "category": "special", "base_power": 120, "accuracy": 1.0, "pp": 5,
        "self_boosts": {"spa": -1},
    },
    "fleur-cannon": {
        "name": "Fleur Cannon", "type": "Fairy", "category": "special", "base_power": 130, "accuracy": 0.90, "pp": 5,
        "self_boosts": {"spa": -2},
    },
    "psycho-boost": {
        "name": "Psycho Boost", "type": "Psychic", "category": "special", "base_power": 140, "accuracy": 0.90, "pp": 5,
        "self_boosts": {"spa": -2},
    },
    "clanging-scales": {
        "name": "Clanging Scales", "type": "Dragon", "category": "special", "base_power": 110, "accuracy": 1.0, "pp": 5,
        "sound_based": True, "self_boosts": {"def": -1},
    },
    "dragon-ascent": {
        "name": "Dragon Ascent", "type": "Flying", "category": "physical", "base_power": 120, "accuracy": 1.0, "pp": 5,
        "makes_contact": True, "self_boosts": {"def": -1, "spd": -1},
    },
    "hammer-arm": {
        "name": "Hammer Arm", "type": "Fighting", "category": "physical", "base_power": 100, "accuracy": 0.90, "pp": 10,
        "makes_contact": True, "self_boosts": {"spe": -1},
    },
    "head-smash": {
        "name": "Head Smash", "type": "Rock", "category": "physical", "base_power": 150, "accuracy": 0.80, "pp": 5,
        "recoil_percent": 0.50, "makes_contact": True,
    },
    "volt-tackle": {
        "name": "Volt Tackle", "type": "Electric", "category": "physical", "base_power": 120, "accuracy": 1.0, "pp": 15,
        "recoil_percent": 0.33, "makes_contact": True, "secondary": {"chance": 0.10, "status": "PAR"},
    },
    "high-jump-kick": {
        "name": "High Jump Kick", "type": "Fighting", "category": "physical", "base_power": 130, "accuracy": 0.90, "pp": 10,
        "makes_contact": True,
    },
    "jump-kick": {
        "name": "Jump Kick", "type": "Fighting", "category": "physical", "base_power": 100, "accuracy": 0.95, "pp": 10,
        "makes_contact": True,
    },
    "fly": {
        "name": "Fly", "type": "Flying", "category": "physical", "base_power": 90, "accuracy": 0.95, "pp": 15,
        "makes_contact": True, "two_turn": "fly",
    },
    "dig": {
        "name": "Dig", "type": "Ground", "category": "physical", "base_power": 80, "accuracy": 1.0, "pp": 10,
        "makes_contact": True, "two_turn": "dig",
    },
    "dive": {
        "name": "Dive", "type": "Water", "category": "physical", "base_power": 80, "accuracy": 1.0, "pp": 10,
        "makes_contact": True, "two_turn": "dive",
    },
    "bounce": {
        "name": "Bounce", "type": "Flying", "category": "physical", "base_power": 85, "accuracy": 0.85, "pp": 5,
        "makes_contact": True, "two_turn": "bounce", "secondary": {"chance": 0.30, "status": "PAR"},
    },
    "phantom-force": {
        "name": "Phantom Force", "type": "Ghost", "category": "physical", "base_power": 90, "accuracy": 1.0, "pp": 10,
        "makes_contact": True, "two_turn": "phantom", "bypasses_protect": True,
    },
    "shadow-force": {
        "name": "Shadow Force", "type": "Ghost", "category": "physical", "base_power": 120, "accuracy": 1.0, "pp": 5,
        "makes_contact": True, "two_turn": "phantom", "bypasses_protect": True,
    },
    "solar-beam": {
        "name": "Solar Beam", "type": "Grass", "category": "special", "base_power": 120, "accuracy": 1.0, "pp": 10,
        "two_turn": "solar",
    },
    "solar-blade": {
        "name": "Solar Blade", "type": "Grass", "category": "physical", "base_power": 125, "accuracy": 1.0, "pp": 10,
        "makes_contact": True, "two_turn": "solar",
    },
    "meteor-beam": {
        "name": "Meteor Beam", "type": "Rock", "category": "special", "base_power": 120, "accuracy": 0.90, "pp": 10,
        "two_turn": "meteor_beam",
    },
    "electro-shot": {
        "name": "Electro Shot", "type": "Electric", "category": "special", "base_power": 130, "accuracy": 1.0, "pp": 10,
        "two_turn": "electro_shot",
    },
    "geomancy": {
        "name": "Geomancy", "type": "Fairy", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "two_turn": "geomancy",
    },
    "skull-bash": {
        "name": "Skull Bash", "type": "Normal", "category": "physical", "base_power": 130, "accuracy": 1.0, "pp": 10,
        "makes_contact": True, "two_turn": "skull_bash",
    },
    "thrash": {
        "name": "Thrash", "type": "Normal", "category": "physical", "base_power": 120, "accuracy": 1.0, "pp": 10,
        "makes_contact": True, "rampage": True,
    },
    "petal-dance": {
        "name": "Petal Dance", "type": "Grass", "category": "special", "base_power": 120, "accuracy": 1.0, "pp": 10,
        "makes_contact": True, "rampage": True,
    },
    "raging-fury": {
        "name": "Raging Fury", "type": "Fire", "category": "physical", "base_power": 120, "accuracy": 1.0, "pp": 10,
        "rampage": True,
    },
    "feint": {
        "name": "Feint", "type": "Normal", "category": "physical", "base_power": 30, "accuracy": 1.0, "priority": 2, "pp": 10,
        "bypasses_protect": True,
    },
    "hyperspace-hole": {
        "name": "Hyperspace Hole", "type": "Psychic", "category": "special", "base_power": 80, "accuracy": 1.0, "never_miss": True, "pp": 5,
        "bypasses_protect": True,
    },
    "hyperspace-fury": {
        "name": "Hyperspace Fury", "type": "Dark", "category": "physical", "base_power": 100, "accuracy": 1.0, "never_miss": True, "pp": 5,
        "bypasses_protect": True, "self_boosts": {"def": -1},
    },
    "kings-shield": {
        "name": "King's Shield", "type": "Steel", "category": "status", "base_power": 0, "accuracy": 1.0, "priority": 4, "pp": 10,
        "volatile_status": "protect",
    },
    "spiky-shield": {
        "name": "Spiky Shield", "type": "Grass", "category": "status", "base_power": 0, "accuracy": 1.0, "priority": 4, "pp": 10,
        "volatile_status": "protect",
    },
    "baneful-bunker": {
        "name": "Baneful Bunker", "type": "Poison", "category": "status", "base_power": 0, "accuracy": 1.0, "priority": 4, "pp": 10,
        "volatile_status": "protect",
    },
    "obstruct": {
        "name": "Obstruct", "type": "Dark", "category": "status", "base_power": 0, "accuracy": 1.0, "priority": 4, "pp": 10,
        "volatile_status": "protect",
    },
    "silk-trap": {
        "name": "Silk Trap", "type": "Bug", "category": "status", "base_power": 0, "accuracy": 1.0, "priority": 4, "pp": 10,
        "volatile_status": "protect",
    },
    "burning-bulwark": {
        "name": "Burning Bulwark", "type": "Fire", "category": "status", "base_power": 0, "accuracy": 1.0, "priority": 4, "pp": 10,
        "volatile_status": "protect",
    },
    "pain-split": {
        "name": "Pain Split", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "never_miss": True, "pp": 20,
    },
    "wish": {
        "name": "Wish", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
    },
    "heal-bell": {
        "name": "Heal Bell", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 5,
        "sound_based": True,
    },
    "aromatherapy": {
        "name": "Aromatherapy", "type": "Grass", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 5,
    },
    "moonlight": {
        "name": "Moonlight", "type": "Fairy", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 5,
        "heal_fraction": 0.50,
    },
    "morning-sun": {
        "name": "Morning Sun", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 5,
        "heal_fraction": 0.50,
    },
    "encore": {
        "name": "Encore", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 5,
        "volatile_status": "encore",
    },
    "yawn": {
        "name": "Yawn", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 10,
        "volatile_status": "yawn",
    },
    "destiny-bond": {
        "name": "Destiny Bond", "type": "Ghost", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 5,
        "volatile_status": "destiny_bond",
    },
    "perish-song": {
        "name": "Perish Song", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 5,
        "sound_based": True,
    },
    "focus-energy": {
        "name": "Focus Energy", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 30,
        "volatile_status": "focus_energy",
    },
    "nuzzle": {
        "name": "Nuzzle", "type": "Electric", "category": "physical", "base_power": 20, "accuracy": 1.0, "pp": 20,
        "makes_contact": True, "secondary": {"chance": 1.0, "status": "PAR"},
    },
    "boomburst": {
        "name": "Boomburst", "type": "Normal", "category": "special", "base_power": 140, "accuracy": 1.0, "pp": 10,
        "sound_based": True,
    },
    "snarl": {
        "name": "Snarl", "type": "Dark", "category": "special", "base_power": 55, "accuracy": 0.95, "pp": 15,
        "sound_based": True, "secondary": {"chance": 1.0, "boosts": {"spa": -1}},
    },
    "mystical-fire": {
        "name": "Mystical Fire", "type": "Fire", "category": "special", "base_power": 75, "accuracy": 1.0, "pp": 10,
        "secondary": {"chance": 1.0, "boosts": {"spa": -1}},
    },
    "icy-wind": {
        "name": "Icy Wind", "type": "Ice", "category": "special", "base_power": 55, "accuracy": 0.95, "pp": 15,
        "secondary": {"chance": 1.0, "boosts": {"spe": -1}},
    },
    "salt-cure": {
        "name": "Salt Cure", "type": "Rock", "category": "physical", "base_power": 40, "accuracy": 1.0, "pp": 15,
        "volatile_status": "salt_cure",
    },
    "leech-life": {
        "name": "Leech Life", "type": "Bug", "category": "physical", "base_power": 80, "accuracy": 1.0, "pp": 10,
        "drain_percent": 0.50, "makes_contact": True,
    },
    "horn-leech": {
        "name": "Horn Leech", "type": "Grass", "category": "physical", "base_power": 75, "accuracy": 1.0, "pp": 10,
        "drain_percent": 0.50, "makes_contact": True,
    },
    "bitter-blade": {
        "name": "Bitter Blade", "type": "Fire", "category": "physical", "base_power": 90, "accuracy": 1.0, "pp": 10,
        "drain_percent": 0.50, "makes_contact": True,
    },
    "iron-tail": {
        "name": "Iron Tail", "type": "Steel", "category": "physical", "base_power": 100, "accuracy": 0.75, "pp": 15,
        "makes_contact": True, "secondary": {"chance": 0.30, "boosts": {"def": -1}},
    },
    "slam": {
        "name": "Slam", "type": "Normal", "category": "physical", "base_power": 80, "accuracy": 0.75, "pp": 20,
        "makes_contact": True,
    },
    "wing-attack": {
        "name": "Wing Attack", "type": "Flying", "category": "physical", "base_power": 60, "accuracy": 1.0, "pp": 35,
        "makes_contact": True,
    },
    "struggle": {
        "name": "Struggle", "type": "Normal", "category": "physical", "base_power": 50, "accuracy": 1.0, "never_miss": True, "pp": 1,
        "makes_contact": True,
    },
    "splash": {
        "name": "Splash", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0, "pp": 40,
    },
}

_AILMENT_TO_STATUS = {
    "burn": "BRN",
    "paralysis": "PAR",
    "sleep": "SLP",
    "poison": "PSN",
    "bad-poison": "TOX",
    "freeze": "FRZ",
}

_AILMENT_TO_VOLATILE = {
    "confusion": "confusion",
    "leech-seed": "leech_seed",
    "trap": "partially_trapped",
}

_STAT_NAME_MAP = {
    "attack": "atk",
    "defense": "def",
    "special-attack": "spa",
    "special-defense": "spd",
    "speed": "spe",
    "accuracy": "accuracy",
    "evasion": "evasion",
}


_SELF_STAT_DROP_MOVES = {
    "overheat", "draco-meteor", "leaf-storm", "psycho-boost", "fleur-cannon",
    "close-combat", "superpower", "v-create", "headlong-rush", "armor-cannon",
    "make-it-rain", "hammer-arm", "ice-hammer", "clanging-scales", "dragon-ascent",
    "hyperspace-fury", "spin-out", "scale-shot", "curse", "shell-smash",
}

_SOUND_MOVES = {
    "hyper-voice", "bug-buzz", "boomburst", "torch-song", "clanging-scales",
    "sparkling-aria", "overdrive", "uproar", "parting-shot", "perish-song",
    "roar", "sing", "growl", "snarl", "alluring-voice", "psychic-noise",
    "disarming-voice", "relic-song", "chatter", "round", "echoed-voice",
    "metal-sound", "screech", "heal-bell", "supersonic", "grass-whistle",
    "noble-roar", "confide", "eerie-spell", "snore", "howl",
}

_SELF_FAINT_MOVES = {
    "explosion", "self-destruct", "misty-explosion", "memento",
    "healing-wish", "lunar-dance", "final-gambit",
}

_PROTECT_BYPASS_MOVES = {
    "feint", "hyperspace-hole", "hyperspace-fury", "phantom-force", "shadow-force",
}


def _parse_pokeapi_move_payload(clean_slug: str, data: dict) -> dict:
    """
    Parsea el payload JSON oficial de PokeAPI v2/move/<slug> siguiendo reglas de Showdown:
    - Distingue correctamente self_boosts (ej. Overheat/Close Combat) vs drops al objetivo.
    - Respeta ailment_chance==0 en damage+ailment (100% garantizado en PokeAPI).
    - Respeta stat_chance==0 en damage+lower (100% garantizado en PokeAPI).
    - Detecta OHKO, sonido, contacto, self_faint y bypass de Protect.
    """
    move_type = ((data.get("type") or {}).get("name") or "normal").capitalize()
    category = ((data.get("damage_class") or {}).get("name") or "physical").lower()
    power = int(data.get("power") or 0)
    raw_acc = data.get("accuracy")
    never_miss = raw_acc is None and category != "status"
    accuracy = float(raw_acc) / 100.0 if raw_acc is not None else 1.0
    priority = int(data.get("priority") or 0)
    pp = int(data.get("pp") or 15)
    target_name = ((data.get("target") or {}).get("name") or "selected-pokemon").lower()

    meta = data.get("meta") or {}
    meta_cat = ((meta.get("category") or {}).get("name") or "").lower()
    drain = int(meta.get("drain") or 0)
    drain_pct = drain / 100.0 if drain > 0 else 0.0
    recoil_pct = abs(drain) / 100.0 if drain < 0 else 0.0
    healing = int(meta.get("healing") or 0)
    heal_fraction = healing / 100.0 if healing > 0 else 0.0
    crit_rate = int(meta.get("crit_rate") or 0)
    crit_ratio = 1 + max(0, crit_rate)

    min_hits = meta.get("min_hits")
    max_hits = meta.get("max_hits")
    multi_hit = (int(min_hits), int(max_hits)) if min_hits and max_hits else None

    ailment_name = ((meta.get("ailment") or {}).get("name") or "none").lower()
    ailment_chance = int(meta.get("ailment_chance") or 0)
    flinch_chance = int(meta.get("flinch_chance") or 0)
    stat_chance = int(meta.get("stat_chance") or 0)

    stat_changes_raw = data.get("stat_changes") or []
    parsed_boosts: Dict[str, int] = {}
    for sc in stat_changes_raw:
        st_name = ((sc.get("stat") or {}).get("name") or "").lower()
        mapped_stat = _STAT_NAME_MAP.get(st_name)
        change_val = int(sc.get("change") or 0)
        if mapped_stat and change_val != 0:
            parsed_boosts[mapped_stat] = change_val

    target_status = None
    volatile_status = None
    boosts = None
    self_boosts = None
    secondary: Dict[str, Any] = {}
    fixed_damage = "ohko" if meta_cat == "ohko" else None

    is_self_target = target_name in (
        "user", "users-field", "user-and-allies", "user-or-ally", "all-allies", "specific-move"
    )
    has_positive_boosts = any(v > 0 for v in parsed_boosts.values())

    if category == "status":
        if ailment_name in _AILMENT_TO_STATUS:
            target_status = _AILMENT_TO_STATUS[ailment_name]
        elif ailment_name in _AILMENT_TO_VOLATILE:
            volatile_status = _AILMENT_TO_VOLATILE[ailment_name]
        if parsed_boosts:
            if is_self_target or (has_positive_boosts and clean_slug not in ("swagger", "flatter", "decorate")):
                self_boosts = parsed_boosts
            else:
                boosts = parsed_boosts
    else:
        # Ataque con daño: revisar efectos secundarios
        eff_ailment_chance = (
            1.0 if (ailment_chance == 0 and meta_cat == "damage+ailment" and ailment_name != "none")
            else (ailment_chance / 100.0)
        )
        if ailment_name in _AILMENT_TO_STATUS and eff_ailment_chance > 0:
            secondary["chance"] = eff_ailment_chance
            secondary["status"] = _AILMENT_TO_STATUS[ailment_name]
        elif ailment_name in _AILMENT_TO_VOLATILE and eff_ailment_chance > 0:
            secondary["chance"] = eff_ailment_chance
            secondary["volatile_status"] = _AILMENT_TO_VOLATILE[ailment_name]

        if flinch_chance > 0:
            secondary["chance"] = max(secondary.get("chance", 0.0), flinch_chance / 100.0)
            secondary["flinch"] = True

        if parsed_boosts:
            affects_self = (
                is_self_target
                or meta_cat == "damage+raise"
                or has_positive_boosts
                or clean_slug in _SELF_STAT_DROP_MOVES
            )
            if affects_self:
                if stat_chance in (0, 100):
                    self_boosts = parsed_boosts
                else:
                    secondary["chance"] = max(secondary.get("chance", 0.0), stat_chance / 100.0)
                    secondary["self_boosts"] = parsed_boosts
            else:
                eff_stat_chance = (
                    1.0 if (stat_chance == 0 and meta_cat == "damage+lower")
                    else (stat_chance / 100.0)
                )
                if eff_stat_chance > 0:
                    secondary["chance"] = max(secondary.get("chance", 0.0), eff_stat_chance)
                    secondary["boosts"] = parsed_boosts

    display_name = clean_slug.replace("-", " ").title()
    name_es = ""
    desc_es = ""
    for n_entry in data.get("names", []):
        lang = (n_entry.get("language") or {}).get("name")
        if lang == "en" and n_entry.get("name"):
            display_name = n_entry["name"]
        elif lang == "es" and n_entry.get("name"):
            name_es = n_entry["name"]

    for f_entry in reversed(data.get("flavor_text_entries", [])):
        lang = (f_entry.get("language") or {}).get("name")
        if lang == "es" and f_entry.get("flavor_text"):
            desc_es = " ".join(str(f_entry["flavor_text"]).replace("\n", " ").replace("\f", " ").split())
            break

    result: Dict[str, Any] = {
        "slug": clean_slug,
        "name": display_name,
        "name_es": name_es,
        "desc_es": desc_es,
        "type": move_type,
        "category": category,
        "base_power": power,
        "accuracy": accuracy,
        "never_miss": never_miss,
        "priority": priority,
        "pp": pp,
        "drain_percent": drain_pct,
        "recoil_percent": recoil_pct,
        "heal_fraction": heal_fraction,
        "crit_ratio": crit_ratio,
        "makes_contact": category == "physical" and clean_slug not in ("earthquake", "rock-slide", "stone-edge", "explosion", "self-destruct", "fissure", "icicle-crash", "rock-blast", "bullet-seed", "gunk-shot", "razor-leaf", "bonemerang", "dragon-darts", "sacred-fire", "salt-cure", "bulldoze", "rock-tomb", "precipice-blades", "diamond-storm"),
    }
    if multi_hit:
        result["multi_hit"] = multi_hit
    if boosts:
        result["boosts"] = boosts
    if self_boosts:
        result["self_boosts"] = self_boosts
    if target_status:
        result["target_status"] = target_status
    if volatile_status:
        result["volatile_status"] = volatile_status
    if secondary:
        result["secondary"] = secondary
    if fixed_damage:
        result["fixed_damage"] = fixed_damage
    if clean_slug in _SOUND_MOVES:
        result["sound_based"] = True
    if clean_slug in _SELF_FAINT_MOVES:
        result["self_faint"] = True
    if clean_slug in _PROTECT_BYPASS_MOVES:
        result["bypasses_protect"] = True
    return result


def fetch_move_from_pokeapi(slug: str) -> Optional[dict]:
    """
    Consulta PokeAPI para obtener los datos oficiales de combate de un movimiento,
    incluyendo efectos secundarios, probabilidades de estado, retroceso (flinch),
    cambios de estadísticas, curación, crítico y multi-hit.
    """
    clean_slug = slug.strip().lower().replace(" ", "-")
    if not clean_slug:
        return None

    url = f"https://pokeapi.co/api/v2/move/{urllib.parse.quote(clean_slug)}"
    try:
        ctx = ssl.create_default_context()
        req = urllib.request.Request(url, headers={"User-Agent": "DraftPrimeApp/1.0"})
        with urllib.request.urlopen(req, context=ctx, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return _parse_pokeapi_move_payload(clean_slug, data)
    except Exception:
        return None


def _build_inferred_move_dict(slug: str, clean_name: str, fallback_type: str = "Normal") -> dict:
    """Construye un diccionario de movimiento por inferencia si no se encuentra en ninguna fuente."""
    is_status = any(
        k in slug
        for k in [
            "dance", "spore", "wave", "powder", "toxic", "protect",
            "substitute", "mind", "growth", "curse", "rest", "roost",
            "recover", "synthesis", "taunt", "stealth-rock", "spikes", "defog"
        ]
    )
    cat = "status" if is_status else "physical"
    power = 0 if is_status else 80
    return {
        "slug": slug or "tackle",
        "name": clean_name or "Tackle",
        "type": fallback_type.capitalize(),
        "category": cat,
        "base_power": power,
        "accuracy": 1.0,
        "priority": 0,
        "pp": 15,
        "drain_percent": 0.0,
        "recoil_percent": 0.0,
    }


def _merge_popular_and_effect_data(base_dict: dict, slug: str) -> dict:
    """Combina los datos base de la DB con effect_data y con POPULAR_MOVES para preservar todos los efectos."""
    from backend.engine.pkmn_ai_engine.core.text_es import get_move_text_es
    popular = dict(POPULAR_MOVES.get(slug, {}))
    merged = dict(popular)
    for k, v in base_dict.items():
        if v is not None and k != "effect_data":
            merged[k] = v
    effect_data = base_dict.get("effect_data")
    if isinstance(effect_data, dict):
        for k, v in effect_data.items():
            if v is not None:
                merged[k] = v
    # Garantizar que los efectos clave de POPULAR_MOVES nunca se pierdan si effect_data estaba vacío
    for eff_key in (
        "self_boosts", "boosts", "secondary", "target_status", "volatile_status",
        "weather", "terrain", "pseudo_weather", "side_condition", "hazard_clear",
        "self_switch", "force_switch", "heal_fraction", "crit_ratio", "multi_hit",
        "drain_percent", "recoil_percent", "override_defensive_stat", "override_offensive_stat",
        "must_recharge", "makes_contact", "never_miss", "fixed_damage", "self_faint",
        "two_turn", "rampage", "bypasses_protect", "sound_based",
        "ignore_defensive_boosts", "use_target_atk",
    ):
        if not merged.get(eff_key) and popular.get(eff_key):
            merged[eff_key] = popular[eff_key]

    merged["id"] = base_dict.get("slug") or base_dict.get("id") or slug
    es_info = get_move_text_es(merged.get("name") or slug)
    if es_info.get("es"):
        merged["name_es"] = es_info["es"]
    elif not merged.get("name_es"):
        merged["name_es"] = merged.get("name") or slug
    # Priorizar siempre la descripción competitiva shortDesc de Pokémon Showdown
    if es_info.get("desc"):
        merged["desc_es"] = es_info["desc"]
    return merged


def ensure_move_in_db(
    move_name_or_dict: Any,
    fallback_type: str = "Normal",
    sync_db: bool = True
) -> MoveState:
    """
    Verifica si un movimiento está en la tabla 'pokemon_moves' de Supabase.
    Si no está, obtiene sus datos de combate (catálogo Showdown o PokeAPI) y lo inserta en la tabla.
    """
    if isinstance(move_name_or_dict, dict):
        if "base_power" in move_name_or_dict or "category" in move_name_or_dict:
            slug_key = str(move_name_or_dict.get("id") or move_name_or_dict.get("slug") or move_name_or_dict.get("name") or "tackle").lower().replace("'", "").replace("’", "").replace(" ", "-")
            enriched = _merge_popular_and_effect_data(move_name_or_dict, slug_key)
            ms = MoveState.from_dict(enriched)
            if sync_db:
                try:
                    from backend.database import get_pokemon_move_from_db, save_pokemon_move_to_db
                    if not get_pokemon_move_from_db(ms.id):
                        save_pokemon_move_to_db({**ms.to_dict(), "slug": ms.id})
                except Exception:
                    pass
            return ms
        raw_name = move_name_or_dict.get("name", "")
    else:
        raw_name = str(move_name_or_dict or "")

    clean_name = raw_name.replace("MT ", "").replace("MO ", "").strip()
    slug = clean_name.lower().replace("'", "").replace("’", "").replace(" ", "-")
    if not slug:
        slug = "tackle"
        clean_name = "Tackle"

    # 1. Consultar si ya existe en la tabla de base de datos (Supabase / Caché local)
    if sync_db:
        try:
            from backend.database import get_pokemon_move_from_db, save_pokemon_move_to_db
            existing = get_pokemon_move_from_db(slug)
            if existing:
                eff = existing.get("effect_data")
                has_eff_mechanics = isinstance(eff, dict) and any(
                    eff.get(k) for k in ("self_boosts", "boosts", "secondary", "target_status", "volatile_status", "heal_fraction", "weather", "terrain", "side_condition")
                )
                if not has_eff_mechanics and slug not in POPULAR_MOVES:
                    fresh = fetch_move_from_pokeapi(slug)
                    if fresh:
                        existing = {**existing, **fresh}
                        save_pokemon_move_to_db(existing)
                merged = _merge_popular_and_effect_data(existing, slug)
                return MoveState.from_dict(merged)
        except Exception:
            pass

    # 2. Si no está en la tabla, obtener sus datos de combate
    move_dict: Optional[dict] = None

    if slug in POPULAR_MOVES:
        d = POPULAR_MOVES[slug]
        move_dict = {"slug": slug, "id": slug, **d}
    else:
        move_dict = fetch_move_from_pokeapi(slug)

    if not move_dict:
        move_dict = _build_inferred_move_dict(slug, clean_name, fallback_type)

    from backend.engine.pkmn_ai_engine.core.text_es import get_move_text_es
    es_info = get_move_text_es(move_dict.get("name") or slug)
    if es_info.get("es"):
        move_dict["name_es"] = es_info["es"]
    if es_info.get("desc"):
        move_dict["desc_es"] = es_info["desc"]

    # 3. Guardar el nuevo movimiento en la tabla 'pokemon_moves' de Supabase
    if sync_db:
        try:
            from backend.database import save_pokemon_move_to_db
            save_pokemon_move_to_db(move_dict)
        except Exception:
            pass

    return MoveState.from_dict(move_dict)


def ensure_moves_registered(move_names: List[Any], fallback_type: str = "Normal") -> List[MoveState]:
    """
    Verifica una lista de movimientos asignados a un Pokémon y registra en la base de datos
    aquellos que aún no existan.
    """
    results: List[MoveState] = []
    for m in move_names:
        if m:
            results.append(ensure_move_in_db(m, fallback_type=fallback_type, sync_db=True))
    return results


def resolve_move(move_name_or_dict: Any, fallback_type: str = "Normal", sync_db: bool = False) -> MoveState:
    """
    Convierte cualquier nombre de movimiento (string o dict) en un MoveState completo.
    Si ya viene como diccionario completo o está en POPULAR_MOVES, resuelve en memoria
    sin bloquear el event loop; si es un nombre desconocido, consulta Supabase/PokeAPI y lo registra.
    """
    if isinstance(move_name_or_dict, dict):
        if "base_power" in move_name_or_dict or "category" in move_name_or_dict:
            return ensure_move_in_db(move_name_or_dict, fallback_type=fallback_type, sync_db=sync_db)
        raw_name = move_name_or_dict.get("id") or move_name_or_dict.get("slug") or move_name_or_dict.get("name") or ""
    else:
        raw_name = str(move_name_or_dict or "")
    clean_slug = raw_name.replace("MT ", "").replace("MO ", "").strip().lower().replace("'", "").replace("’", "").replace(" ", "-")
    should_sync = sync_db or (clean_slug not in POPULAR_MOVES)
    return ensure_move_in_db(move_name_or_dict, fallback_type=fallback_type, sync_db=should_sync)
