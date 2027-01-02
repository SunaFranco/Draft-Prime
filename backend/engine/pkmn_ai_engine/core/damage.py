"""
backend/engine/pkmn_ai_engine/core/damage.py
Cálculo oficial de daño y velocidad de Pokémon basado en Pokémon Showdown (Gen 9: sim/battle-actions.ts, sim/pokemon.ts).
Incluye críticos (ignorando etapas negativas/positivas y pantallas), climas, terrenos, habilidades, objetos y pantallas.
"""

import math
from typing import Optional, Tuple
from .models import PokemonState, MoveState, SideConditions
from .types import get_type_effectiveness, get_single_effectiveness


def get_boost_multiplier(stage: int) -> float:
    """Calcula el multiplicador para etapas de estadísticas entre -6 y +6."""
    clamped = max(-6, min(6, stage))
    if clamped >= 0:
        return (2.0 + clamped) / 2.0
    return 2.0 / (2.0 - clamped)


def get_accuracy_evasion_multiplier(acc_stage: int, eva_stage: int) -> float:
    """Calcula el multiplicador combinado de precisión y evasión según Showdown (-6 a +6)."""
    clamped = max(-6, min(6, acc_stage - eva_stage))
    if clamped >= 0:
        return (3.0 + clamped) / 3.0
    return 3.0 / (3.0 - clamped)


def get_crit_chance(crit_ratio: int) -> float:
    """Devuelve la probabilidad de golpe crítico según el ratio de Showdown Gen 9."""
    if crit_ratio <= 1:
        return 1.0 / 24.0
    if crit_ratio == 2:
        return 1.0 / 8.0
    if crit_ratio == 3:
        return 0.50
    return 1.0


def get_effective_speed(
    pokemon: PokemonState,
    side_conditions: Optional[SideConditions] = None,
    weather: Optional[str] = None,
) -> float:
    """
    Calcula la velocidad efectiva siguiendo sim/pokemon.ts (getActionSpeed):
    - Etapas de velocidad (-6 a +6)
    - Parálisis (0.5x, salvo Quick Feet que da 1.5x)
    - Choice Scarf (1.5x)
    - Tailwind (2.0x)
    - Habilidades climáticas (Swift Swim, Chlorophyll, Sand Rush, Slush Rush -> 2.0x)
    """
    speed = float(pokemon.stats.spe) * get_boost_multiplier(pokemon.boosts.spe)
    ability = (pokemon.ability or "").lower()
    item = (pokemon.item or "").lower()

    if pokemon.status == "PAR":
        if ability == "quick feet":
            speed *= 1.5
        else:
            speed *= 0.5
    elif pokemon.status is not None and ability == "quick feet":
        speed *= 1.5

    if item == "choice scarf":
        speed *= 1.5

    if side_conditions and side_conditions.tailwind_turns > 0:
        speed *= 2.0

    if weather == "Rain" and ability == "swift swim":
        speed *= 2.0
    elif weather == "Sun" and ability == "chlorophyll":
        speed *= 2.0
    elif weather == "Sandstorm" and ability == "sand rush":
        speed *= 2.0
    elif weather == "Snow" and ability == "slush rush":
        speed *= 2.0

    return math.floor(speed)


# Objetos potenciadores de tipo (1.2x en Showdown)
TYPE_BOOST_ITEMS = {
    "charcoal": "Fire", "flame plate": "Fire",
    "mystic water": "Water", "splash plate": "Water", "sea incense": "Water", "wave incense": "Water",
    "miracle seed": "Grass", "meadow plate": "Grass", "rose incense": "Grass",
    "magnet": "Electric", "zap plate": "Electric",
    "never-melt ice": "Ice", "nevermeltice": "Ice", "icicle plate": "Ice",
    "black belt": "Fighting", "fist plate": "Fighting",
    "poison barb": "Poison", "toxic plate": "Poison",
    "soft sand": "Ground", "earth plate": "Ground",
    "sharp beak": "Flying", "sky plate": "Flying",
    "twisted spoon": "Psychic", "mind plate": "Psychic", "odd incense": "Psychic",
    "silver powder": "Bug", "insect plate": "Bug",
    "hard stone": "Rock", "stone plate": "Rock", "rock incense": "Rock",
    "spell tag": "Ghost", "spooky plate": "Ghost",
    "dragon fang": "Dragon", "draco plate": "Dragon",
    "metal coat": "Steel", "iron plate": "Steel",
    "black glasses": "Dark", "dread plate": "Dark",
    "fairy feather": "Fairy", "pixie plate": "Fairy",
    "silk scarf": "Normal", "blank plate": "Normal",
}

# Bayas reductoras de daño súper eficaz (0.5x en Showdown; Chilan Berry reduce Normal 0.5x)
RESIST_BERRIES = {
    "occa berry": "Fire", "passho berry": "Water", "wacan berry": "Electric",
    "rindo berry": "Grass", "yache berry": "Ice", "chople berry": "Fighting",
    "kebia berry": "Poison", "shuca berry": "Ground", "coba berry": "Flying",
    "payapa berry": "Psychic", "tanga berry": "Bug", "charti berry": "Rock",
    "kasib berry": "Ghost", "haban berry": "Dragon", "colbur berry": "Dark",
    "babiri berry": "Steel", "roseli berry": "Fairy", "chilan berry": "Normal",
}

_PULSE_MOVES = {"aura-sphere", "dark-pulse", "dragon-pulse", "water-pulse", "origin-pulse", "terrain-pulse", "heal-pulse"}
_SLICING_MOVES = {
    "sacred-sword", "secret-sword", "aqua-cutter", "kowtow-cleave", "bitter-blade",
    "psyblade", "night-slash", "x-scissor", "razor-shell", "leaf-blade",
    "air-slash", "air-cutter", "psycho-cut", "stone-axe", "ceaseless-edge",
    "solar-blade", "population-bomb", "slash", "fury-cutter", "cross-poison", "aerial-ace",
}
_PUNCH_MOVES = {
    "fire-punch", "ice-punch", "thunder-punch", "drain-punch", "mach-punch",
    "bullet-punch", "shadow-punch", "sky-uppercut", "focus-punch", "mega-punch",
    "dynamic-punch", "hammer-arm", "ice-hammer", "meteor-mash", "power-up-punch",
    "plasma-fists", "wicked-blow", "surging-strikes", "rage-fist", "jet-punch",
    "headlong-rush", "double-iron-bash",
}
_BITE_MOVES = {"crunch", "bite", "fire-fang", "ice-fang", "thunder-fang", "psychic-fangs", "poison-fang", "hyper-fang", "fishious-rend", "jaw-lock"}
_ATE_ABILITIES = {
    "pixilate": "Fairy",
    "aerilate": "Flying",
    "refrigerate": "Ice",
    "galvanize": "Electric",
}
_PINCH_ABILITIES = {
    "blaze": "Fire",
    "torrent": "Water",
    "overgrow": "Grass",
    "swarm": "Bug",
}
_MOLD_BREAKER_ABILITIES = {"mold breaker", "teravolt", "turboblaze"}


def get_effective_move_type(
    attacker: PokemonState,
    move: MoveState,
    weather: Optional[str] = None,
) -> str:
    """Devuelve el tipo efectivo de un movimiento considerando Weather Ball y habilidades -ate."""
    if move.id == "struggle":
        return "Typeless"
    move_t = move.type.capitalize()
    if move.id == "weather-ball":
        if weather == "Sun":
            return "Fire"
        if weather == "Rain":
            return "Water"
        if weather == "Sandstorm":
            return "Rock"
        if weather == "Snow":
            return "Ice"
        return "Normal"

    atk_ability = (attacker.ability or "").lower()
    if atk_ability == "normalize" and move.id != "weather-ball":
        return "Normal"
    if atk_ability == "liquid voice" and move.sound_based:
        return "Water"
    if move_t == "Normal" and atk_ability in _ATE_ABILITIES and move.category != "status":
        return _ATE_ABILITIES[atk_ability]
    return move_t


def has_sheer_force_boost(move: MoveState) -> bool:
    """En Showdown, Sheer Force potencia 1.3x movimientos con efecto secundario (y suprime dicho efecto y recoil de Life Orb)."""
    if move.category == "status":
        return False
    return bool(move.secondary)


def get_dynamic_base_power(
    attacker: PokemonState,
    defender: PokemonState,
    move: MoveState,
    weather: Optional[str] = None,
    attacker_side: Optional[SideConditions] = None,
    defender_side: Optional[SideConditions] = None,
) -> float:
    """Calcula el poder base dinámico para movimientos de poder variable según Showdown Gen 9."""
    mid = move.id

    if mid in ("low-kick", "grass-knot"):
        w = max(0.1, float(defender.weight_kg or 50.0))
        if w < 10.0:
            return 20.0
        if w < 25.0:
            return 40.0
        if w < 50.0:
            return 60.0
        if w < 100.0:
            return 80.0
        if w < 200.0:
            return 100.0
        return 120.0

    if mid in ("heavy-slam", "heat-crash"):
        ratio = max(0.1, float(attacker.weight_kg or 50.0)) / max(0.1, float(defender.weight_kg or 50.0))
        if ratio >= 5.0:
            return 120.0
        if ratio >= 4.0:
            return 100.0
        if ratio >= 3.0:
            return 80.0
        if ratio >= 2.0:
            return 60.0
        return 40.0

    if mid == "gyro-ball":
        user_spe = max(1.0, get_effective_speed(attacker, side_conditions=attacker_side, weather=weather))
        target_spe = max(1.0, get_effective_speed(defender, side_conditions=defender_side, weather=weather))
        return float(min(150, math.floor(25.0 * target_spe / user_spe) + 1))

    if mid == "electro-ball":
        user_spe = max(1.0, get_effective_speed(attacker, side_conditions=attacker_side, weather=weather))
        target_spe = max(1.0, get_effective_speed(defender, side_conditions=defender_side, weather=weather))
        ratio = user_spe / target_spe
        if ratio >= 4.0:
            return 150.0
        if ratio >= 3.0:
            return 120.0
        if ratio >= 2.0:
            return 80.0
        if ratio >= 1.0:
            return 60.0
        return 40.0

    if mid in ("flail", "reversal"):
        n = math.floor(48.0 * max(1, attacker.current_hp) / max(1, attacker.max_hp))
        if n <= 1:
            return 200.0
        if n <= 4:
            return 150.0
        if n <= 9:
            return 100.0
        if n <= 16:
            return 80.0
        if n <= 32:
            return 40.0
        return 20.0

    if mid in ("eruption", "water-spout", "dragon-energy"):
        return float(max(1, math.floor(150.0 * max(1, attacker.current_hp) / max(1, attacker.max_hp))))

    if mid in ("stored-power", "power-trip"):
        b = attacker.boosts
        total_pos = sum(max(0, s) for s in (b.atk, b.def_, b.spa, b.spd, b.spe, b.accuracy, b.evasion))
        return float(20 + 20 * total_pos)

    if mid == "weather-ball":
        if weather in ("Sun", "Rain", "Sandstorm", "Snow"):
            return 100.0
        return 50.0

    return float(move.base_power)


def calculate_confusion_damage(pokemon: PokemonState, rng_factor: float = 0.925) -> int:
    """
    Fórmula oficial de daño propio por confusión en Pokémon Showdown:
    Ataque físico sin tipo de 40 BP usando Atk (con etapas y quemadura) vs Def (con etapas),
    sin STAB, sin objetos ni habilidades ofensivas.
    """
    atk = float(pokemon.stats.atk) * get_boost_multiplier(pokemon.boosts.atk)
    dfn = max(1.0, float(pokemon.stats.def_) * get_boost_multiplier(pokemon.boosts.def_))
    level_factor = math.floor((2.0 * pokemon.level) / 5.0) + 2
    base_dmg = math.floor((level_factor * 40.0 * (atk / dfn)) / 50.0) + 2
    burn_mult = 0.5 if (pokemon.status == "BRN" and (pokemon.ability or "").lower() != "guts") else 1.0
    return max(1, math.floor(base_dmg * rng_factor * burn_mult))


def _compute_move_effectiveness(
    move: MoveState,
    defender: PokemonState,
    attacker: Optional[PokemonState] = None,
    weather: Optional[str] = None,
) -> Tuple[float, bool]:
    """Calcula la efectividad de tipos considerando inmunidades por habilidad, objeto, Mold Breaker, Scrappy, Freeze-Dry y Flying Press."""
    if move.id == "struggle":
        return 1.0, False

    move_t = get_effective_move_type(attacker, move, weather) if attacker else move.type.capitalize()
    atk_ability = (attacker.ability or "").lower() if attacker else ""
    def_ability = (defender.ability or "").lower()
    ignores_def_ability = atk_ability in _MOLD_BREAKER_ABILITIES

    # Inmunidades por habilidad o suelo (Ground)
    _levitate_abilities = ("levitate", "eelevate", "impulso anguila")
    if move_t == "Ground" and not defender.is_grounded():
        # Si la única razón de no tocar suelo es Levitate/Eelevate y el atacante tiene Mold Breaker, sí golpea
        only_levitate = (
            "Flying" not in defender.types
            and (defender.item or "").lower() != "air balloon"
            and def_ability in _levitate_abilities
        )
        if not (ignores_def_ability and only_levitate):
            return 0.0, True
    if not ignores_def_ability:
        if move_t == "Ground" and def_ability in (*_levitate_abilities, "earth eater"):
            return 0.0, True
        if move_t == "Fire" and def_ability in ("flash fire", "well-baked body"):
            return 0.0, True
        if move_t == "Water" and def_ability in ("water absorb", "storm drain", "dry skin"):
            return 0.0, True
        if move_t == "Electric" and def_ability in ("volt absorb", "lightning rod", "motor drive"):
            return 0.0, True
        if move_t == "Grass" and def_ability == "sap sipper":
            return 0.0, True

    # Tipos efectivos del defensor (Roost quita el tipo Flying durante ese turno)
    def_types = list(defender.types)
    if defender.volatiles.get("roosted") and "Flying" in def_types:
        non_flying = [t for t in def_types if t != "Flying"]
        def_types = non_flying if non_flying else ["Normal"]

    # Scrappy / Mind's Eye permiten que Normal y Fighting golpeen a Ghost
    scrappy = atk_ability in ("scrappy", "mind's eye", "minds eye")

    # Caso especial de Showdown: Freeze-Dry es súper eficaz (2x) contra tipo Water
    if move.id == "freeze-dry":
        total = 1.0
        for dt in def_types:
            if not dt:
                continue
            if dt.capitalize() == "Water":
                total *= 2.0
            else:
                total *= get_single_effectiveness("Ice", dt)
        return total, (total == 0.0)

    # Caso especial de Showdown: Flying Press combina efectividad de Fighting y Flying
    if move.id == "flying-press":
        total = 1.0
        for dt in def_types:
            if not dt:
                continue
            f_eff = 1.0 if (scrappy and dt.capitalize() == "Ghost") else get_single_effectiveness("Fighting", dt)
            fl_eff = get_single_effectiveness("Flying", dt)
            total *= f_eff * fl_eff
        return total, (total == 0.0)

    if scrappy and move_t in ("Normal", "Fighting") and any(dt.capitalize() == "Ghost" for dt in def_types if dt):
        total = 1.0
        for dt in def_types:
            if not dt:
                continue
            if dt.capitalize() == "Ghost":
                total *= 1.0
            else:
                total *= get_single_effectiveness(move_t, dt)
        return total, (total == 0.0)

    eff = get_type_effectiveness(move_t, def_types)
    return eff, (eff == 0.0)


def calculate_damage(
    attacker: PokemonState,
    defender: PokemonState,
    move: MoveState,
    weather: Optional[str] = None,
    terrain: Optional[str] = None,
    defender_side: Optional[SideConditions] = None,
    rng_factor: float = 1.0,
    is_critical: bool = False,
    attacker_side: Optional[SideConditions] = None,
    override_base_power: Optional[float] = None,
) -> Tuple[int, float, bool]:
    """
    Calcula el daño infligido siguiendo la fórmula oficial Gen 9 de Pokémon Showdown.
    Devuelve: (daño_entero, multiplicador_efectividad, fue_inmune)
    """
    if move.category == "status":
        return 0, 1.0, False

    # 1. Efectividad de tipos e inmunidades
    effectiveness, is_immune = _compute_move_effectiveness(move, defender, attacker=attacker, weather=weather)
    if is_immune or effectiveness == 0.0:
        return 0, 0.0, True

    atk_ability = (attacker.ability or "").lower()
    def_ability = (defender.ability or "").lower()
    ignores_def_ability = atk_ability in _MOLD_BREAKER_ABILITIES
    atk_item = (attacker.item or "").lower()
    def_item = (defender.item or "").lower()
    move_t = get_effective_move_type(attacker, move, weather)

    # 2. Poder base dinámico (onBasePower en Showdown)
    if override_base_power is not None:
        base_power = float(override_base_power)
    else:
        base_power = get_dynamic_base_power(
            attacker, defender, move, weather=weather,
            attacker_side=attacker_side, defender_side=defender_side,
        )

    if base_power <= 0:
        return 0, effectiveness, False

    if move.id == "hex" and defender.status is not None:
        base_power *= 2.0
    elif move.id == "acrobatics" and not attacker.item:
        base_power *= 2.0
    elif move.id == "knock-off" and defender.item and not defender.mega_stone:
        base_power *= 1.5
    elif move.id == "facade" and attacker.status in ("BRN", "PAR", "PSN", "TOX"):
        base_power *= 2.0
    elif move.id == "venoshock" and defender.status in ("PSN", "TOX"):
        base_power *= 2.0
    elif move.id == "brine" and defender.current_hp * 2 <= defender.max_hp:
        base_power *= 2.0
    elif move.id in ("avalanche", "revenge") and attacker.volatiles.get("took_damage_this_turn"):
        base_power *= 2.0
    elif move.id == "payback" and defender.volatiles.get("acted_this_turn"):
        base_power *= 2.0
    elif move.id == "pursuit" and attacker.volatiles.get("pursuit_switch_boost"):
        base_power *= 2.0
    elif move.id == "assurance" and defender.volatiles.get("took_damage_this_turn"):
        base_power *= 2.0
    elif move.id in ("fishious-rend", "bolt-beak") and (
        not defender.volatiles.get("acted_this_turn")
        or defender.volatiles.get("switched_in_this_turn")
    ):
        base_power *= 2.0
    elif move.id in ("solar-beam", "solar-blade") and weather in ("Rain", "Sandstorm", "Snow"):
        base_power *= 0.5
    elif move.id == "misty-explosion" and terrain == "Misty" and attacker.is_grounded():
        base_power *= 1.5

    # Habilidades -ate (Pixilate, Aerilate, Refrigerate, Galvanize) y Normalize (Gen 7-9) dan 1.2x
    if move.type.capitalize() == "Normal" and atk_ability in _ATE_ABILITIES and move.id != "struggle":
        base_power *= 1.2
    elif atk_ability == "normalize" and move.id not in ("struggle", "weather-ball"):
        base_power *= 1.2

    if atk_ability == "technician" and base_power <= 60 and move.id != "struggle":
        base_power *= 1.5
    if atk_ability == "tough claws" and move.makes_contact:
        base_power *= 1.3
    if atk_ability == "iron fist" and (move.id in _PUNCH_MOVES or "punch" in move.id):
        base_power *= 1.2
    if atk_ability == "strong jaw" and move.id in _BITE_MOVES:
        base_power *= 1.5
    if atk_ability == "mega launcher" and move.id in _PULSE_MOVES:
        base_power *= 1.5
    if atk_ability == "sharpness" and move.id in _SLICING_MOVES:
        base_power *= 1.5
    if atk_ability == "sheer force" and has_sheer_force_boost(move):
        base_power *= 1.3
    if atk_ability in _PINCH_ABILITIES and _PINCH_ABILITIES[atk_ability] == move_t:
        if attacker.current_hp * 3 <= attacker.max_hp:
            base_power *= 1.5
    if attacker.volatiles.get("flash_fire") and move_t == "Fire":
        base_power *= 1.5

    # Objetos potenciadores de categoría o tipo
    if atk_item == "muscle band" and move.category == "physical":
        base_power *= 1.1
    elif atk_item == "wise glasses" and move.category == "special":
        base_power *= 1.1
    elif TYPE_BOOST_ITEMS.get(atk_item) == move_t:
        base_power *= 1.2

    # Modificadores de Terreno (Gen 9: 1.3x para Electric/Grassy/Psychic, 0.5x Misty vs Dragon)
    if terrain == "Electric" and attacker.is_grounded() and move_t == "Electric":
        base_power *= 1.3
    elif terrain == "Grassy" and attacker.is_grounded() and move_t == "Grass":
        base_power *= 1.3
    elif terrain == "Psychic" and attacker.is_grounded() and move_t == "Psychic":
        base_power *= 1.3
    elif terrain == "Misty" and defender.is_grounded() and move_t == "Dragon":
        base_power *= 0.5

    if terrain == "Grassy" and defender.is_grounded() and move.id in ("earthquake", "bulldoze"):
        base_power *= 0.5

    # 3. Selección de estadísticas de Ataque y Defensa (respetando críticos, Foul Play, Unaware, Sacred Sword, Psyshock, Body Press)
    def_unaware = (def_ability == "unaware") and not ignores_def_ability
    atk_unaware = (atk_ability == "unaware")

    if move.use_target_atk or move.id == "foul-play":
        raw_stage = 0 if def_unaware else defender.boosts.atk
        off_stage = max(0, raw_stage) if is_critical else raw_stage
        atk = float(defender.stats.atk) * get_boost_multiplier(off_stage)
        if atk_item == "choice band":
            atk *= 1.5
    elif move.override_offensive_stat == "def":
        raw_stage = 0 if def_unaware else attacker.boosts.def_
        off_stage = max(0, raw_stage) if is_critical else raw_stage
        atk = float(attacker.stats.def_) * get_boost_multiplier(off_stage)
    elif move.category == "physical":
        raw_stage = 0 if def_unaware else attacker.boosts.atk
        off_stage = max(0, raw_stage) if is_critical else raw_stage
        atk = float(attacker.stats.atk) * get_boost_multiplier(off_stage)
        if atk_ability in ("huge power", "pure power"):
            atk *= 2.0
        elif atk_ability == "guts" and attacker.status is not None:
            atk *= 1.5
        if atk_item == "choice band":
            atk *= 1.5
        if atk_item == "light ball" and "pikachu" in attacker.species.lower():
            atk *= 2.0
    else:  # "special"
        raw_stage = 0 if def_unaware else attacker.boosts.spa
        off_stage = max(0, raw_stage) if is_critical else raw_stage
        atk = float(attacker.stats.spa) * get_boost_multiplier(off_stage)
        if atk_item == "choice specs":
            atk *= 1.5
        if atk_item == "light ball" and "pikachu" in attacker.species.lower():
            atk *= 2.0

    use_phys_def = (move.override_defensive_stat == "def") or (move.category == "physical" and move.override_defensive_stat != "spd")
    if use_phys_def:
        raw_def_stage = 0 if (atk_unaware or move.ignore_defensive_boosts) else defender.boosts.def_
        def_stage = min(0, raw_def_stage) if is_critical else raw_def_stage
        dfn = float(defender.stats.def_) * get_boost_multiplier(def_stage)
        if not ignores_def_ability and def_ability == "marvel scale" and defender.status is not None:
            dfn *= 1.5
        # En Gen 9, Snow aumenta 1.5x la Defensa física de los tipo Ice
        if weather == "Snow" and "Ice" in defender.types:
            dfn *= 1.5
    else:
        raw_def_stage = 0 if (atk_unaware or move.ignore_defensive_boosts) else defender.boosts.spd
        def_stage = min(0, raw_def_stage) if is_critical else raw_def_stage
        dfn = float(defender.stats.spd) * get_boost_multiplier(def_stage)
        # Sandstorm aumenta 1.5x la Defensa Especial de los tipo Rock
        if weather == "Sandstorm" and "Rock" in defender.types:
            dfn *= 1.5
        if def_item == "assault vest":
            dfn *= 1.5

    if def_item == "eviolite":
        dfn *= 1.5

    if dfn <= 0:
        dfn = 1.0

    # 4. Fórmula base oficial Gen 9
    level = attacker.level
    level_factor = math.floor((2.0 * level) / 5.0) + 2
    base_dmg = math.floor((level_factor * base_power * (atk / dfn)) / 50.0) + 2

    # 5. Modificadores climáticos de poder
    weather_mult = 1.0
    if weather == "Rain":
        if move_t == "Water":
            weather_mult = 1.5
        elif move_t == "Fire":
            weather_mult = 0.5
    elif weather == "Sun":
        if move_t == "Fire":
            weather_mult = 1.5
        elif move.id == "hydro-steam":
            weather_mult = 1.5
        elif move_t == "Water":
            weather_mult = 0.5

    # 6. Golpe Crítico (1.5x en Gen 9; 2.25x con Sniper)
    crit_mult = (2.25 if atk_ability == "sniper" else 1.5) if is_critical else 1.0

    # 7. STAB (Same Type Attack Bonus) - Struggle nunca tiene STAB
    stab_mult = 1.0
    if move.id != "struggle":
        attacker_types = [t.capitalize() for t in attacker.types if t]
        if move_t in attacker_types:
            stab_mult = 2.0 if atk_ability == "adaptability" else 1.5

    # 8. Quemadura (0.5x en ataques físicos salvo Guts o Facade)
    burn_mult = 1.0
    if move.category == "physical" and attacker.status == "BRN" and atk_ability != "guts" and move.id != "facade":
        burn_mult = 0.5

    # 9. Pantallas (Reflect / Light Screen / Aurora Veil -> 0.5x si no es crítico ni Infiltrator)
    screen_mult = 1.0
    if defender_side and not is_critical and atk_ability != "infiltrator":
        if defender_side.aurora_veil_turns > 0:
            screen_mult = 0.5
        elif move.category == "physical" and defender_side.reflect_turns > 0:
            screen_mult = 0.5
        elif move.category == "special" and defender_side.light_screen_turns > 0:
            screen_mult = 0.5

    # 10. Otros modificadores (Thick Fat, Multiscale, Filter, Tinted Lens, Life Orb, Expert Belt, Bayas reductoras)
    other_mult = 1.0
    if not ignores_def_ability:
        if def_ability == "thick fat" and move_t in ("Fire", "Ice"):
            other_mult *= 0.5
        if def_ability in ("multiscale", "shadow shield") and defender.current_hp >= defender.max_hp:
            other_mult *= 0.5
        if def_ability in ("filter", "solid rock", "prism armor") and effectiveness > 1.0:
            other_mult *= 0.75

    if atk_ability == "tinted lens" and effectiveness < 1.0:
        other_mult *= 2.0

    if atk_item == "life orb":
        other_mult *= 1.3
    elif atk_item == "expert belt" and effectiveness > 1.0:
        other_mult *= 1.2

    # Baya reductora de daño (Chilan aplica a Normal, las demás a súper eficaz)
    resist_type = RESIST_BERRIES.get(def_item)
    if resist_type and resist_type == move_t:
        if (def_item == "chilan berry") or (effectiveness > 1.0):
            other_mult *= 0.5

    # 11. Daño final
    final_dmg = (
        base_dmg
        * weather_mult
        * crit_mult
        * rng_factor
        * stab_mult
        * effectiveness
        * burn_mult
        * screen_mult
        * other_mult
    )
    final_int_dmg = max(1, math.floor(final_dmg))

    return final_int_dmg, effectiveness, False
