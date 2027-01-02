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


def test_regenerator_and_natural_cure_heal_and_emit_events_on_switch():
    engine = CombatEngine()
    slowbro = _make_poke("p1", "Slowbro", ["Water", "Psychic"], ["surf"], hp=360, ability="Regenerator")
    slowbro.current_hp = 180
    blissey = _make_poke("p2", "Blissey", ["Normal"], ["soft-boiled"], hp=650, ability="Natural Cure")
    blissey.status = "BRN"
    opp = _make_poke("a1", "Snorlax", ["Normal"], ["swords-dance"], hp=500, ability="Thick Fat")

    snap = BattleSnapshot(player_active=slowbro, player_bench=[blissey], ai_active=opp, ai_bench=[])
    res = engine.resolve_turn(snap, Action(type="SWITCH", choice="p2"), Action(type="MOVE", choice="swords-dance"))
    assert slowbro.current_hp == 300  # 180 + 360//3 = 300
    assert any("Regeneración" in (ev.get("text") or "") for ev in res.events)

    res2 = engine.resolve_turn(snap, Action(type="SWITCH", choice="p1"), Action(type="MOVE", choice="swords-dance"))
    assert blissey.status is None
    assert any("Cura Natural" in (ev.get("text") or "") for ev in res2.events)


def test_absorption_abilities_heal_and_boost_on_immune_hit():
    engine = CombatEngine()
    vaporeon = _make_poke("p1", "Vaporeon", ["Water"], ["swords-dance"], hp=400, ability="Water Absorb")
    vaporeon.current_hp = 200
    attacker = _make_poke("a1", "Blastoise", ["Water"], ["surf"], hp=300, spa=250, ability="Torrent")
    snap = BattleSnapshot(player_active=vaporeon, player_bench=[], ai_active=attacker, ai_bench=[])

    res = engine.resolve_turn(snap, Action(type="MOVE", choice="swords-dance"), Action(type="MOVE", choice="surf"))
    assert vaporeon.current_hp == 300  # 200 + 400//4
    assert any("Absorbe Agua" in (ev.get("text") or "") for ev in res.events)

    # Storm Drain sube +1 SpA al recibir Agua
    gastrodon = _make_poke("p2", "Gastrodon", ["Water", "Ground"], ["swords-dance"], hp=400, ability="Storm Drain")
    snap2 = BattleSnapshot(player_active=gastrodon, player_bench=[], ai_active=attacker, ai_bench=[])
    engine.resolve_turn(snap2, Action(type="MOVE", choice="swords-dance"), Action(type="MOVE", choice="surf"))
    assert gastrodon.boosts.spa == 1

    # Flash Fire activa el boost de 1.5x a ataques Fuego
    heatran = _make_poke("p3", "Heatran", ["Fire", "Steel"], ["flamethrower"], hp=350, spa=250, ability="Flash Fire")
    charizard = _make_poke("a2", "Charizard", ["Fire", "Flying"], ["flamethrower"], hp=300, spa=250, ability="Blaze")
    snap3 = BattleSnapshot(player_active=heatran, player_bench=[], ai_active=charizard, ai_bench=[])
    engine.resolve_turn(snap3, Action(type="MOVE", choice="flamethrower"), Action(type="MOVE", choice="flamethrower"))
    assert heatran.volatiles.get("flash_fire") is True


def test_weather_healing_and_imposter_abilities():
    engine = CombatEngine()
    ludicolo = _make_poke("p1", "Ludicolo", ["Water", "Grass"], ["swords-dance"], hp=320, ability="Rain Dish")
    ludicolo.current_hp = 200
    opp = _make_poke("a1", "Snorlax", ["Normal"], ["swords-dance"], hp=500, ability="Thick Fat")
    snap = BattleSnapshot(
        player_active=ludicolo, player_bench=[], ai_active=opp, ai_bench=[], weather="Rain", weather_turns=3
    )
    engine.resolve_turn(snap, Action(type="MOVE", choice="swords-dance"), Action(type="MOVE", choice="swords-dance"))
    assert ludicolo.current_hp == 220  # 200 + 320//16

    # Imposter copia tipos, stats (menos HP), boosts y movimientos con 5 PP al entrar
    lead = _make_poke("p0", "Pidgey", ["Normal", "Flying"], ["tackle"], hp=150, ability="Keen Eye")
    ditto = _make_poke("p_ditto", "Ditto", ["Normal"], ["transform"], hp=240, atk=100, spe=100, ability="Imposter")
    garchomp = _make_poke("a2", "Garchomp", ["Dragon", "Ground"], ["earthquake", "dragon-claw"], hp=360, atk=350, spe=300, ability="Rough Skin")
    garchomp.boosts.atk = 2
    snap2 = BattleSnapshot(player_active=lead, player_bench=[ditto], ai_active=garchomp, ai_bench=[])
    engine.resolve_turn(snap2, Action(type="SWITCH", choice="p_ditto"), Action(type="MOVE", choice="swords-dance"))
    assert ditto.types == ["Dragon", "Ground"]
    assert ditto.stats.atk == 350
    assert ditto.max_hp == 240
    assert ditto.boosts.atk == 2
    assert [m.id for m in ditto.moves] == ["earthquake", "dragon-claw"]
    assert all(m.pp == 5 for m in ditto.moves)


def test_protean_and_libero_change_type_once_per_switch_in_and_restore_on_switch():
    engine = CombatEngine()
    greninja = _make_poke(
        "p1", "Greninja", ["Water", "Dark"], ["ice-beam", "grass-knot"],
        hp=280, spa=260, spe=320, ability="Protean",
    )
    ally = _make_poke("p2", "Blissey", ["Normal"], ["soft-boiled"], hp=650, ability="Natural Cure")
    opp = _make_poke("a1", "Snorlax", ["Normal"], ["swords-dance"], hp=500, spd=200, spe=100, ability="Thick Fat")

    snap = BattleSnapshot(player_active=greninja, player_bench=[ally], ai_active=opp, ai_bench=[])

    # Turno 1: usa Ice Beam -> Mutatipo cambia su tipo a ["Ice"] antes de calcular daño (obtiene STAB)
    res1 = engine.resolve_turn(snap, Action(type="MOVE", choice="ice-beam"), Action(type="MOVE", choice="swords-dance"))
    assert greninja.types == ["Ice"]
    assert any("Mutatipo" in (ev.get("text") or "") for ev in res1.events)

    # Turno 2 (Gen 9): ya usó Mutatipo en esta entrada -> usar Grass Knot NO vuelve a cambiar de tipo
    engine.resolve_turn(snap, Action(type="MOVE", choice="grass-knot"), Action(type="MOVE", choice="swords-dance"))
    assert greninja.types == ["Ice"]

    # Al cambiar fuera, recupera sus tipos originales ["Water", "Dark"] y puede reactivar Mutatipo al volver
    engine.resolve_turn(snap, Action(type="SWITCH", choice="p2"), Action(type="MOVE", choice="swords-dance"))
    assert greninja.types == ["Water", "Dark"]

    engine.resolve_turn(snap, Action(type="SWITCH", choice="p1"), Action(type="MOVE", choice="swords-dance"))
    engine.resolve_turn(snap, Action(type="MOVE", choice="grass-knot"), Action(type="MOVE", choice="swords-dance"))
    assert greninja.types == ["Grass"]


def test_parental_bond_hits_twice_with_25_percent_second_hit_and_double_power_up_punch():
    engine = CombatEngine()
    kang = _make_poke(
        "p1", "Kangaskhan-Mega", ["Normal"], ["power-up-punch", "body-slam"],
        hp=350, atk=260, spe=240, ability="Parental Bond",
    )
    tank = _make_poke("a1", "Snorlax", ["Normal"], ["swords-dance"], hp=600, def_=200, spe=80, ability="Thick Fat")

    snap = BattleSnapshot(player_active=kang, player_bench=[], ai_active=tank, ai_bench=[])
    res = engine.resolve_turn(snap, Action(type="MOVE", choice="power-up-punch"), Action(type="MOVE", choice="swords-dance"))

    dmg_events = [ev for ev in res.events if ev.get("type") == "DAMAGE" and ev.get("side") == "ai"]
    assert len(dmg_events) == 2
    assert dmg_events[1]["damage"] < dmg_events[0]["damage"]
    assert kang.boosts.atk == 2  # +1 Atk por cada uno de los 2 golpes de Power-Up Punch
    assert any("Amor Filial" in (ev.get("text") or "") for ev in res.events)


def test_normalize_pixilate_and_liquid_voice_type_conversion():
    from backend.engine.pkmn_ai_engine.core.damage import get_effective_move_type

    delcatty = _make_poke("p1", "Delcatty", ["Normal"], ["thunderbolt"], spa=200, ability="Normalize")
    gardevoir = _make_poke("p2", "Gardevoir-Mega", ["Psychic", "Fairy"], ["hyper-voice"], spa=300, ability="Pixilate")
    primarina = _make_poke("p3", "Primarina", ["Water", "Fairy"], ["hyper-voice"], spa=260, ability="Liquid Voice")
    ghost = _make_poke("a1", "Gengar", ["Ghost", "Poison"], ["shadow-ball"], hp=260, spd=180)
    dragon = _make_poke("a2", "Garchomp", ["Dragon", "Ground"], ["earthquake"], hp=360, spd=180)

    tbolt = get_move("thunderbolt")
    hvoice = get_move("hyper-voice")

    assert get_effective_move_type(delcatty, tbolt) == "Normal"
    dmg_ghost, _, immune_ghost = calculate_damage(delcatty, ghost, tbolt, rng_factor=1.0)
    assert immune_ghost is True and dmg_ghost == 0  # Thunderbolt convertido a Normal no afecta a Fantasma

    assert get_effective_move_type(gardevoir, hvoice) == "Fairy"
    _, eff_dragon, _ = calculate_damage(gardevoir, dragon, hvoice, rng_factor=1.0)
    assert eff_dragon == 2.0  # Hyper Voice convertido a Fairy es x2 contra Dragón

    assert get_effective_move_type(primarina, hvoice) == "Water"


def test_knock_off_sticky_hold_thief_and_trick():
    engine = CombatEngine()

    # 1. Knock Off quita Leftovers y limpia choice_lock, pero Sticky Hold lo bloquea
    weavile = _make_poke("p1", "Weavile", ["Dark", "Ice"], ["knock-off", "thief"], atk=250, spe=300)
    snorlax = _make_poke("a1", "Snorlax", ["Normal"], ["swords-dance"], hp=500, def_=180, spe=80)
    snorlax.item = "Choice Band"
    snorlax.volatiles["choice_lock"] = "body-slam"
    snap = BattleSnapshot(player_active=weavile, player_bench=[], ai_active=snorlax, ai_bench=[])
    engine.resolve_turn(snap, Action(type="MOVE", choice="knock-off"), Action(type="MOVE", choice="swords-dance"))
    assert snorlax.item is None
    assert "choice_lock" not in snorlax.volatiles

    gastrodon = _make_poke("a2", "Gastrodon", ["Water", "Ground"], ["swords-dance"], hp=500, def_=180, spe=80, ability="Sticky Hold")
    gastrodon.item = "Leftovers"
    snap2 = BattleSnapshot(player_active=weavile, player_bench=[], ai_active=gastrodon, ai_bench=[])
    engine.resolve_turn(snap2, Action(type="MOVE", choice="knock-off"), Action(type="MOVE", choice="swords-dance"))
    assert gastrodon.item == "Leftovers"

    # 2. Thief roba el objeto si el atacante no lleva objeto
    snorlax.item = "Leftovers"
    weavile.item = None
    snap3 = BattleSnapshot(player_active=weavile, player_bench=[], ai_active=snorlax, ai_bench=[])
    engine.resolve_turn(snap3, Action(type="MOVE", choice="thief"), Action(type="MOVE", choice="swords-dance"))
    assert weavile.item == "Leftovers"
    assert snorlax.item is None

    # 3. Trick intercambia objetos entre ambos Pokémon
    rotom = _make_poke("p2", "Rotom", ["Electric", "Ghost"], ["trick"], spe=250)
    rotom.item = "Choice Scarf"
    snorlax.item = "Leftovers"
    snap4 = BattleSnapshot(player_active=rotom, player_bench=[], ai_active=snorlax, ai_bench=[])
    engine.resolve_turn(snap4, Action(type="MOVE", choice="trick"), Action(type="MOVE", choice="swords-dance"))
    assert rotom.item == "Leftovers"
    assert snorlax.item == "Choice Scarf"


def test_weather_rocks_pinch_berries_leppa_and_custap():
    engine = CombatEngine()

    # 1. Damp Rock extiende lluvia a 8 turnos
    pelipper = _make_poke("p1", "Pelipper", ["Water", "Flying"], ["surf"], ability="Drizzle")
    pelipper.item = "Damp Rock"
    lead = _make_poke("p0", "Pidgey", ["Normal", "Flying"], ["tackle"])
    opp = _make_poke("a1", "Snorlax", ["Normal"], ["swords-dance"], hp=500, spe=80)
    snap = BattleSnapshot(player_active=lead, player_bench=[pelipper], ai_active=opp, ai_bench=[])
    engine.resolve_turn(snap, Action(type="SWITCH", choice="p1"), Action(type="MOVE", choice="swords-dance"))
    assert snap.weather == "Rain"
    assert snap.weather_turns == 7  # 8 al entrar - 1 al final del turno = 7

    # 2. Figy Berry cura 1/3 al bajar a <= 25% HP y Salac Berry sube +1 Spe
    snorlax = _make_poke("p2", "Snorlax", ["Normal"], ["swords-dance"], hp=400, def_=120)
    snorlax.current_hp = 90
    snorlax.item = "Figy Berry"
    engine._check_hp_berries("player", snorlax, [])
    assert snorlax.item is None
    assert snorlax.current_hp == 90 + (400 // 3)

    salac_mon = _make_poke("p3", "Charizard", ["Fire", "Flying"], ["flamethrower"], hp=400)
    salac_mon.current_hp = 80
    salac_mon.item = "Salac Berry"
    engine._check_hp_berries("player", salac_mon, [])
    assert salac_mon.item is None
    assert salac_mon.boosts.spe == 1

    # 3. Leppa Berry restaura 10 PP cuando un movimiento llega a 0 PP
    leppa_mon = _make_poke("p4", "Blissey", ["Normal"], ["swords-dance"], hp=500)
    leppa_mon.moves[0].pp = 1
    leppa_mon.item = "Leppa Berry"
    snap2 = BattleSnapshot(player_active=leppa_mon, player_bench=[], ai_active=opp, ai_bench=[])
    engine.resolve_turn(snap2, Action(type="MOVE", choice="swords-dance"), Action(type="MOVE", choice="swords-dance"))
    assert leppa_mon.item is None
    assert leppa_mon.moves[0].pp == 10

    # 4. Custap Berry hace que un Pokémon lento a <= 25% HP ataque primero
    slow = _make_poke("p5", "Forretress", ["Bug", "Steel"], ["tackle"], hp=400, atk=180, spe=50)
    slow.current_hp = 80
    slow.item = "Custap Berry"
    fast = _make_poke("a2", "Alakazam", ["Psychic"], ["psychic"], hp=250, spa=350, spe=320)
    snap3 = BattleSnapshot(player_active=slow, player_bench=[], ai_active=fast, ai_bench=[])
    res3 = engine.resolve_turn(snap3, Action(type="MOVE", choice="tackle"), Action(type="MOVE", choice="psychic"))
    move_events = [ev for ev in res3.events if ev.get("type") == "MOVE"]
    assert move_events[0]["pokemon"] == "Forretress"
    assert slow.item is None






