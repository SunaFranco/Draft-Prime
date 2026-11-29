"""
backend/engine/pkmn_ai_engine/presets.py
Equipos prefabricados de Entrenadores PVE (Líderes de Gimnasio y Campeones).
Totalmente balanceados para combates 6v6 Singles con Megaevolución.
"""

from typing import List, Dict, Any

PVE_PRESETS: List[Dict[str, Any]] = [
    {
        "id": "brock-rock",
        "name": "Líder Brock",
        "title": "Líder de Gimnasio Plateada",
        "difficulty": "easy",
        "avatar_url": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/trainers/brock.png",
        "description": "Especialista en Pokémon de tipo Roca y Tierra. Resistente y contundente.",
        "team": [
            {
                "species": "Geodude",
                "types": ["Rock", "Ground"],
                "level": 50,
                "stats": {"hp": 40, "atk": 80, "def": 100, "spa": 30, "spd": 30, "spe": 20},
                "weight_kg": 20.0,
                "item": "Hard Stone",
                "moves": [
                    {"name": "Rock Slide", "type": "Rock", "category": "physical", "base_power": 75, "accuracy": 0.90},
                    {"name": "Earthquake", "type": "Ground", "category": "physical", "base_power": 100, "accuracy": 1.0},
                    {"name": "Tackle", "type": "Normal", "category": "physical", "base_power": 40, "accuracy": 1.0},
                    {"name": "Defense Curl", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0},
                ]
            },
            {
                "species": "Onix",
                "types": ["Rock", "Ground"],
                "level": 50,
                "stats": {"hp": 35, "atk": 45, "def": 160, "spa": 30, "spd": 45, "spe": 70},
                "weight_kg": 210.0,
                "item": "Leftovers",
                "moves": [
                    {"name": "Rock Tomb", "type": "Rock", "category": "physical", "base_power": 60, "accuracy": 0.95},
                    {"name": "Slam", "type": "Normal", "category": "physical", "base_power": 80, "accuracy": 0.75},
                    {"name": "Iron Tail", "type": "Steel", "category": "physical", "base_power": 100, "accuracy": 0.75},
                    {"name": "Stealth Rock", "type": "Rock", "category": "status", "base_power": 0, "accuracy": 1.0},
                ]
            },
            {
                "species": "Golem",
                "types": ["Rock", "Ground"],
                "level": 50,
                "stats": {"hp": 80, "atk": 120, "def": 130, "spa": 55, "spd": 65, "spe": 45},
                "weight_kg": 300.0,
                "item": "Muscle Band",
                "moves": [
                    {"name": "Stone Edge", "type": "Rock", "category": "physical", "base_power": 100, "accuracy": 0.80},
                    {"name": "Earthquake", "type": "Ground", "category": "physical", "base_power": 100, "accuracy": 1.0},
                    {"name": "Heavy Slam", "type": "Steel", "category": "physical", "base_power": 0, "accuracy": 1.0},
                    {"name": "Explosion", "type": "Normal", "category": "physical", "base_power": 250, "accuracy": 1.0},
                ]
            },
            {
                "species": "Kabutops",
                "types": ["Rock", "Water"],
                "level": 50,
                "stats": {"hp": 60, "atk": 115, "def": 105, "spa": 65, "spd": 70, "spe": 80},
                "weight_kg": 40.5,
                "item": "Mystic Water",
                "moves": [
                    {"name": "Liquidation", "type": "Water", "category": "physical", "base_power": 85, "accuracy": 1.0},
                    {"name": "Aqua Jet", "type": "Water", "category": "physical", "base_power": 40, "accuracy": 1.0, "priority": 1},
                    {"name": "Stone Edge", "type": "Rock", "category": "physical", "base_power": 100, "accuracy": 0.80},
                    {"name": "Swords Dance", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0},
                ]
            },
            {
                "species": "Omastar",
                "types": ["Rock", "Water"],
                "level": 50,
                "stats": {"hp": 70, "atk": 60, "def": 125, "spa": 115, "spd": 70, "spe": 55},
                "weight_kg": 35.0,
                "item": "Expert Belt",
                "moves": [
                    {"name": "Hydro Pump", "type": "Water", "category": "special", "base_power": 110, "accuracy": 0.80},
                    {"name": "Ancient Power", "type": "Rock", "category": "special", "base_power": 60, "accuracy": 1.0},
                    {"name": "Ice Beam", "type": "Ice", "category": "special", "base_power": 90, "accuracy": 1.0},
                    {"name": "Shell Smash", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0},
                ]
            },
            {
                "species": "Aerodactyl",
                "types": ["Rock", "Flying"],
                "level": 50,
                "stats": {"hp": 80, "atk": 105, "def": 65, "spa": 60, "spd": 75, "spe": 130},
                "weight_kg": 59.0,
                "item": "Aerodactylite",
                "mega_stone": "Aerodactylite",
                "can_mega": True,
                "moves": [
                    {"name": "Stone Edge", "type": "Rock", "category": "physical", "base_power": 100, "accuracy": 0.80},
                    {"name": "Wing Attack", "type": "Flying", "category": "physical", "base_power": 60, "accuracy": 1.0},
                    {"name": "Crunch", "type": "Dark", "category": "physical", "base_power": 80, "accuracy": 1.0},
                    {"name": "Iron Head", "type": "Steel", "category": "physical", "base_power": 80, "accuracy": 1.0},
                ]
            }
        ]
    },
    {
        "id": "cynthia-sinnoh",
        "name": "Campeona Cynthia",
        "title": "Campeona de Sinnoh",
        "difficulty": "hard",
        "avatar_url": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/trainers/cynthia.png",
        "description": "Una de las entrenadoras más temidas. Equipo balanceado, cobertura perfecta y un Lucario devastador.",
        "team": [
            {
                "species": "Spiritomb",
                "types": ["Ghost", "Dark"],
                "level": 50,
                "stats": {"hp": 50, "atk": 92, "def": 108, "spa": 92, "spd": 108, "spe": 35},
                "weight_kg": 108.0,
                "item": "Leftovers",
                "moves": [
                    {"name": "Shadow Ball", "type": "Ghost", "category": "special", "base_power": 80, "accuracy": 1.0},
                    {"name": "Dark Pulse", "type": "Dark", "category": "special", "base_power": 80, "accuracy": 1.0},
                    {"name": "Psychic", "type": "Psychic", "category": "special", "base_power": 90, "accuracy": 1.0},
                    {"name": "Will-O-Wisp", "type": "Fire", "category": "status", "base_power": 0, "accuracy": 0.85},
                ]
            },
            {
                "species": "Roserade",
                "types": ["Grass", "Poison"],
                "level": 50,
                "stats": {"hp": 60, "atk": 70, "def": 65, "spa": 125, "spd": 105, "spe": 90},
                "weight_kg": 14.5,
                "item": "Life Orb",
                "moves": [
                    {"name": "Giga Drain", "type": "Grass", "category": "special", "base_power": 75, "accuracy": 1.0},
                    {"name": "Sludge Bomb", "type": "Poison", "category": "special", "base_power": 90, "accuracy": 1.0},
                    {"name": "Shadow Ball", "type": "Ghost", "category": "special", "base_power": 80, "accuracy": 1.0},
                    {"name": "Dazzling Gleam", "type": "Fairy", "category": "special", "base_power": 80, "accuracy": 1.0},
                ]
            },
            {
                "species": "Togekiss",
                "types": ["Fairy", "Flying"],
                "level": 50,
                "stats": {"hp": 85, "atk": 50, "def": 95, "spa": 120, "spd": 115, "spe": 80},
                "weight_kg": 38.0,
                "item": "King's Rock",
                "moves": [
                    {"name": "Air Slash", "type": "Flying", "category": "special", "base_power": 75, "accuracy": 0.95},
                    {"name": "Dazzling Gleam", "type": "Fairy", "category": "special", "base_power": 80, "accuracy": 1.0},
                    {"name": "Aura Sphere", "type": "Fighting", "category": "special", "base_power": 80, "accuracy": 1.0},
                    {"name": "Thunder Wave", "type": "Electric", "category": "status", "base_power": 0, "accuracy": 0.90},
                ]
            },
            {
                "species": "Milotic",
                "types": ["Water"],
                "level": 50,
                "stats": {"hp": 95, "atk": 60, "def": 79, "spa": 100, "spd": 125, "spe": 81},
                "weight_kg": 162.0,
                "item": "Flame Orb",
                "moves": [
                    {"name": "Scald", "type": "Water", "category": "special", "base_power": 80, "accuracy": 1.0},
                    {"name": "Ice Beam", "type": "Ice", "category": "special", "base_power": 90, "accuracy": 1.0},
                    {"name": "Recover", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0},
                    {"name": "Dragon Pulse", "type": "Dragon", "category": "special", "base_power": 85, "accuracy": 1.0},
                ]
            },
            {
                "species": "Garchomp",
                "types": ["Dragon", "Ground"],
                "level": 50,
                "stats": {"hp": 108, "atk": 130, "def": 95, "spa": 80, "spd": 85, "spe": 102},
                "weight_kg": 95.0,
                "item": "Yache Berry",
                "moves": [
                    {"name": "Dragon Claw", "type": "Dragon", "category": "physical", "base_power": 80, "accuracy": 1.0},
                    {"name": "Earthquake", "type": "Ground", "category": "physical", "base_power": 100, "accuracy": 1.0},
                    {"name": "Stone Edge", "type": "Rock", "category": "physical", "base_power": 100, "accuracy": 0.80},
                    {"name": "Swords Dance", "type": "Normal", "category": "status", "base_power": 0, "accuracy": 1.0},
                ]
            },
            {
                "species": "Lucario",
                "types": ["Fighting", "Steel"],
                "level": 50,
                "stats": {"hp": 70, "atk": 110, "def": 70, "spa": 115, "spd": 70, "spe": 90},
                "weight_kg": 54.0,
                "item": "Lucarionite",
                "mega_stone": "Lucarionite",
                "can_mega": True,
                "moves": [
                    {"name": "Close Combat", "type": "Fighting", "category": "physical", "base_power": 120, "accuracy": 1.0},
                    {"name": "Flash Cannon", "type": "Steel", "category": "special", "base_power": 80, "accuracy": 1.0},
                    {"name": "Extreme Speed", "type": "Normal", "category": "physical", "base_power": 80, "accuracy": 1.0, "priority": 2},
                    {"name": "Aura Sphere", "type": "Fighting", "category": "special", "base_power": 80, "accuracy": 1.0},
                ]
            }
        ]
    },
    {
        "id": "red-kanto",
        "name": "Entrenador Red",
        "title": "Leyenda de Kanto",
        "difficulty": "hard",
        "avatar_url": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/trainers/red.png",
        "description": "El mítico entrenador del Monte Plateado con su Mega Charizard X.",
        "team": [
            {
                "species": "Pikachu",
                "types": ["Electric"],
                "level": 50,
                "stats": {"hp": 35, "atk": 55, "def": 40, "spa": 50, "spd": 50, "spe": 90},
                "weight_kg": 6.0,
                "item": "Light Ball",
                "moves": [
                    {"name": "Volt Tackle", "type": "Electric", "category": "physical", "base_power": 120, "accuracy": 1.0},
                    {"name": "Iron Tail", "type": "Steel", "category": "physical", "base_power": 100, "accuracy": 0.75},
                    {"name": "Quick Attack", "type": "Normal", "category": "physical", "base_power": 40, "accuracy": 1.0, "priority": 1},
                    {"name": "Thunder Wave", "type": "Electric", "category": "status", "base_power": 0, "accuracy": 0.90},
                ]
            },
            {
                "species": "Lapras",
                "types": ["Water", "Ice"],
                "level": 50,
                "stats": {"hp": 130, "atk": 85, "def": 80, "spa": 85, "spd": 95, "spe": 60},
                "weight_kg": 220.0,
                "item": "Leftovers",
                "moves": [
                    {"name": "Surf", "type": "Water", "category": "special", "base_power": 90, "accuracy": 1.0},
                    {"name": "Ice Beam", "type": "Ice", "category": "special", "base_power": 90, "accuracy": 1.0},
                    {"name": "Thunderbolt", "type": "Electric", "category": "special", "base_power": 90, "accuracy": 1.0},
                    {"name": "Body Slam", "type": "Normal", "category": "physical", "base_power": 85, "accuracy": 1.0},
                ]
            },
            {
                "species": "Snorlax",
                "types": ["Normal"],
                "level": 50,
                "stats": {"hp": 160, "atk": 110, "def": 65, "spa": 65, "spd": 110, "spe": 30},
                "weight_kg": 460.0,
                "item": "Chesto Berry",
                "moves": [
                    {"name": "Body Slam", "type": "Normal", "category": "physical", "base_power": 85, "accuracy": 1.0},
                    {"name": "Earthquake", "type": "Ground", "category": "physical", "base_power": 100, "accuracy": 1.0},
                    {"name": "Rest", "type": "Psychic", "category": "status", "base_power": 0, "accuracy": 1.0},
                    {"name": "Crunch", "type": "Dark", "category": "physical", "base_power": 80, "accuracy": 1.0},
                ]
            },
            {
                "species": "Venusaur",
                "types": ["Grass", "Poison"],
                "level": 50,
                "stats": {"hp": 80, "atk": 82, "def": 83, "spa": 100, "spd": 100, "spe": 80},
                "weight_kg": 100.0,
                "item": "Black Sludge",
                "moves": [
                    {"name": "Giga Drain", "type": "Grass", "category": "special", "base_power": 75, "accuracy": 1.0},
                    {"name": "Sludge Bomb", "type": "Poison", "category": "special", "base_power": 90, "accuracy": 1.0},
                    {"name": "Sleep Powder", "type": "Grass", "category": "status", "base_power": 0, "accuracy": 0.75},
                    {"name": "Earthquake", "type": "Ground", "category": "physical", "base_power": 100, "accuracy": 1.0},
                ]
            },
            {
                "species": "Blastoise",
                "types": ["Water"],
                "level": 50,
                "stats": {"hp": 79, "atk": 83, "def": 100, "spa": 85, "spd": 105, "spe": 78},
                "weight_kg": 85.5,
                "item": "Mystic Water",
                "moves": [
                    {"name": "Hydro Pump", "type": "Water", "category": "special", "base_power": 110, "accuracy": 0.80},
                    {"name": "Ice Beam", "type": "Ice", "category": "special", "base_power": 90, "accuracy": 1.0},
                    {"name": "Flash Cannon", "type": "Steel", "category": "special", "base_power": 80, "accuracy": 1.0},
                    {"name": "Aqua Jet", "type": "Water", "category": "physical", "base_power": 40, "accuracy": 1.0, "priority": 1},
                ]
            },
            {
                "species": "Charizard",
                "types": ["Fire", "Flying"],
                "level": 50,
                "stats": {"hp": 78, "atk": 84, "def": 78, "spa": 109, "spd": 85, "spe": 100},
                "weight_kg": 90.5,
                "item": "Charizardite X",
                "mega_stone": "Charizardite X",
                "can_mega": True,
                "moves": [
                    {"name": "Flare Blitz", "type": "Fire", "category": "physical", "base_power": 120, "accuracy": 1.0},
                    {"name": "Dragon Claw", "type": "Dragon", "category": "physical", "base_power": 80, "accuracy": 1.0},
                    {"name": "Earthquake", "type": "Ground", "category": "physical", "base_power": 100, "accuracy": 1.0},
                    {"name": "Dragon Dance", "type": "Dragon", "category": "status", "base_power": 0, "accuracy": 1.0},
                ]
            }
        ]
    }
]


def get_preset_by_id(preset_id: str) -> Dict[str, Any] | None:
    for p in PVE_PRESETS:
        if p["id"].lower() == preset_id.lower():
            return p
    return None
