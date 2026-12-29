"""
backend/modes/subasta_pokemon/quests_data.py

Catálogo extensible de Quests Generales (independientes de la Orden de cada jugador).
Solo el primer jugador en completar cada quest activa su evento y obtiene la recompensa;
el resto de la sala recibe una notificación de que esa misión fue lograda.
"""

from typing import Dict, List

LLAMADA_DIVINA_KEY = "llamada_divina"
LLAMADA_DIVINA_LETTERS: List[str] = ["A", "R", "C", "E", "U", "S"]
LLAMADA_DIVINA_UNOWN_DROP_CHANCE: float = 0.05
LLAMADA_DIVINA_PLATE_COUNT: int = 6

PROYECTO_GENESIS_KEY = "proyecto_genesis"
PROYECTO_GENESIS_DRIVES: List[str] = ["Burn Drive", "Chill Drive", "Douse Drive", "Shock Drive"]
PROYECTO_GENESIS_DRIVE_DROP_CHANCE: float = 0.08

GLOBAL_QUESTS: Dict[str, dict] = {
    LLAMADA_DIVINA_KEY: {
        "key": LLAMADA_DIVINA_KEY,
        "name": "Llamada Divina",
        "subtitle": "El alfabeto del creador",
        "description": (
            "Tus Pokémon pueden hallar misteriosos Unown al explorar cualquier zona de farmeo. "
            "Reúne las 6 letras del nombre ARCEUS para invocar al Pokémon Alfa."
        ),
        "reward_summary": "Arceus se une a tu equipo y los 6 Unown se transforman en 6 Tablas de Tipo.",
        "letters": list(LLAMADA_DIVINA_LETTERS),
        "target_count": len(LLAMADA_DIVINA_LETTERS),
        "plate_count": LLAMADA_DIVINA_PLATE_COUNT,
        "secret": True,
    },
    PROYECTO_GENESIS_KEY: {
        "key": PROYECTO_GENESIS_KEY,
        "name": "Proyecto Génesis",
        "subtitle": "Los 4 módulos perdidos",
        "description": (
            "Al reciclar objetos puedes rescatar los 4 Módulos perdidos del laboratorio "
            "(PiroROM, CrioROM, HidroROM y FulgoROM). Reúnelos todos para reconstruir a Genesect."
        ),
        "reward_summary": "Genesect se une a tu equipo junto con los 4 Módulos elementales.",
        "drives": list(PROYECTO_GENESIS_DRIVES),
        "target_count": len(PROYECTO_GENESIS_DRIVES),
        "secret": True,
    },
}
