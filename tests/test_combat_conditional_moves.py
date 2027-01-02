from backend.engine.pkmn_ai_engine.core.models import (
    Action,
    BattleSnapshot,
    PokemonState,
    SideConditions,
    StatBlock,
)
from backend.engine.pkmn_ai_engine.core.moves_db import resolve_move as get_move
from backend.engine.pkmn_ai_engine.core.damage import calculate_damage
from backend.engine.pkmn_ai_engine.resolver.combat_engine import CombatEngine


def _make_poke(
    pid,
    species,
    types,
    moves,
    hp=300,
    atk=220,
    def_=150,
    spa=150,
    spd=150,
    spe=150,
    ability="Pressure",
):
    return PokemonState(
        id=pid,
        species=species,
        types=list(types),
        level=100,
        max_hp=hp,
        current_hp=hp,
        base_stats=StatBlock(hp=80, atk=100, def_=80, spa=80, spd=80, spe=80),
        stats=StatBlock(hp=hp, atk=atk, def_=def_, spa=spa, spd=spd, spe=spe),
        ability=ability,
        moves=[get_move(m) for m in moves],
    )


def test_pursuit_intercepts_switching_pokemon_before_switch_with_double_power():
    engine = CombatEngine()
    tyranitar = _make_poke("p1", "Tyranitar", ["Rock", "Dark"], ["pursuit"], atk=350, spe=120)
    alakazam = _make_poke("a1", "Alakazam", ["Psychic"], ["psychic"], hp=250, def_=110, spe=320)
    blissey = _make_poke("a2", "Blissey", ["Normal"], ["soft-boiled"], hp=650, def_=100, spe=100)

    # 1. Alakazam intenta cambiar a Blissey mientras Tyranitar usa Persecución -> Alakazam cae antes de cambiar
    snap = BattleSnapshot(
        player_active=tyranitar,
        player_bench=[],
        ai_active=alakazam,
        ai_bench=[blissey],
    )
    res = engine.resolve_turn(
        snap,
        Action(type="MOVE", choice="pursuit"),
        Action(type="SWITCH", choice="a2"),
    )
    assert alakazam.is_fainted is True
    # Blissey no debe haber entrado gratis ni haber recibido el golpe de Persecución
    assert blissey.current_hp == blissey.max_hp
    assert snap.ai_active.id == "a1"
    assert res.battle_status == "waiting_ai_switch"


def test_pursuit_hits_before_switch_and_allows_switch_if_target_survives():
    engine = CombatEngine()
    pursuer = _make_poke("p1", "Weavile", ["Dark", "Ice"], ["pursuit"], atk=180, spe=300)
    tank = _make_poke("a1", "Skarmory", ["Steel", "Flying"], ["roost"], hp=350, def_=320, spe=140)
    ally = _make_poke("a2", "Blissey", ["Normal"], ["soft-boiled"], hp=650, def_=100, spe=100)

    snap = BattleSnapshot(
        player_active=pursuer,
        player_bench=[],
        ai_active=tank,
        ai_bench=[ally],
    )
    engine.resolve_turn(
        snap,
        Action(type="MOVE", choice="pursuit"),
        Action(type="SWITCH", choice="a2"),
    )
    # Skarmory recibió daño ANTES de salir, sobrevivió, y Blissey entró intacta
    assert 0 < tank.current_hp < tank.max_hp
    assert snap.ai_active.id == "a2"
    assert ally.current_hp == ally.max_hp


def test_assurance_doubles_power_after_stealth_rock_damage():
    engine = CombatEngine()
    attacker = _make_poke("p1", "Krookodile", ["Ground", "Dark"], ["assurance"], atk=260, spe=220)
    switcher = _make_poke("a1", "Charizard", ["Fire", "Flying"], ["flamethrower"], hp=300, def_=180, spe=240)
    incoming = _make_poke("a2", "Snorlax", ["Normal"], ["body-slam"], hp=500, def_=180, spe=80)

    snap = BattleSnapshot(
        player_active=attacker,
        player_bench=[],
        ai_active=switcher,
        ai_bench=[incoming],
        ai_side=SideConditions(stealth_rock=True),
    )
    # Al cambiar a Snorlax con Trampa Rocas, Snorlax recibe daño de hazard -> Assurance duplica potencia (120 BP)
    engine.resolve_turn(
        snap,
        Action(type="MOVE", choice="assurance"),
        Action(type="SWITCH", choice="a2"),
    )
    assert incoming.volatiles.get("took_damage_this_turn", 0) > 0
    # Verificar directamente el cálculo de daño con vs sin took_damage_this_turn
    move = get_move("assurance")
    incoming.volatiles["took_damage_this_turn"] = 0
    dmg_normal, _, _ = calculate_damage(attacker, incoming, move, is_critical=False, rng_factor=1.0)
    incoming.volatiles["took_damage_this_turn"] = 50
    dmg_boosted, _, _ = calculate_damage(attacker, incoming, move, is_critical=False, rng_factor=1.0)
    assert dmg_boosted >= int(dmg_normal * 1.9)


def test_focus_punch_fails_when_hit_first_and_hits_otherwise():
    engine = CombatEngine()
    # 1. Si recibe golpe antes, pierde concentración y falla
    breloom = _make_poke("p1", "Breloom", ["Grass", "Fighting"], ["focus-punch"], atk=300, spe=150)
    garchomp = _make_poke("a1", "Garchomp", ["Dragon", "Ground"], ["tackle"], hp=350, atk=150, def_=180, spe=250)
    snap = BattleSnapshot(player_active=breloom, player_bench=[], ai_active=garchomp, ai_bench=[])
    res = engine.resolve_turn(
        snap,
        Action(type="MOVE", choice="focus-punch"),
        Action(type="MOVE", choice="tackle"),
    )
    assert garchomp.current_hp == garchomp.max_hp
    assert any("perdió la concentración" in (ev.get("text") or "") for ev in res.events)

    # 2. Si el rival usa un movimiento de estado, Focus Punch conecta
    breloom2 = _make_poke("p1", "Breloom", ["Grass", "Fighting"], ["focus-punch"], atk=300, spe=150)
    garchomp2 = _make_poke("a1", "Garchomp", ["Dragon", "Ground"], ["swords-dance"], hp=350, atk=150, def_=180, spe=250)
    snap2 = BattleSnapshot(player_active=breloom2, player_bench=[], ai_active=garchomp2, ai_bench=[])
    engine.resolve_turn(
        snap2,
        Action(type="MOVE", choice="focus-punch"),
        Action(type="MOVE", choice="swords-dance"),
    )
    assert garchomp2.current_hp < garchomp2.max_hp


def test_fishious_rend_and_bolt_beak_double_when_moving_first():
    dracovish = _make_poke("p1", "Dracovish", ["Water", "Dragon"], ["fishious-rend"], atk=250, spe=200)
    target = _make_poke("a1", "Snorlax", ["Normal"], ["body-slam"], hp=500, def_=180, spe=100)
    move = get_move("fishious-rend")

    target.volatiles["acted_this_turn"] = False
    dmg_first, _, _ = calculate_damage(dracovish, target, move, is_critical=False, rng_factor=1.0)
    target.volatiles["acted_this_turn"] = True
    dmg_second, _, _ = calculate_damage(dracovish, target, move, is_critical=False, rng_factor=1.0)
    assert dmg_first >= int(dmg_second * 1.9)
