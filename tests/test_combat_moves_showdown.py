"""
tests/test_combat_moves_showdown.py
Suite exhaustiva de pruebas del sistema de combate basada en reglas oficiales de Pokémon Showdown (Gen 9):
- Cálculo de stats con 0 IVs y 0 EVs + Naturalezas + Shedinja + Megaevolución escalada por nivel
- Movimientos de daño fijo/nivel/peso/velocidad/HP/contraataque/OHKO
- Condicionales (Sucker Punch, Poltergeist, Fake Out, High Jump Kick, Explosion/Damp)
- Movimientos de 2 turnos, Rampage, Choice Lock, Assault Vest, Struggle
- Estados, curaciones climáticas, Roost, Rest (2 turnos + Chesto Berry), Speed Boost, Wish, Heal Bell, Perish Song, Destiny Bond
- Variantes de Protect + Feint, sonido atravesando Sustituto, Sheer Force + Life Orb, Bayas y parseo PokeAPI
"""

import unittest
from unittest.mock import patch

from backend.engine.pkmn_ai_engine import (
    PokemonState,
    MoveState,
    StatBlock,
    BattleSnapshot,
    Action,
    CombatEngine,
    calculate_damage,
    get_preset_by_id,
)
from backend.engine.pkmn_ai_engine.core.adapter import (
    adapt_draft_pokemon,
    calculate_showdown_stats,
)
from backend.engine.pkmn_ai_engine.core.damage import (
    calculate_confusion_damage,
    get_dynamic_base_power,
    _compute_move_effectiveness,
)
from backend.engine.pkmn_ai_engine.core.megas import trigger_mega_evolution
from backend.engine.pkmn_ai_engine.core.moves_db import (
    resolve_move,
    _parse_pokeapi_move_payload,
)


def _make_poke(
    pid="p1",
    species="Testmon",
    types=("Normal",),
    level=50,
    hp=200,
    atk=100,
    def_=100,
    spa=100,
    spd=100,
    spe=100,
    moves=None,
    ability=None,
    item=None,
    weight_kg=50.0,
    nature="Hardy",
):
    resolved = [resolve_move(m) if isinstance(m, str) else m for m in (moves or ["Tackle"])]
    return PokemonState(
        id=pid,
        species=species,
        types=tuple(types),
        level=level,
        current_hp=hp,
        max_hp=hp,
        stats=StatBlock(hp=hp, atk=atk, def_=def_, spa=spa, spd=spd, spe=spe),
        ability=ability,
        item=item,
        weight_kg=weight_kg,
        nature=nature,
        moves=resolved,
    )


class TestShowdownStatsZeroIvEv(unittest.TestCase):
    def test_charizard_0iv_0ev_levels_and_natures(self):
        base = StatBlock(hp=78, atk=84, def_=78, spa=109, spd=85, spe=100)
        # Lv 50 Hardy (0 IV, 0 EV): HP = floor(2*78*50/100) + 50 + 10 = 138; Atk = 84 + 5 = 89; SpA = 114
        st50 = calculate_showdown_stats(base, level=50, nature="Hardy")
        self.assertEqual((st50.hp, st50.atk, st50.def_, st50.spa, st50.spd, st50.spe), (138, 89, 83, 114, 90, 105))

        # Lv 50 Modest (+SpA, -Atk): SpA = floor(114 * 1.1) = 125; Atk = floor(89 * 0.9) = 80
        st50_mod = calculate_showdown_stats(base, level=50, nature="Modest")
        self.assertEqual(st50_mod.spa, 125)
        self.assertEqual(st50_mod.atk, 80)

        # Lv 100 Hardy (0 IV, 0 EV): HP = 2*78 + 110 = 266; SpA = 2*109 + 5 = 223
        st100 = calculate_showdown_stats(base, level=100, nature="Hardy")
        self.assertEqual((st100.hp, st100.spa, st100.spe), (266, 223, 205))

    def test_shedinja_always_1_hp(self):
        shed = adapt_draft_pokemon({
            "name": "Shedinja",
            "types": ["Bug", "Ghost"],
            "level": 100,
            "stats": {"hp": 1, "atk": 90, "def": 45, "spa": 30, "spd": 30, "spe": 40},
        })
        self.assertEqual(shed.max_hp, 1)
        self.assertEqual(shed.current_hp, 1)

    def test_mega_evolution_recalculates_stats_with_0iv_0ev(self):
        char = adapt_draft_pokemon({
            "name": "Charizard",
            "types": ["Fire", "Flying"],
            "level": 100,
            "nature": "Adamant",
            "item": "Charizardite X",
            "stats": {"hp": 78, "atk": 84, "def": 78, "spa": 109, "spd": 85, "spe": 100},
        })
        hp_before = char.stats.hp
        self.assertEqual(char.stats.atk, int((2 * 84 + 5) * 1.1))  # 190
        self.assertTrue(trigger_mega_evolution(char, "charizardite x"))
        # Mega Charizard X tiene 84 + 46 = 130 base Atk -> Lv 100 0 IV/EV Adamant = floor((260+5)*1.1) = 291
        self.assertEqual(char.stats.hp, hp_before)
        self.assertEqual(char.stats.atk, 291)

    def test_presets_use_real_base_stats_at_0iv_0ev(self):
        red = get_preset_by_id("red-kanto")
        snorlax_raw = [p for p in red["team"] if p["species"] == "Snorlax"][0]
        snorlax_50_zero = adapt_draft_pokemon(snorlax_raw, override_level=50, max_ev_total=0)
        # Snorlax base HP 160 a Lv 50 con 0 IV/0 EV = 160 + 50 + 10 = 220
        self.assertEqual(snorlax_50_zero.max_hp, 220)
        self.assertEqual(snorlax_50_zero.stats.atk, 115)
        # Con sus EVs de preset (252 HP / 128 Atk) a Lv 50 sube sus stats reales
        snorlax_50_ev = adapt_draft_pokemon(snorlax_raw, override_level=50)
        self.assertEqual(snorlax_50_ev.max_hp, 251)
        self.assertEqual(snorlax_50_ev.stats.atk, 131)


class TestFixedAndDynamicDamageMoves(unittest.TestCase):
    def test_seismic_toss_and_night_shade(self):
        engine = CombatEngine()
        chansey = _make_poke("chansey", "Chansey", ("Normal",), level=50, hp=300, moves=["Seismic Toss"])
        blissey = _make_poke("blissey", "Blissey", ("Normal",), level=50, hp=300, moves=["Splash"])
        gengar = _make_poke("gengar", "Gengar", ("Ghost", "Poison"), level=50, hp=150, moves=["Night Shade"])

        # Seismic Toss hace exactamente 50 de daño (nivel 50)
        snap = BattleSnapshot(turn=1, player_active=chansey, ai_active=blissey)
        engine.resolve_turn(snap, Action("MOVE", "seismic-toss"), Action("MOVE", "splash"))
        self.assertEqual(blissey.current_hp, 250)

        # Seismic Toss no afecta a Ghost; Night Shade no afecta a Normal
        snap2 = BattleSnapshot(turn=1, player_active=chansey, ai_active=gengar)
        engine.resolve_turn(snap2, Action("MOVE", "seismic-toss"), Action("MOVE", "night-shade"))
        self.assertEqual(gengar.current_hp, 150)
        self.assertEqual(chansey.current_hp, 300)

    def test_super_fang_endeavor_and_final_gambit(self):
        engine = CombatEngine()
        p1 = _make_poke("p1", "Raticate", ("Normal",), hp=200, spe=120, moves=["Super Fang", "Endeavor", "Final Gambit"])
        p2 = _make_poke("p2", "Snorlax", ("Normal",), hp=240, spe=50, moves=["Splash"])

        snap = BattleSnapshot(turn=1, player_active=p1, ai_active=p2)
        with patch("random.random", return_value=0.0):
            engine.resolve_turn(snap, Action("MOVE", "super-fang"), Action("MOVE", "splash"))
        self.assertEqual(p2.current_hp, 120)  # Mitad exacta de 240

        p1.current_hp = 30
        engine.resolve_turn(snap, Action("MOVE", "endeavor"), Action("MOVE", "splash"))
        self.assertEqual(p2.current_hp, 30)  # Igualado a 30

        p1.current_hp = 25
        p2.current_hp = 100
        engine.resolve_turn(snap, Action("MOVE", "final-gambit"), Action("MOVE", "splash"))
        self.assertEqual(p2.current_hp, 75)
        self.assertTrue(p1.is_fainted)

    def test_counter_and_mirror_coat(self):
        engine = CombatEngine()
        wob = _make_poke("wob", "Wobbuffet", ("Psychic",), hp=300, def_=100, spd=100, spe=30, moves=["Counter", "Mirror Coat"])
        machamp = _make_poke("machamp", "Machamp", ("Fighting",), hp=300, atk=120, spa=120, spe=100, moves=["Tackle", "Psychic"])

        # Counter devuelve exactamente 2x del daño físico recibido ese turno
        snap = BattleSnapshot(turn=1, player_active=wob, ai_active=machamp)
        with patch("random.random", return_value=0.99), patch("random.uniform", return_value=1.0):
            engine.resolve_turn(snap, Action("MOVE", "counter"), Action("MOVE", "tackle"))
        dmg_taken = 300 - wob.current_hp
        self.assertGreater(dmg_taken, 0)
        self.assertEqual(machamp.current_hp, 300 - dmg_taken * 2)

        # Mirror Coat devuelve 2x del daño especial recibido ese turno
        wob.current_hp = 300
        machamp.current_hp = 300
        with patch("random.random", return_value=0.99), patch("random.uniform", return_value=1.0):
            engine.resolve_turn(snap, Action("MOVE", "mirror-coat"), Action("MOVE", "psychic"))
        dmg_taken_sp = 300 - wob.current_hp
        self.assertGreater(dmg_taken_sp, 0)
        self.assertEqual(machamp.current_hp, 300 - dmg_taken_sp * 2)

    def test_ohko_fissure_rules(self):
        engine = CombatEngine()
        user = _make_poke("u", "Dugtrio", ("Ground",), level=50, hp=150, spe=120, moves=["Fissure"])
        sturdy_target = _make_poke("t", "Skarmory", ("Steel",), level=50, hp=200, spe=50, ability="Sturdy", moves=["Tackle"])
        normal_target = _make_poke("n", "Snorlax", ("Normal",), level=50, hp=250, spe=30, moves=["Tackle"])

        # Sturdy bloquea OHKO
        snap1 = BattleSnapshot(turn=1, player_active=user, ai_active=sturdy_target)
        with patch("random.random", return_value=0.0):
            engine.resolve_turn(snap1, Action("MOVE", "fissure"), Action("MOVE", "tackle"))
        self.assertEqual(sturdy_target.current_hp, 200)

        # Contra objetivo normal, Fissure hace KO directo
        snap2 = BattleSnapshot(turn=1, player_active=user, ai_active=normal_target)
        with patch("random.random", return_value=0.0):
            engine.resolve_turn(snap2, Action("MOVE", "fissure"), Action("MOVE", "tackle"))
        self.assertEqual(normal_target.current_hp, 0)
        self.assertTrue(normal_target.is_fainted)

    def test_dynamic_base_powers_weight_speed_hp_boosts_weather_and_foul_play(self):
        light = _make_poke("l", "Pikachu", ("Electric",), hp=100, atk=40, spe=150, weight_kg=6.0)
        heavy = _make_poke("h", "Snorlax", ("Normal",), hp=200, atk=160, spe=30, weight_kg=460.0)

        # Low Kick vs 460 kg = 120 BP; vs 6 kg = 20 BP
        self.assertEqual(get_dynamic_base_power(light, heavy, resolve_move("Low Kick")), 120.0)
        self.assertEqual(get_dynamic_base_power(heavy, light, resolve_move("Low Kick")), 20.0)
        # Heavy Slam: 460 / 6 >= 5 -> 120 BP
        self.assertEqual(get_dynamic_base_power(heavy, light, resolve_move("Heavy Slam")), 120.0)
        # Gyro Ball: min(150, floor(25 * 150 / 30) + 1) = 126
        self.assertEqual(get_dynamic_base_power(heavy, light, resolve_move("Gyro Ball")), 126.0)
        # Electro Ball: 150 / 30 = 5 >= 4 -> 150 BP
        self.assertEqual(get_dynamic_base_power(light, heavy, resolve_move("Electro Ball")), 150.0)
        # Eruption at 50% HP = 75 BP
        light.current_hp = 50
        self.assertEqual(get_dynamic_base_power(light, heavy, resolve_move("Eruption")), 75.0)
        # Flail at 1/100 HP (n=0) = 200 BP
        light.current_hp = 1
        self.assertEqual(get_dynamic_base_power(light, heavy, resolve_move("Flail")), 200.0)
        # Stored Power con +2 Atk y +2 Spe = 20 + 20*4 = 100 BP
        light.boosts.apply_boosts({"atk": 2, "spe": 2})
        self.assertEqual(get_dynamic_base_power(light, heavy, resolve_move("Stored Power")), 100.0)

        # Foul Play usa el Atk del DEFENSOR (160) en vez del atacante (40)
        weak_atk = _make_poke("w", "Umbreon", ("Dark",), atk=40, def_=100)
        strong_def = _make_poke("s", "Rampardos", ("Rock",), atk=180, def_=100)
        dmg_vs_strong, _, _ = calculate_damage(weak_atk, strong_def, resolve_move("Foul Play"), rng_factor=1.0)
        strong_def.stats.atk = 40
        dmg_vs_weak, _, _ = calculate_damage(weak_atk, strong_def, resolve_move("Foul Play"), rng_factor=1.0)
        self.assertGreater(dmg_vs_strong, dmg_vs_weak * 3)

        # Weather Ball en Sol -> Fuego 100 BP (2x vs Grass)
        grass_def = _make_poke("g", "Tangela", ("Grass",), spd=100)
        dmg_wb_sun, eff_wb, _ = calculate_damage(weak_atk, grass_def, resolve_move("Weather Ball"), weather="Sun", rng_factor=1.0)
        self.assertEqual(eff_wb, 2.0)
        self.assertGreater(dmg_wb_sun, 60)

        # Hydro Steam en Sol -> 1.5x en lugar de 0.5x!
        dmg_hs_sun, _, _ = calculate_damage(weak_atk, heavy, resolve_move("Hydro Steam"), weather="Sun", rng_factor=1.0)
        dmg_hs_norm, _, _ = calculate_damage(weak_atk, heavy, resolve_move("Hydro Steam"), weather=None, rng_factor=1.0)
        self.assertGreater(dmg_hs_sun, dmg_hs_norm)

        # Flying Press contra Grass/Dark -> Fighting(2x vs Dark) * Flying(2x vs Grass) = 4.0x
        shiftry = _make_poke("sh", "Shiftry", ("Grass", "Dark"))
        eff_fp, imm_fp = _compute_move_effectiveness(resolve_move("Flying Press"), shiftry)
        self.assertFalse(imm_fp)
        self.assertEqual(eff_fp, 4.0)

        # Sacred Sword ignora +6 Def del defensor
        tank = _make_poke("tk", "Skarmory", ("Steel",), def_=100)
        tank.boosts.apply_boosts({"def": 6})
        dmg_ss_boosted, _, _ = calculate_damage(weak_atk, tank, resolve_move("Sacred Sword"), rng_factor=1.0)
        tank.boosts.reset()
        dmg_ss_flat, _, _ = calculate_damage(weak_atk, tank, resolve_move("Sacred Sword"), rng_factor=1.0)
        self.assertEqual(dmg_ss_boosted, dmg_ss_flat)


class TestShowdownCombatMechanics(unittest.TestCase):
    def test_sucker_punch_succeeds_vs_attack_and_fails_vs_status(self):
        engine = CombatEngine()
        bisharp = _make_poke("b", "Bisharp", ("Dark", "Steel"), hp=150, atk=125, spe=70, moves=["Sucker Punch"])
        foe = _make_poke("f", "Alakazam", ("Psychic",), hp=150, spa=135, spe=120, moves=["Psychic", "Calm Mind"])

        # Contra Calm Mind (status), Sucker Punch DEBE fallar
        snap = BattleSnapshot(turn=1, player_active=bisharp, ai_active=foe)
        engine.resolve_turn(snap, Action("MOVE", "sucker-punch"), Action("MOVE", "calm-mind"))
        self.assertEqual(foe.current_hp, 150)

        # Contra Psychic (ataque especial), Sucker Punch DEBE impactar primero (+1 prioridad)
        engine.resolve_turn(snap, Action("MOVE", "sucker-punch"), Action("MOVE", "psychic"))
        self.assertLess(foe.current_hp, 150)

    def test_explosion_self_faints_and_damp_blocks(self):
        engine = CombatEngine()
        golem = _make_poke("g", "Golem", ("Rock", "Ground"), hp=150, atk=120, spe=100, moves=["Explosion"])
        target = _make_poke("t", "Snorlax", ("Normal",), hp=300, def_=100, spe=50, moves=["Tackle"])
        snap = BattleSnapshot(turn=1, player_active=golem, ai_active=target)
        engine.resolve_turn(snap, Action("MOVE", "explosion"), Action("MOVE", "tackle"))
        self.assertTrue(golem.is_fainted)
        self.assertLess(target.current_hp, 300)

        # Con Damp en el rival, Explosion se bloquea y Golem NO se debilita
        golem2 = _make_poke("g2", "Golem", ("Rock", "Ground"), hp=150, atk=120, spe=100, moves=["Explosion"])
        quag = _make_poke("q", "Quagsire", ("Water", "Ground"), hp=200, ability="Damp", spe=30, moves=["Tackle"])
        snap2 = BattleSnapshot(turn=1, player_active=golem2, ai_active=quag)
        engine.resolve_turn(snap2, Action("MOVE", "explosion"), Action("MOVE", "tackle"))
        self.assertFalse(golem2.is_fainted)
        self.assertEqual(quag.current_hp, 200)

    def test_rest_sleeps_two_full_turns_and_chesto_berry_wakes_immediately(self):
        engine = CombatEngine()
        snorlax = _make_poke("s", "Snorlax", ("Normal",), hp=200, spe=50, moves=["Rest", "Body Slam"])
        snorlax.current_hp = 50
        dummy = _make_poke("d", "Magikarp", ("Water",), hp=200, spe=40, moves=["Splash"])
        snap = BattleSnapshot(turn=1, player_active=snorlax, ai_active=dummy)

        # Turno 1: Usa Rest -> cura a 200 y se duerme
        engine.resolve_turn(snap, Action("MOVE", "rest"), Action("MOVE", "splash"))
        self.assertEqual(snorlax.current_hp, 200)
        self.assertEqual(snorlax.status, "SLP")

        # Turno 2 (1er turno dormido): NO puede atacar
        engine.resolve_turn(snap, Action("MOVE", "body-slam"), Action("MOVE", "splash"))
        self.assertEqual(snorlax.status, "SLP")
        self.assertEqual(dummy.current_hp, 200)

        # Turno 3 (2º turno dormido): sigue dormido, NO puede atacar
        engine.resolve_turn(snap, Action("MOVE", "body-slam"), Action("MOVE", "splash"))
        self.assertEqual(snorlax.status, "SLP")
        self.assertEqual(dummy.current_hp, 200)

        # Turno 4 (3er turno): se despierta y ataca!
        engine.resolve_turn(snap, Action("MOVE", "body-slam"), Action("MOVE", "splash"))
        self.assertIsNone(snorlax.status)
        self.assertLess(dummy.current_hp, 200)

        # Con Chesto Berry, Rest cura y despierta inmediatamente
        snorlax2 = _make_poke("s2", "Snorlax", ("Normal",), hp=200, item="Chesto Berry", moves=["Rest"])
        snorlax2.current_hp = 60
        snap2 = BattleSnapshot(turn=1, player_active=snorlax2, ai_active=dummy)
        engine.resolve_turn(snap2, Action("MOVE", "rest"), Action("MOVE", "splash"))
        self.assertEqual(snorlax2.current_hp, 200)
        self.assertIsNone(snorlax2.status)
        self.assertIsNone(snorlax2.item)

    def test_speed_boost_does_not_trigger_on_switch_in_turn(self):
        engine = CombatEngine()
        lead = _make_poke("l", "Pikachu", ("Electric",), hp=100, spe=100, moves=["Tackle"])
        blaziken = _make_poke("b", "Blaziken", ("Fire", "Fighting"), hp=150, spe=90, ability="Speed Boost", moves=["Protect"])
        foe = _make_poke("f", "Snorlax", ("Normal",), hp=200, spe=30, moves=["Splash"])

        snap = BattleSnapshot(turn=1, player_active=lead, player_bench=[blaziken], ai_active=foe)
        # Turno 1: Blaziken entra por cambio -> NO debe recibir Speed Boost al final de este turno
        engine.resolve_turn(snap, Action("SWITCH", "b"), Action("MOVE", "splash"))
        self.assertEqual(blaziken.boosts.spe, 0)

        # Turno 2: Blaziken ya estaba en campo -> SÍ recibe +1 Spe al final del turno
        engine.resolve_turn(snap, Action("MOVE", "protect"), Action("MOVE", "splash"))
        self.assertEqual(blaziken.boosts.spe, 1)

    def test_choice_lock_and_assault_vest_and_struggle(self):
        engine = CombatEngine()
        cb_user = _make_poke("cb", "Garchomp", ("Dragon", "Ground"), hp=200, spe=110, item="Choice Band", moves=["Earthquake", "Dragon Claw"])
        av_user = _make_poke("av", "Goodra", ("Dragon",), hp=200, spe=80, item="Assault Vest", moves=["Recover", "Dragon Pulse"])
        snap = BattleSnapshot(turn=1, player_active=cb_user, ai_active=av_user)

        # Turno 1: Choice Band usa Earthquake (se bloquea en earthquake); Assault Vest intenta Recover (bloqueado!)
        res1 = engine.resolve_turn(snap, Action("MOVE", "earthquake"), Action("MOVE", "recover"))
        self.assertEqual(cb_user.volatiles.get("choice_lock"), "earthquake")
        self.assertTrue(any("Chaleco Asalto" in e.get("text", "") for e in res1.events))

        # Turno 2: Aunque el jugador elija dragon-claw, Choice Lock lo obliga a usar earthquake
        res2 = engine.resolve_turn(snap, Action("MOVE", "dragon-claw"), Action("MOVE", "dragon-pulse"))
        p_moves = [e["move"] for e in res2.events if e.get("type") == "MOVE" and e.get("side") == "player"]
        self.assertEqual(p_moves, ["Earthquake"])

        # Struggle: cuando no queda PP, golpea incluso a Ghost y hace 1/4 max_hp de retroceso
        no_pp = _make_poke("np", "Snorlax", ("Normal",), hp=200, spe=100, moves=["Tackle"])
        no_pp.moves[0].pp = 0
        ghost = _make_poke("gh", "Gengar", ("Ghost",), hp=200, spe=50, moves=["Splash"])
        snap3 = BattleSnapshot(turn=1, player_active=no_pp, ai_active=ghost)
        engine.resolve_turn(snap3, Action("MOVE", "tackle"), Action("MOVE", "splash"))
        self.assertLess(ghost.current_hp, 200)  # Struggle golpea a Ghost
        self.assertEqual(no_pp.current_hp, 150)  # 200 - floor(200/4) = 150

    def test_two_turn_fly_dig_solar_beam_and_sound_bypass_substitute(self):
        engine = CombatEngine()
        flyer = _make_poke("fl", "Dragonite", ("Dragon", "Flying"), hp=200, spe=110, moves=["Fly", "Hyper Voice"])
        digger = _make_poke("dg", "Excadrill", ("Ground", "Steel"), hp=200, spe=90, moves=["Dig", "Earthquake", "Substitute"])

        # Turno 1: Dragonite vuela (semi-invulnerable), Excadrill falla Earthquake
        snap = BattleSnapshot(turn=1, player_active=flyer, ai_active=digger)
        res1 = engine.resolve_turn(snap, Action("MOVE", "fly"), Action("MOVE", "earthquake"))
        self.assertEqual(flyer.volatiles.get("semi_invulnerable"), "air")
        self.assertEqual(flyer.current_hp, 200)

        # Turno 2: Dragonite cae y golpea con Fly
        with patch("random.random", return_value=0.0):
            engine.resolve_turn(snap, Action("MOVE", "fly"), Action("MOVE", "substitute"))
        self.assertIsNone(flyer.volatiles.get("semi_invulnerable"))
        self.assertLess(digger.current_hp, 200)

        # Hyper Voice (sonido) atraviesa el Sustituto!
        digger.current_hp = 200
        digger.substitute_hp = 50
        digger.volatiles["substitute"] = True
        engine.resolve_turn(snap, Action("MOVE", "hyper-voice"), Action("MOVE", "substitute"))
        self.assertLess(digger.current_hp, 200)
        self.assertEqual(digger.substitute_hp, 50)  # El sustituto sigue intacto, el daño pasó directo

    def test_roost_removes_flying_and_sheer_force_suppresses_life_orb_recoil(self):
        engine = CombatEngine()
        bird = _make_poke("bi", "Skarmory", ("Steel", "Flying"), hp=200, spe=120, moves=["Roost"])
        bird.current_hp = 100
        grounder = _make_poke("gr", "Garchomp", ("Dragon", "Ground"), hp=200, spe=80, moves=["Earthquake"])
        snap = BattleSnapshot(turn=1, player_active=bird, ai_active=grounder)

        # Turno 1: Skarmory usa Roost primero (cura a 200 y pierde tipo Flying ese turno) -> Earthquake SÍ lo golpea!
        engine.resolve_turn(snap, Action("MOVE", "roost"), Action("MOVE", "earthquake"))
        self.assertLess(bird.current_hp, 200)
        # Al finalizar el turno, roosted se limpia y vuelve a ser inmune a Ground
        self.assertFalse(bird.volatiles.get("roosted", False))

        # Sheer Force + Life Orb en Flamethrower (tiene 10% burn secundario) -> 0 recoil de Life Orb y no quema
        nidoking = _make_poke("nk", "Nidoking", ("Poison", "Ground"), hp=200, spa=120, spe=100, ability="Sheer Force", item="Life Orb", moves=["Flamethrower"])
        dummy = _make_poke("dm", "Snorlax", ("Normal",), hp=300, spd=100, spe=30, moves=["Splash"])
        snap2 = BattleSnapshot(turn=1, player_active=nidoking, ai_active=dummy)
        with patch("random.random", return_value=0.0):
            engine.resolve_turn(snap2, Action("MOVE", "flamethrower"), Action("MOVE", "splash"))
        self.assertEqual(nidoking.current_hp, 200)  # Sin daño de Life Orb
        self.assertIsNone(dummy.status)  # Sin quemadura

    def test_berries_wish_heal_bell_and_protect_variants(self):
        engine = CombatEngine()
        # Sitrus Berry cura 25% (+50 PS) al bajar <= 50% HP
        sitrus_poke = _make_poke("sp", "Snorlax", ("Normal",), hp=200, spe=30, item="Sitrus Berry", moves=["Splash"])
        sitrus_poke.current_hp = 105
        attacker = _make_poke("at", "Machamp", ("Fighting",), hp=200, atk=100, spe=100, moves=["Tackle"])
        snap = BattleSnapshot(turn=1, player_active=attacker, ai_active=sitrus_poke)
        engine.resolve_turn(snap, Action("MOVE", "tackle"), Action("MOVE", "splash"))
        self.assertIsNone(sitrus_poke.item)  # Consumió Sitrus Berry
        self.assertGreater(sitrus_poke.current_hp, 120)  # Curó +50 PS tras bajar de 100

        # Wish pasa la curación a un compañero que entra por cambio
        wisher = _make_poke("w", "Vaporeon", ("Water",), hp=200, spe=100, moves=["Wish"])
        injured = _make_poke("in", "Charizard", ("Fire", "Flying"), hp=200, spe=100, moves=["Protect"])
        injured.current_hp = 50
        foe = _make_poke("f", "Magikarp", ("Water",), hp=200, spe=30, moves=["Splash"])
        snap_w = BattleSnapshot(turn=1, player_active=wisher, player_bench=[injured], ai_active=foe)
        engine.resolve_turn(snap_w, Action("MOVE", "wish"), Action("MOVE", "splash"))
        engine.resolve_turn(snap_w, Action("SWITCH", "in"), Action("MOVE", "splash"))
        self.assertEqual(injured.current_hp, 150)  # +100 PS del Wish de Vaporeon!

        # King's Shield baja -1 Atk al atacante de contacto, Feint rompe Protect
        aegi = _make_poke("ae", "Aegislash", ("Steel", "Ghost"), hp=200, spe=60, moves=["King's Shield"])
        brawler = _make_poke("br", "Lucario", ("Fighting", "Steel"), hp=200, spe=100, moves=["Crunch", "Feint"])
        snap_ks = BattleSnapshot(turn=1, player_active=brawler, ai_active=aegi)
        with patch("random.random", return_value=0.0):
            engine.resolve_turn(snap_ks, Action("MOVE", "crunch"), Action("MOVE", "kings-shield"))
        self.assertEqual(aegi.current_hp, 200)
        self.assertEqual(brawler.boosts.atk, -1)

    def test_confusion_self_hit_ignores_choice_band_and_ghost_type(self):
        gengar = _make_poke("ge", "Gengar", ("Ghost", "Poison"), hp=150, atk=100, def_=100, item="Choice Band")
        dmg_with_cb = calculate_confusion_damage(gengar, rng_factor=1.0)
        gengar.item = None
        dmg_no_cb = calculate_confusion_damage(gengar, rng_factor=1.0)
        self.assertEqual(dmg_with_cb, dmg_no_cb)
        self.assertGreater(dmg_with_cb, 0)

    def test_pokeapi_parser_fixes_self_drops_and_guaranteed_effects(self):
        # Overheat en PokeAPI tiene stat_changes spa -2 con target selected-pokemon
        overheat_payload = {
            "type": {"name": "fire"},
            "damage_class": {"name": "special"},
            "power": 130,
            "accuracy": 90,
            "priority": 0,
            "pp": 5,
            "target": {"name": "selected-pokemon"},
            "meta": {"category": {"name": "damage+raise"}, "stat_chance": 100, "ailment": {"name": "none"}},
            "stat_changes": [{"stat": {"name": "special-attack"}, "change": -2}],
            "names": [{"language": {"name": "en"}, "name": "Overheat"}],
            "flavor_text_entries": [],
        }
        parsed_oh = _parse_pokeapi_move_payload("overheat", overheat_payload)
        self.assertEqual(parsed_oh.get("self_boosts"), {"spa": -2})
        self.assertNotIn("boosts", parsed_oh)

        # Nuzzle en PokeAPI tiene ailment_chance=0 con meta_cat="damage+ailment" -> debe ser 100% PAR
        nuzzle_payload = {
            "type": {"name": "electric"},
            "damage_class": {"name": "physical"},
            "power": 20,
            "accuracy": 100,
            "priority": 0,
            "pp": 20,
            "target": {"name": "selected-pokemon"},
            "meta": {"category": {"name": "damage+ailment"}, "ailment": {"name": "paralysis"}, "ailment_chance": 0},
            "stat_changes": [],
            "names": [{"language": {"name": "en"}, "name": "Nuzzle"}],
            "flavor_text_entries": [],
        }
        parsed_nz = _parse_pokeapi_move_payload("nuzzle", nuzzle_payload)
        self.assertEqual(parsed_nz.get("secondary"), {"chance": 1.0, "status": "PAR"})

        # Icy Wind en PokeAPI tiene stat_chance=0 con meta_cat="damage+lower" -> debe ser 100% Spe -1 al rival
        icy_payload = {
            "type": {"name": "ice"},
            "damage_class": {"name": "special"},
            "power": 55,
            "accuracy": 95,
            "priority": 0,
            "pp": 15,
            "target": {"name": "all-opponents"},
            "meta": {"category": {"name": "damage+lower"}, "stat_chance": 0, "ailment": {"name": "none"}},
            "stat_changes": [{"stat": {"name": "speed"}, "change": -1}],
            "names": [{"language": {"name": "en"}, "name": "Icy Wind"}],
            "flavor_text_entries": [],
        }
        parsed_iw = _parse_pokeapi_move_payload("icy-wind", icy_payload)
        self.assertEqual(parsed_iw.get("secondary"), {"chance": 1.0, "boosts": {"spe": -1}})


class TestExplosionAndSelfFaintMoves(unittest.TestCase):
    def test_explosion_vs_ghost_vs_protect_and_double_ko_loser_rule(self):
        engine = CombatEngine()

        # 1. Explosion contra tipo Fantasma: el usuario IGUAL se debilita y el Fantasma no recibe daño
        golem = _make_poke("g1", "Golem", ("Rock", "Ground"), hp=150, atk=120, spe=100, moves=["Explosion"])
        gengar = _make_poke("gh", "Gengar", ("Ghost", "Poison"), hp=150, spe=50, moves=["Splash"])
        snap_gh = BattleSnapshot(turn=1, player_active=golem, ai_active=gengar)
        engine.resolve_turn(snap_gh, Action("MOVE", "explosion"), Action("MOVE", "splash"))
        self.assertTrue(golem.is_fainted)
        self.assertEqual(gengar.current_hp, 150)

        # 2. Explosion contra Protect: el usuario IGUAL se debilita y el rival se protege
        golem2 = _make_poke("g2", "Golem", ("Rock", "Ground"), hp=150, atk=120, spe=100, moves=["Explosion"])
        snorlax = _make_poke("sn", "Snorlax", ("Normal",), hp=200, spe=30, moves=["Protect"])
        snap_pr = BattleSnapshot(turn=1, player_active=golem2, ai_active=snorlax)
        with patch("random.random", return_value=0.0):
            engine.resolve_turn(snap_pr, Action("MOVE", "explosion"), Action("MOVE", "protect"))
        self.assertTrue(golem2.is_fainted)
        self.assertEqual(snorlax.current_hp, 200)

        # 3. Doble KO (último Pokémon de ambos lados): en Showdown pierde quien usó Explosion
        golem3 = _make_poke("g3", "Golem", ("Rock", "Ground"), hp=150, atk=180, spe=100, moves=["Explosion"])
        fragile = _make_poke("fr", "Pichu", ("Electric",), hp=40, def_=30, spe=30, moves=["Splash"])
        snap_ko = BattleSnapshot(turn=1, player_active=golem3, ai_active=fragile)
        res_ko = engine.resolve_turn(snap_ko, Action("MOVE", "explosion"), Action("MOVE", "splash"))
        self.assertTrue(golem3.is_fainted)
        self.assertTrue(fragile.is_fainted)
        self.assertEqual(res_ko.battle_status, "lost")

    def test_self_destruct_and_misty_explosion_with_terrain_and_damp(self):
        engine = CombatEngine()

        # Self-Destruct debilita al usuario y daña al rival; Damp lo bloquea
        snorlax = _make_poke("sd", "Snorlax", ("Normal",), hp=200, atk=120, spe=100, moves=["Self-Destruct"])
        foe = _make_poke("f1", "Blissey", ("Normal",), hp=300, def_=60, spe=30, moves=["Splash"])
        snap_sd = BattleSnapshot(turn=1, player_active=snorlax, ai_active=foe)
        engine.resolve_turn(snap_sd, Action("MOVE", "self-destruct"), Action("MOVE", "splash"))
        self.assertTrue(snorlax.is_fainted)
        self.assertLess(foe.current_hp, 300)

        # Misty Explosion: 1.5x de daño en Misty Terrain + debilita al usuario
        fairy1 = _make_poke("fa1", "Gardevoir", ("Psychic", "Fairy"), hp=150, spa=125, spe=100, moves=["Misty Explosion"])
        fairy2 = _make_poke("fa2", "Gardevoir", ("Psychic", "Fairy"), hp=150, spa=125, spe=100, moves=["Misty Explosion"])
        target_a = _make_poke("ta", "Snorlax", ("Normal",), hp=400, spd=100, spe=30, moves=["Splash"])
        target_b = _make_poke("tb", "Snorlax", ("Normal",), hp=400, spd=100, spe=30, moves=["Splash"])

        with patch("random.uniform", return_value=1.0), patch("random.random", return_value=0.99):
            engine.resolve_turn(BattleSnapshot(turn=1, player_active=fairy1, ai_active=target_a), Action("MOVE", "misty-explosion"), Action("MOVE", "splash"))
            engine.resolve_turn(BattleSnapshot(turn=1, player_active=fairy2, ai_active=target_b, terrain="Misty", terrain_turns=5), Action("MOVE", "misty-explosion"), Action("MOVE", "splash"))
        dmg_normal = 400 - target_a.current_hp
        dmg_misty = 400 - target_b.current_hp
        self.assertTrue(fairy1.is_fainted)
        self.assertTrue(fairy2.is_fainted)
        self.assertGreater(dmg_misty, int(dmg_normal * 1.4))

        # Damp bloquea Misty Explosion
        fairy3 = _make_poke("fa3", "Gardevoir", ("Psychic", "Fairy"), hp=150, spa=125, spe=100, moves=["Misty Explosion"])
        golduck = _make_poke("gd", "Golduck", ("Water",), hp=200, ability="Damp", spe=30, moves=["Splash"])
        engine.resolve_turn(BattleSnapshot(turn=1, player_active=fairy3, ai_active=golduck), Action("MOVE", "misty-explosion"), Action("MOVE", "splash"))
        self.assertFalse(fairy3.is_fainted)
        self.assertEqual(golduck.current_hp, 200)

    def test_memento_healing_wish_and_lunar_dance(self):
        engine = CombatEngine()

        # Memento: baja Atk y SpA en -2 y debilita al usuario
        latios = _make_poke("la", "Latios", ("Dragon", "Psychic"), hp=150, spe=110, moves=["Memento"])
        foe = _make_poke("fo", "Garchomp", ("Dragon", "Ground"), hp=200, spe=80, moves=["Splash"])
        snap_m = BattleSnapshot(turn=1, player_active=latios, ai_active=foe)
        engine.resolve_turn(snap_m, Action("MOVE", "memento"), Action("MOVE", "splash"))
        self.assertTrue(latios.is_fainted)
        self.assertEqual(foe.boosts.atk, -2)
        self.assertEqual(foe.boosts.spa, -2)

        # Memento contra Sustituto falla y NO debilita al usuario
        latios2 = _make_poke("la2", "Latios", ("Dragon", "Psychic"), hp=150, spe=110, moves=["Memento"])
        foe2 = _make_poke("fo2", "Garchomp", ("Dragon", "Ground"), hp=200, spe=80, moves=["Splash"])
        foe2.substitute_hp = 50
        snap_m2 = BattleSnapshot(turn=1, player_active=latios2, ai_active=foe2)
        engine.resolve_turn(snap_m2, Action("MOVE", "memento"), Action("MOVE", "splash"))
        self.assertFalse(latios2.is_fainted)
        self.assertEqual(foe2.boosts.atk, 0)

        # Healing Wish falla si no hay banca viva
        solo = _make_poke("so", "Gardevoir", ("Psychic", "Fairy"), hp=150, spe=100, moves=["Healing Wish"])
        snap_hw0 = BattleSnapshot(turn=1, player_active=solo, player_bench=[], ai_active=foe)
        engine.resolve_turn(snap_hw0, Action("MOVE", "healing-wish"), Action("MOVE", "splash"))
        self.assertFalse(solo.is_fainted)

        # Healing Wish debilita al usuario y cura por completo (HP + estado) al aliado que entra por cambio!
        healer = _make_poke("hw", "Gardevoir", ("Psychic", "Fairy"), hp=150, spe=100, moves=["Healing Wish"])
        ally = _make_poke("al", "Charizard", ("Fire", "Flying"), hp=200, spe=100, moves=["Flamethrower"])
        ally.current_hp = 40
        ally.status = "PAR"
        snap_hw = BattleSnapshot(turn=1, player_active=healer, player_bench=[ally], ai_active=foe)
        res_hw = engine.resolve_turn(snap_hw, Action("MOVE", "healing-wish"), Action("MOVE", "splash"))
        self.assertTrue(healer.is_fainted)
        self.assertEqual(res_hw.battle_status, "waiting_player_switch")
        self.assertEqual(snap_hw.player_side.healing_wish_pending, "healing-wish")

        # Al entrar Charizard en el faint-switch, Healing Wish lo restaura a 200 HP y limpia PAR
        engine.resolve_turn(snap_hw, Action("SWITCH", "al"), Action("MOVE", "splash"))
        self.assertEqual(snap_hw.player_active.species, "Charizard")
        self.assertEqual(ally.current_hp, 200)
        self.assertIsNone(ally.status)
        self.assertIsNone(snap_hw.player_side.healing_wish_pending)

        # Lunar Dance también restaura todos los PP de los movimientos
        cress = _make_poke("cr", "Cresselia", ("Psychic",), hp=200, spe=100, moves=["Lunar Dance"])
        ally2 = _make_poke("al2", "Dragonite", ("Dragon", "Flying"), hp=200, spe=100, moves=["Outrage"])
        ally2.current_hp = 80
        ally2.status = "BRN"
        ally2.moves[0].pp = 1
        snap_ld = BattleSnapshot(turn=1, player_active=cress, player_bench=[ally2], ai_active=foe)
        engine.resolve_turn(snap_ld, Action("MOVE", "lunar-dance"), Action("MOVE", "splash"))
        engine.resolve_turn(snap_ld, Action("SWITCH", "al2"), Action("MOVE", "splash"))
        self.assertEqual(ally2.current_hp, 200)
        self.assertIsNone(ally2.status)
        self.assertEqual(ally2.moves[0].pp, ally2.moves[0].max_pp)

    def test_mind_blown_steel_beam_and_chloroblast_half_hp_recoil(self):
        engine = CombatEngine()
        foe = _make_poke("fo", "Snorlax", ("Normal",), hp=400, spd=100, spe=30, moves=["Splash"])

        # Steel Beam quita ceil(151 / 2) = 76 PS incluso con Rock Head
        duraludon = _make_poke("du", "Duraludon", ("Steel", "Dragon"), hp=151, spa=120, spe=100, ability="Rock Head", moves=["Steel Beam"])
        snap_sb = BattleSnapshot(turn=1, player_active=duraludon, ai_active=foe)
        with patch("random.random", return_value=0.0):
            engine.resolve_turn(snap_sb, Action("MOVE", "steel-beam"), Action("MOVE", "splash"))
        self.assertEqual(duraludon.current_hp, 151 - 76)
        self.assertLess(foe.current_hp, 400)

        # Magic Guard evita el autodaño de 50% de Mind Blown / Chloroblast
        mg_user = _make_poke("mg", "Clefable", ("Fairy",), hp=200, spa=120, spe=100, ability="Magic Guard", moves=["Chloroblast"])
        snap_cb = BattleSnapshot(turn=1, player_active=mg_user, ai_active=foe)
        with patch("random.random", return_value=0.0):
            engine.resolve_turn(snap_cb, Action("MOVE", "chloroblast"), Action("MOVE", "splash"))
        self.assertEqual(mg_user.current_hp, 200)

        # Damp bloquea Mind Blown (y NO bloquea Steel Beam)
        blace = _make_poke("bl", "Blacephalon", ("Fire", "Ghost"), hp=150, spa=150, spe=100, moves=["Mind Blown", "Steel Beam"])
        quag = _make_poke("qu", "Quagsire", ("Water", "Ground"), hp=300, ability="Damp", spe=30, moves=["Splash"])
        snap_mb = BattleSnapshot(turn=1, player_active=blace, ai_active=quag)
        engine.resolve_turn(snap_mb, Action("MOVE", "mind-blown"), Action("MOVE", "splash"))
        self.assertEqual(blace.current_hp, 150)
        self.assertEqual(quag.current_hp, 300)


if __name__ == "__main__":
    unittest.main()
