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
                "evs": {"hp": 252, "atk": 252, "def": 4, "spa": 0, "spd": 0, "spe": 0},
                "evs_by_year": {
                    1: {"hp": 40, "atk": 40, "def": 20, "spa": 0, "spd": 0, "spe": 0},
                    2: {"hp": 100, "atk": 120, "def": 80, "spa": 0, "spd": 0, "spe": 0},
                    3: {"hp": 252, "atk": 252, "def": 4, "spa": 0, "spd": 0, "spe": 0},
                },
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
                "evs": {"hp": 252, "atk": 0, "def": 168, "spa": 0, "spd": 0, "spe": 88},
                "evs_by_year": {
                    1: {"hp": 40, "atk": 0, "def": 40, "spa": 0, "spd": 0, "spe": 20},
                    2: {"hp": 120, "atk": 0, "def": 120, "spa": 0, "spd": 0, "spe": 60},
                    3: {"hp": 252, "atk": 0, "def": 168, "spa": 0, "spd": 0, "spe": 88},
                },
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
                "evs": {"hp": 252, "atk": 252, "def": 4, "spa": 0, "spd": 0, "spe": 0},
                "evs_by_year": {
                    1: {"hp": 48, "atk": 52, "def": 0, "spa": 0, "spd": 0, "spe": 0},
                    2: {"hp": 148, "atk": 152, "def": 0, "spa": 0, "spd": 0, "spe": 0},
                    3: {"hp": 252, "atk": 252, "def": 4, "spa": 0, "spd": 0, "spe": 0},
                },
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
                "evs": {"hp": 4, "atk": 252, "def": 0, "spa": 0, "spd": 0, "spe": 252},
                "evs_by_year": {
                    1: {"hp": 0, "atk": 52, "def": 0, "spa": 0, "spd": 0, "spe": 48},
                    2: {"hp": 4, "atk": 148, "def": 0, "spa": 0, "spd": 0, "spe": 148},
                    3: {"hp": 4, "atk": 252, "def": 0, "spa": 0, "spd": 0, "spe": 252},
                },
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
                "evs": {"hp": 4, "atk": 0, "def": 0, "spa": 252, "spd": 0, "spe": 252},
                "evs_by_year": {
                    1: {"hp": 0, "atk": 0, "def": 0, "spa": 52, "spd": 0, "spe": 48},
                    2: {"hp": 4, "atk": 0, "def": 0, "spa": 148, "spd": 0, "spe": 148},
                    3: {"hp": 4, "atk": 0, "def": 0, "spa": 252, "spd": 0, "spe": 252},
                },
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
                "evs": {"hp": 4, "atk": 252, "def": 0, "spa": 0, "spd": 0, "spe": 252},
                "evs_by_year": {
                    1: {"hp": 0, "atk": 52, "def": 0, "spa": 0, "spd": 0, "spe": 48},
                    2: {"hp": 4, "atk": 148, "def": 0, "spa": 0, "spd": 0, "spe": 148},
                    3: {"hp": 4, "atk": 252, "def": 0, "spa": 0, "spd": 0, "spe": 252},
                },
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
                "evs": {"hp": 252, "atk": 0, "def": 128, "spa": 0, "spd": 128, "spe": 0},
                "evs_by_year": {
                    1: {"hp": 52, "atk": 0, "def": 24, "spa": 0, "spd": 24, "spe": 0},
                    2: {"hp": 148, "atk": 0, "def": 76, "spa": 0, "spd": 76, "spe": 0},
                    3: {"hp": 252, "atk": 0, "def": 128, "spa": 0, "spd": 128, "spe": 0},
                },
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
                "evs": {"hp": 4, "atk": 0, "def": 0, "spa": 252, "spd": 0, "spe": 252},
                "evs_by_year": {
                    1: {"hp": 0, "atk": 0, "def": 0, "spa": 52, "spd": 0, "spe": 48},
                    2: {"hp": 4, "atk": 0, "def": 0, "spa": 148, "spd": 0, "spe": 148},
                    3: {"hp": 4, "atk": 0, "def": 0, "spa": 252, "spd": 0, "spe": 252},
                },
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
                "evs": {"hp": 252, "atk": 0, "def": 0, "spa": 128, "spd": 0, "spe": 128},
                "evs_by_year": {
                    1: {"hp": 48, "atk": 0, "def": 0, "spa": 28, "spd": 0, "spe": 24},
                    2: {"hp": 148, "atk": 0, "def": 0, "spa": 76, "spd": 0, "spe": 76},
                    3: {"hp": 252, "atk": 0, "def": 0, "spa": 128, "spd": 0, "spe": 128},
                },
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
                "evs": {"hp": 252, "atk": 0, "def": 252, "spa": 0, "spd": 4, "spe": 0},
                "evs_by_year": {
                    1: {"hp": 52, "atk": 0, "def": 48, "spa": 0, "spd": 0, "spe": 0},
                    2: {"hp": 148, "atk": 0, "def": 148, "spa": 4, "spd": 0, "spe": 0},
                    3: {"hp": 252, "atk": 0, "def": 252, "spa": 0, "spd": 4, "spe": 0},
                },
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
                "evs": {"hp": 4, "atk": 252, "def": 0, "spa": 0, "spd": 0, "spe": 252},
                "evs_by_year": {
                    1: {"hp": 0, "atk": 52, "def": 0, "spa": 0, "spd": 0, "spe": 48},
                    2: {"hp": 4, "atk": 148, "def": 0, "spa": 0, "spd": 0, "spe": 148},
                    3: {"hp": 4, "atk": 252, "def": 0, "spa": 0, "spd": 0, "spe": 252},
                },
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
                "evs": {"hp": 0, "atk": 128, "def": 0, "spa": 128, "spd": 0, "spe": 252},
                "evs_by_year": {
                    1: {"hp": 0, "atk": 28, "def": 0, "spa": 24, "spd": 0, "spe": 48},
                    2: {"hp": 0, "atk": 76, "def": 0, "spa": 76, "spd": 0, "spe": 148},
                    3: {"hp": 0, "atk": 128, "def": 0, "spa": 128, "spd": 0, "spe": 252},
                },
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
                "evs": {"hp": 4, "atk": 252, "def": 0, "spa": 0, "spd": 0, "spe": 252},
                "evs_by_year": {
                    1: {"hp": 0, "atk": 52, "def": 0, "spa": 0, "spd": 0, "spe": 48},
                    2: {"hp": 4, "atk": 148, "def": 0, "spa": 0, "spd": 0, "spe": 148},
                    3: {"hp": 4, "atk": 252, "def": 0, "spa": 0, "spd": 0, "spe": 252},
                },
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
                "evs": {"hp": 252, "atk": 0, "def": 0, "spa": 252, "spd": 4, "spe": 0},
                "evs_by_year": {
                    1: {"hp": 48, "atk": 0, "def": 0, "spa": 52, "spd": 0, "spe": 0},
                    2: {"hp": 148, "atk": 0, "def": 0, "spa": 148, "spd": 4, "spe": 0},
                    3: {"hp": 252, "atk": 0, "def": 0, "spa": 252, "spd": 4, "spe": 0},
                },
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
                "evs": {"hp": 252, "atk": 128, "def": 0, "spa": 0, "spd": 128, "spe": 0},
                "evs_by_year": {
                    1: {"hp": 48, "atk": 28, "def": 0, "spa": 0, "spd": 24, "spe": 0},
                    2: {"hp": 148, "atk": 76, "def": 0, "spa": 0, "spd": 76, "spe": 0},
                    3: {"hp": 252, "atk": 128, "def": 0, "spa": 0, "spd": 128, "spe": 0},
                },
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
                "evs": {"hp": 252, "atk": 0, "def": 0, "spa": 252, "spd": 4, "spe": 0},
                "evs_by_year": {
                    1: {"hp": 48, "atk": 0, "def": 0, "spa": 52, "spd": 0, "spe": 0},
                    2: {"hp": 148, "atk": 0, "def": 0, "spa": 148, "spd": 4, "spe": 0},
                    3: {"hp": 252, "atk": 0, "def": 0, "spa": 252, "spd": 4, "spe": 0},
                },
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
                "evs": {"hp": 252, "atk": 0, "def": 0, "spa": 252, "spd": 4, "spe": 0},
                "evs_by_year": {
                    1: {"hp": 48, "atk": 0, "def": 0, "spa": 52, "spd": 0, "spe": 0},
                    2: {"hp": 148, "atk": 0, "def": 0, "spa": 148, "spd": 4, "spe": 0},
                    3: {"hp": 252, "atk": 0, "def": 0, "spa": 252, "spd": 4, "spe": 0},
                },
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
                "evs": {"hp": 4, "atk": 252, "def": 0, "spa": 0, "spd": 0, "spe": 252},
                "evs_by_year": {
                    1: {"hp": 0, "atk": 52, "def": 0, "spa": 0, "spd": 0, "spe": 48},
                    2: {"hp": 4, "atk": 148, "def": 0, "spa": 0, "spd": 0, "spe": 148},
                    3: {"hp": 4, "atk": 252, "def": 0, "spa": 0, "spd": 0, "spe": 252},
                },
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


def resolve_preset_pokemon_evs(pokemon_dict: Dict[str, Any], year: int) -> Dict[str, int]:
    """Devuelve los EVs del Pokémon de preset IA ajustados al año (1->100, 2->300, 3->510)."""
    clamped_year = 1 if int(year or 1) <= 1 else (2 if int(year) == 2 else 3)
    by_year = pokemon_dict.get("evs_by_year")
    if isinstance(by_year, dict):
        spread = by_year.get(clamped_year) or by_year.get(str(clamped_year))
        if isinstance(spread, dict):
            return dict(spread)
    raw = pokemon_dict.get("evs")
    if isinstance(raw, dict):
        return dict(raw)
    return {"hp": 0, "atk": 0, "def": 0, "spa": 0, "spd": 0, "spe": 0}
