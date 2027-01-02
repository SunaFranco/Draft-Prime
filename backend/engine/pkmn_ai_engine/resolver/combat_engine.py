"""
backend/engine/pkmn_ai_engine/resolver/combat_engine.py
Motor de combate y resolución de turnos para 6v6 Singles (Gen 9 + Megas) basado en Pokémon Showdown:
- sim/battle.ts (orden de fases: Cambios -> Entry Hazards/Abilities -> Megas -> Movimientos -> Residuales)
- sim/battle-actions.ts (precisión/evasión, Protect, Sustituto, multi-hit, secundario, drain/recoil, phazing, pivot)
- sim/conditions.ts (estados BRN, PAR, PSN, TOX progresivo, SLP, FRZ y volátiles flinch, confusion, leech_seed, taunt)
- sim/field.ts (Climas, Terrenos, Trick Room, Stealth Rock, Spikes, Toxic Spikes, Sticky Web, Pantallas y Tailwind)
"""

import random
import math
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
from ..core.models import (
    BattleSnapshot,
    PokemonState,
    MoveState,
    SideConditions,
    Action,
)
from ..core.damage import (
    calculate_damage,
    calculate_confusion_damage,
    get_effective_speed,
    get_effective_move_type,
    get_accuracy_evasion_multiplier,
    get_crit_chance,
    has_sheer_force_boost,
    RESIST_BERRIES,
    _compute_move_effectiveness,
)
from ..core.types import get_type_effectiveness
from ..core.megas import check_can_mega, trigger_mega_evolution
from ..core.text_es import get_move_text_es
from ..ai.tracker import OpponentTracker
from .turn_order import determine_turn_order, get_effective_priority


STAT_LABELS_ES = {
    "atk": "Ataque",
    "def": "Defensa",
    "def_": "Defensa",
    "spa": "Ataque Esp.",
    "spd": "Defensa Esp.",
    "spe": "Velocidad",
    "accuracy": "Precisión",
    "evasion": "Evasión",
}


@dataclass
class TurnResult:
    events: List[Dict[str, Any]] = field(default_factory=list)
    new_snapshot: Optional[BattleSnapshot] = None
    battle_status: str = "in_progress"  # "in_progress", "won", "lost", "waiting_player_switch", "waiting_ai_switch"
    message: str = ""


class CombatEngine:
    """Resuelve un turno completo de combate entre el jugador y la IA siguiendo el ciclo de Pokémon Showdown."""

    def __init__(self, tracker: Optional[OpponentTracker] = None):
        self.tracker: OpponentTracker = tracker or OpponentTracker()
        self._last_self_faint_side: Optional[str] = None

    def resolve_turn(
        self,
        snapshot: BattleSnapshot,
        player_action: Action,
        ai_action: Action,
    ) -> TurnResult:
        events: List[Dict[str, Any]] = []
        self._last_self_faint_side = None

        player_poke = snapshot.player_active
        ai_poke = snapshot.ai_active

        if not player_poke or not ai_poke:
            return TurnResult(
                events=[{"type": "ERROR", "text": "Falta un Pokémon activo en la batalla."}],
                new_snapshot=snapshot,
                battle_status="error",
            )

        player_poke.revealed = True
        ai_poke.revealed = True

        # Reiniciar marcadores efímeros de turno para Sucker Punch / Counter / Mirror Coat / Avalanche / Payback
        for active_p in (player_poke, ai_poke):
            active_p.volatiles.pop("acted_this_turn", None)
            active_p.volatiles.pop("took_damage_this_turn", None)
            active_p.volatiles.pop("last_damage_taken", None)
            active_p.volatiles.pop("last_damage_category", None)
            active_p.volatiles.pop("selected_move_category", None)
            active_p.volatiles.pop("switched_in_this_turn", None)
            active_p.volatiles.pop("pursuit_switch_boost", None)
            active_p.volatiles.pop("custap_active", None)

        # 1. Reemplazos obligatorios tras debilitarse en el turno previo (Faint Switches)
        if player_poke.is_fainted and ai_poke.is_fainted:
            p_is_sw = player_action.type.upper() == "SWITCH"
            ai_is_sw = ai_action.type.upper() == "SWITCH"
            if p_is_sw and ai_is_sw:
                first_sw, _ = determine_turn_order(
                    player_action, player_poke, None,
                    ai_action, ai_poke, None,
                    snapshot=snapshot,
                )
                if first_sw == "player":
                    self._handle_switch("player", player_action.choice, snapshot, events)
                    self._handle_switch("ai", ai_action.choice, snapshot, events)
                else:
                    self._handle_switch("ai", ai_action.choice, snapshot, events)
                    self._handle_switch("player", player_action.choice, snapshot, events)
                return TurnResult(
                    events=events,
                    new_snapshot=snapshot,
                    battle_status=self._check_battle_status(snapshot),
                )
            elif p_is_sw:
                self._handle_switch("player", player_action.choice, snapshot, events)
                return TurnResult(
                    events=events,
                    new_snapshot=snapshot,
                    battle_status=self._check_battle_status(snapshot),
                )
            elif ai_is_sw:
                self._handle_switch("ai", ai_action.choice, snapshot, events)
                return TurnResult(
                    events=events,
                    new_snapshot=snapshot,
                    battle_status=self._check_battle_status(snapshot),
                )

        if player_poke.is_fainted and player_action.type.upper() == "SWITCH":
            self._handle_switch("player", player_action.choice, snapshot, events)
            return TurnResult(
                events=events,
                new_snapshot=snapshot,
                battle_status=self._check_battle_status(snapshot),
            )

        if ai_poke.is_fainted and ai_action.type.upper() == "SWITCH":
            self._handle_switch("ai", ai_action.choice, snapshot, events)
            return TurnResult(
                events=events,
                new_snapshot=snapshot,
                battle_status=self._check_battle_status(snapshot),
            )

        # 2. FASE DE CAMBIOS (SWITCHES) — Prioridad +6 sobre cualquier movimiento
        # Excepción oficial de Showdown: Persecución (Pursuit) intercepta al Pokémon que se retira
        # antes del cambio con doble potencia (80 BP) y sin poder fallar.
        player_switched = False
        ai_switched = False
        pursuit_already_executed_by: Optional[str] = None

        p_wants_switch = player_action.type.upper() == "SWITCH"
        ai_wants_switch = ai_action.type.upper() == "SWITCH"

        if p_wants_switch and ai_wants_switch:
            first_sw, _ = determine_turn_order(
                player_action, player_poke, None,
                ai_action, ai_poke, None,
                snapshot=snapshot,
            )
            if first_sw == "player":
                self._handle_switch("player", player_action.choice, snapshot, events)
                self._handle_switch("ai", ai_action.choice, snapshot, events)
            else:
                self._handle_switch("ai", ai_action.choice, snapshot, events)
                self._handle_switch("player", player_action.choice, snapshot, events)
            player_switched = True
            ai_switched = True
        elif p_wants_switch:
            ai_pre_move = self._resolve_effective_move(ai_poke, ai_action.choice)
            if ai_pre_move and ai_pre_move.id == "pursuit" and not ai_poke.is_fainted and not player_poke.is_fainted:
                if ai_action.mega and not snapshot.ai_mega_used and not ai_poke.is_mega:
                    stone = check_can_mega(ai_poke)
                    if stone and trigger_mega_evolution(ai_poke, stone):
                        snapshot.ai_mega_used = True
                        events.append({
                            "type": "MEGA_EVOLVE",
                            "side": "ai",
                            "pokemon": ai_poke.species,
                            "pokemon_state": ai_poke.to_dict(),
                            "text": f"¡La Mega Piedra de {ai_poke.species} rival reacciona! ¡Ha Megaevolucionado!",
                        })
                        self._trigger_entry_ability("ai", ai_poke, player_poke, snapshot, events)
                events.append({
                    "type": "MESSAGE",
                    "text": f"¡{ai_poke.species} persigue a {player_poke.species} antes de que pueda retirarse!",
                })
                ai_poke.volatiles["pursuit_switch_boost"] = True
                ai_poke.volatiles["selected_move_category"] = ai_pre_move.category
                self._execute_action("ai", ai_poke, ai_action, ai_pre_move, player_poke, "player", snapshot, events)
                ai_poke.volatiles.pop("pursuit_switch_boost", None)
                pursuit_already_executed_by = "ai"
            if not player_poke.is_fainted:
                self._handle_switch("player", player_action.choice, snapshot, events)
                player_switched = True
        elif ai_wants_switch:
            p_pre_move = self._resolve_effective_move(player_poke, player_action.choice)
            if p_pre_move and p_pre_move.id == "pursuit" and not player_poke.is_fainted and not ai_poke.is_fainted:
                if player_action.mega and not snapshot.player_mega_used and not player_poke.is_mega:
                    stone = check_can_mega(player_poke)
                    if stone and trigger_mega_evolution(player_poke, stone):
                        snapshot.player_mega_used = True
                        events.append({
                            "type": "MEGA_EVOLVE",
                            "side": "player",
                            "pokemon": player_poke.species,
                            "pokemon_state": player_poke.to_dict(),
                            "text": f"¡La Mega Piedra de {player_poke.species} reacciona! ¡Ha Megaevolucionado!",
                        })
                        self._trigger_entry_ability("player", player_poke, ai_poke, snapshot, events)
                events.append({
                    "type": "MESSAGE",
                    "text": f"¡{player_poke.species} persigue a {ai_poke.species} antes de que pueda retirarse!",
                })
                player_poke.volatiles["pursuit_switch_boost"] = True
                player_poke.volatiles["selected_move_category"] = p_pre_move.category
                self._execute_action("player", player_poke, player_action, p_pre_move, ai_poke, "ai", snapshot, events)
                player_poke.volatiles.pop("pursuit_switch_boost", None)
                pursuit_already_executed_by = "player"
            if not ai_poke.is_fainted:
                self._handle_switch("ai", ai_action.choice, snapshot, events)
                ai_switched = True

        # Si Persecución ya se ejecutó (con o sin debilitar al rival que salía), el turno de acciones concluyó
        if pursuit_already_executed_by is not None:
            self._apply_end_of_turn_effects(snapshot, events)
            snapshot.turn += 1
            return TurnResult(
                events=events,
                new_snapshot=snapshot,
                battle_status=self._check_battle_status(snapshot),
            )

        # Si ambos cambiaron de Pokémon en el mismo turno, pasamos directo a los efectos de fin de turno
        if player_switched and ai_switched:
            self._apply_end_of_turn_effects(snapshot, events)
            snapshot.turn += 1
            return TurnResult(
                events=events,
                new_snapshot=snapshot,
                battle_status=self._check_battle_status(snapshot),
            )

        current_player = snapshot.player_active
        current_ai = snapshot.ai_active

        # 3. FASE DE MEGAEVOLUCIÓN (Antes de ejecutar movimientos)
        if (
            not player_switched
            and current_player
            and not current_player.is_fainted
            and player_action.mega
            and not snapshot.player_mega_used
            and not current_player.is_mega
        ):
            stone = check_can_mega(current_player)
            if stone and trigger_mega_evolution(current_player, stone):
                snapshot.player_mega_used = True
                events.append({
                    "type": "MEGA_EVOLVE",
                    "side": "player",
                    "pokemon": current_player.species,
                    "pokemon_state": current_player.to_dict(),
                    "text": f"¡La Mega Piedra de {current_player.species} reacciona! ¡Ha Megaevolucionado!",
                })
                self._trigger_entry_ability("player", current_player, current_ai, snapshot, events)

        if (
            not ai_switched
            and current_ai
            and not current_ai.is_fainted
            and ai_action.mega
            and not snapshot.ai_mega_used
            and not current_ai.is_mega
        ):
            stone = check_can_mega(current_ai)
            if stone and trigger_mega_evolution(current_ai, stone):
                snapshot.ai_mega_used = True
                events.append({
                    "type": "MEGA_EVOLVE",
                    "side": "ai",
                    "pokemon": current_ai.species,
                    "pokemon_state": current_ai.to_dict(),
                    "text": f"¡La Mega Piedra de {current_ai.species} rival reacciona! ¡Ha Megaevolucionado!",
                })
                self._trigger_entry_ability("ai", current_ai, current_player, snapshot, events)

        # 4. FASE DE ATAQUES
        if player_switched and not ai_switched:
            if current_ai and not current_ai.is_fainted and current_player and not current_player.is_fainted:
                ai_move = self._resolve_effective_move(current_ai, ai_action.choice)
                current_ai.volatiles["selected_move_category"] = ai_move.category if ai_move else "physical"
                self._execute_action("ai", current_ai, ai_action, ai_move, snapshot.player_active, "player", snapshot, events)

        elif ai_switched and not player_switched:
            if current_player and not current_player.is_fainted and current_ai and not current_ai.is_fainted:
                p_move = self._resolve_effective_move(current_player, player_action.choice)
                current_player.volatiles["selected_move_category"] = p_move.category if p_move else "physical"
                self._execute_action("player", current_player, player_action, p_move, snapshot.ai_active, "ai", snapshot, events)

        elif not player_switched and not ai_switched:
            p_move = self._resolve_effective_move(current_player, player_action.choice)
            ai_move = self._resolve_effective_move(current_ai, ai_action.choice)
            current_player.volatiles["selected_move_category"] = p_move.category if p_move else "physical"
            current_ai.volatiles["selected_move_category"] = ai_move.category if ai_move else "physical"

            # Baya Chiri (Custap Berry): se consume al inicio de la fase de ataque si HP <= 25% (o <= 50% con Gluttony)
            for c_side, c_poke in (("player", current_player), ("ai", current_ai)):
                if c_poke and not c_poke.is_fainted and (c_poke.item or "").lower() == "custap berry":
                    gluttony = (c_poke.ability or "").lower() == "gluttony"
                    threshold_mult = 2 if gluttony else 4
                    if c_poke.current_hp * threshold_mult <= c_poke.max_hp:
                        c_poke.item = None
                        c_poke.volatiles["custap_active"] = True
                        events.append({
                            "type": "ITEM",
                            "side": c_side,
                            "pokemon": c_poke.species,
                            "text": f"¡La Baya Chiri de {c_poke.species} le permite atacar primero!",
                        })

            first_side, _ = determine_turn_order(
                player_action, current_player, p_move,
                ai_action, current_ai, ai_move,
                snapshot=snapshot,
            )

            if first_side == "player":
                if current_player and not current_player.is_fainted and snapshot.ai_active and not snapshot.ai_active.is_fainted:
                    self._execute_action("player", current_player, player_action, p_move, snapshot.ai_active, "ai", snapshot, events)
                # El segundo solo actúa si sigue siendo el activo y sigue con vida
                if (
                    snapshot.ai_active is current_ai
                    and not current_ai.is_fainted
                    and current_ai.current_hp > 0
                    and snapshot.player_active
                    and not snapshot.player_active.is_fainted
                ):
                    self._execute_action("ai", current_ai, ai_action, ai_move, snapshot.player_active, "player", snapshot, events)
            else:
                if current_ai and not current_ai.is_fainted and snapshot.player_active and not snapshot.player_active.is_fainted:
                    self._execute_action("ai", current_ai, ai_action, ai_move, snapshot.player_active, "player", snapshot, events)
                # El segundo solo actúa si sigue siendo el activo y sigue con vida
                if (
                    snapshot.player_active is current_player
                    and not current_player.is_fainted
                    and current_player.current_hp > 0
                    and snapshot.ai_active
                    and not snapshot.ai_active.is_fainted
                ):
                    self._execute_action("player", current_player, player_action, p_move, snapshot.ai_active, "ai", snapshot, events)

        # 5. FASE RESIDUAL DE FIN DE TURNO (runResiduals en Showdown)
        self._apply_end_of_turn_effects(snapshot, events)

        # 6. Incrementar contador de turno
        snapshot.turn += 1

        # 7. Evaluar estado de la batalla
        status = self._check_battle_status(snapshot)

        return TurnResult(
            events=events,
            new_snapshot=snapshot,
            battle_status=status,
        )

    # =========================================================================
    # CHEQUEOS PRE-MOVIMIENTO (BeforeMove: Sueño, Hielo, Flinch, Parálisis, Confusión, Mofa, Recarga)
    # =========================================================================

    def _can_execute_move(
        self,
        side: str,
        actor: PokemonState,
        move: MoveState,
        events: List[Dict[str, Any]],
    ) -> bool:
        # 1. Recarga obligatoria (Hyper Beam / Giga Impact)
        if actor.volatiles.get("must_recharge"):
            actor.volatiles.pop("must_recharge", None)
            events.append({
                "type": "MESSAGE",
                "side": side,
                "pokemon": actor.species,
                "text": f"¡{actor.species} debe recuperar energías!",
            })
            return False

        # 2. Sueño (SLP)
        if actor.status == "SLP":
            if actor.sleep_turns <= 0:
                actor.sleep_turns = random.randint(1, 3)
            actor.sleep_turns -= 1
            if actor.sleep_turns <= 0:
                actor.status = None
                events.append({
                    "type": "STATUS_CURE",
                    "side": side,
                    "pokemon": actor.species,
                    "status": "SLP",
                    "text": f"¡{actor.species} se despertó!",
                })
            else:
                events.append({
                    "type": "MESSAGE",
                    "side": side,
                    "pokemon": actor.species,
                    "text": f"¡{actor.species} está profundamente dormido!",
                })
                return False

        # 3. Congelación (FRZ): 20% de descongelarse por turno o uso de movimientos de fuego
        if actor.status == "FRZ":
            thaw_moves = ("flare-blitz", "scald", "sacred-fire", "flame-wheel", "fusion-flare", "steam-eruption")
            if move.id in thaw_moves or move.type.capitalize() == "Fire" or random.random() < 0.20:
                actor.status = None
                events.append({
                    "type": "STATUS_CURE",
                    "side": side,
                    "pokemon": actor.species,
                    "status": "FRZ",
                    "text": f"¡{actor.species} se descongeló!",
                })
            else:
                events.append({
                    "type": "MESSAGE",
                    "side": side,
                    "pokemon": actor.species,
                    "text": f"¡{actor.species} está congelado y no puede moverse!",
                })
                return False

        # 4. Retroceso (Flinch)
        if actor.volatiles.pop("flinch", None):
            if (actor.ability or "").lower() != "inner focus":
                events.append({
                    "type": "MESSAGE",
                    "side": side,
                    "pokemon": actor.species,
                    "text": f"¡{actor.species} retrocedió y no pudo atacar!",
                })
                return False

        # 5. Mofa (Taunt) y Chaleco Asalto (Assault Vest): impiden movimientos de categoría status
        if actor.volatiles.get("taunt", 0) > 0 and move.category == "status":
            events.append({
                "type": "MESSAGE",
                "side": side,
                "pokemon": actor.species,
                "text": f"¡{actor.species} no puede usar {move.name} por la Mofa!",
            })
            return False

        if (actor.item or "").lower() == "assault vest" and move.category == "status":
            events.append({
                "type": "MESSAGE",
                "side": side,
                "pokemon": actor.species,
                "text": f"¡El Chaleco Asalto impide que {actor.species} use {move.name}!",
            })
            return False

        # 6. Confusión (Confusion): dura 1-4 turnos; 33% de golpearse a sí mismo (fórmula exacta Showdown 40 BP físico sin tipo)
        if "confusion" in actor.volatiles:
            actor.volatiles["confusion"] = int(actor.volatiles["confusion"]) - 1
            if actor.volatiles["confusion"] <= 0:
                actor.volatiles.pop("confusion", None)
                events.append({
                    "type": "MESSAGE",
                    "side": side,
                    "pokemon": actor.species,
                    "text": f"¡{actor.species} ya no está confuso!",
                })
            else:
                events.append({
                    "type": "MESSAGE",
                    "side": side,
                    "pokemon": actor.species,
                    "text": f"¡{actor.species} está confuso!",
                })
                if random.random() < 0.33:
                    self_dmg = calculate_confusion_damage(actor, rng_factor=random.uniform(0.85, 1.0))
                    actor.current_hp = max(0, actor.current_hp - self_dmg)
                    events.append({
                        "type": "DAMAGE",
                        "side": side,
                        "pokemon": actor.species,
                        "damage": self_dmg,
                        "remaining_hp": actor.current_hp,
                        "max_hp": actor.max_hp,
                        "hp_percent": round(actor.hp_percent, 3),
                        "text": f"¡Está tan confuso que se hirió a sí mismo ({self_dmg} PS)!",
                    })
                    self._check_and_emit_faint(side, actor, events)
                    return False

        # 7. Parálisis (PAR): 25% de probabilidad de no poder moverse
        if actor.status == "PAR":
            if random.random() < 0.25:
                events.append({
                    "type": "MESSAGE",
                    "side": side,
                    "pokemon": actor.species,
                    "text": f"¡{actor.species} está paralizado! ¡No se puede mover!",
                })
                return False

        return True

    # =========================================================================
    # EJECUCIÓN DE MOVIMIENTO (Showdown runMove)
    # =========================================================================

    def _execute_action(
        self,
        side: str,
        actor: PokemonState,
        action: Action,
        move: Optional[MoveState],
        defender: PokemonState,
        def_side: str,
        snapshot: BattleSnapshot,
        events: List[Dict[str, Any]],
    ) -> None:
        if action.type.upper() == "SWITCH":
            self._handle_switch(side, action.choice, snapshot, events)
            return

        if not move:
            move = MoveState(
                id="struggle",
                name="Struggle",
                type="Normal",
                category="physical",
                base_power=50,
                accuracy=1.0,
                never_miss=True,
                makes_contact=True,
            )

        # Al iniciar su turno, Destiny Bond expira
        actor.volatiles.pop("destiny_bond", None)

        # Chequeos previos al movimiento (Sueño, Congelación, Retroceso, Confusión, Parálisis, Mofa, Recarga, Chaleco Asalto)
        if not self._can_execute_move(side, actor, move, events):
            actor.protect_counter = 0
            actor.volatiles.pop("charging_move", None)
            actor.volatiles.pop("semi_invulnerable", None)
            actor.volatiles.pop("rampage_turns", None)
            actor.volatiles.pop("rampage_move", None)
            return

        actor.volatiles["acted_this_turn"] = True
        actor.volatiles["last_move_used"] = move.id

        # Bloqueo de Choice Band / Choice Specs / Choice Scarf
        if (actor.item or "").lower() in ("choice band", "choice specs", "choice scarf") and move.id != "struggle":
            actor.volatiles["choice_lock"] = move.id

        if move.volatile_status != "protect":
            actor.protect_counter = 0

        # Movimientos de dos turnos (Fly, Dig, Dive, Bounce, Phantom/Shadow Force, Solar Beam/Blade, Meteor Beam, Electro Shot, Geomancy, Skull Bash)
        is_releasing_charge = (actor.volatiles.get("charging_move") == move.id)
        if move.two_turn and not is_releasing_charge:
            skip_charge = False
            if move.two_turn == "solar" and snapshot.weather == "Sun":
                skip_charge = True
            elif move.two_turn == "electro_shot":
                # Electro Shot siempre sube +1 SpA al inicio; en Lluvia dispara en el mismo turno
                self._apply_stat_boosts(side, actor, {"spa": 1}, events)
                if snapshot.weather == "Rain":
                    skip_charge = True
            elif move.two_turn == "meteor_beam":
                self._apply_stat_boosts(side, actor, {"spa": 1}, events)
            elif move.two_turn == "skull_bash":
                self._apply_stat_boosts(side, actor, {"def": 1}, events)

            if not skip_charge and (actor.item or "").lower() == "power herb":
                actor.item = None
                skip_charge = True
                events.append({
                    "type": "ITEM",
                    "side": side,
                    "pokemon": actor.species,
                    "text": f"¡{actor.species} cargó instantáneamente gracias a su Hierba Única!",
                })

            if not skip_charge:
                actor.volatiles["charging_move"] = move.id
                semi_map = {
                    "fly": ("air", f"¡{actor.species} voló muy alto!"),
                    "bounce": ("air", f"¡{actor.species} dio un gran salto!"),
                    "dig": ("ground", f"¡{actor.species} excavó bajo tierra!"),
                    "dive": ("water", f"¡{actor.species} se sumergió en el agua!"),
                    "phantom": ("phantom", f"¡{actor.species} desapareció al instante!"),
                    "solar": (None, f"¡{actor.species} absorbió luz solar!"),
                    "meteor_beam": (None, f"¡{actor.species} acumula energía cósmica!"),
                    "electro_shot": (None, f"¡{actor.species} acumula electricidad!"),
                    "geomancy": (None, f"¡{actor.species} está absorbiendo energía!"),
                    "skull_bash": (None, f"¡{actor.species} bajó la cabeza!"),
                }
                semi_state, charge_msg = semi_map.get(move.two_turn, (None, f"¡{actor.species} está cargando {move.name}!"))
                if semi_state:
                    actor.volatiles["semi_invulnerable"] = semi_state
                events.append({
                    "type": "MESSAGE",
                    "side": side,
                    "pokemon": actor.species,
                    "text": charge_msg,
                })
                return
        elif is_releasing_charge:
            actor.volatiles.pop("charging_move", None)
            actor.volatiles.pop("semi_invulnerable", None)
            if move.two_turn == "geomancy":
                if move.pp > 0:
                    move.pp -= 1
                self._apply_stat_boosts(side, actor, {"spa": 2, "spd": 2, "spe": 2}, events)
                return

        # Descontar PP (solo si no es un turno extra de rampage)
        if move.pp > 0 and not (move.rampage and actor.volatiles.get("rampage_turns", 0) > 0):
            move.pp -= 1
            if move.pp == 0 and (actor.item or "").lower() == "leppa berry":
                actor.item = None
                restored = min(move.max_pp, 10)
                move.pp = restored
                events.append({
                    "type": "ITEM",
                    "side": side,
                    "pokemon": actor.species,
                    "text": f"¡{actor.species} comió su Baya Zanama y restauró {restored} PP de {move.name}!",
                })

        if side == "player":
            self.tracker.record_move_used(actor.species, move.name)

        # Mutatipo (Protean) / Líbero (Libero) — Gen 9: cambia a tipo puro del movimiento 1 vez por entrada al campo
        actor_ab = (actor.ability or "").lower()
        if (
            actor_ab in ("protean", "libero")
            and move.id != "struggle"
            and not actor.volatiles.get("protean_used")
        ):
            eff_type = get_effective_move_type(actor, move, snapshot.weather)
            if eff_type and actor.types != [eff_type]:
                actor.volatiles.setdefault("original_types", list(actor.types))
                actor.types = [eff_type]
                actor.volatiles["protean_used"] = True
                ab_label = "Mutatipo" if actor_ab == "protean" else "Líbero"
                events.append({
                    "type": "ABILITY",
                    "side": side,
                    "pokemon": actor.species,
                    "ability": actor.ability,
                    "pokemon_state": actor.to_dict(),
                    "text": f"¡{ab_label} cambió el tipo de {actor.species} a {eff_type}!",
                })

        move_es = move.name_es or get_move_text_es(move.name)["es"]
        events.append({
            "type": "MOVE",
            "side": side,
            "pokemon": actor.species,
            "move": move.name,
            "move_es": move_es,
            "text": f"¡{actor.species} usó {move_es}!",
        })

        # Habilidad Humedad (Damp) bloquea explosiones (Explosion, Self-Destruct, Misty Explosion, Mind Blown)
        if move.id in ("explosion", "self-destruct", "misty-explosion", "mind-blown"):
            if (actor.ability or "").lower() == "damp" or (defender.ability or "").lower() == "damp":
                events.append({"type": "MESSAGE", "text": "¡Humedad impidió que se produjera la explosión!"})
                return

        # Fake Out / First Impression solo funcionan en el primer turno activo del Pokémon en el campo
        if move.id in ("fake-out", "first-impression") and actor.active_turns > 0:
            events.append({"type": "MESSAGE", "text": "¡Pero falló! (Solo funciona al entrar al campo)"})
            return

        # Sucker Punch falla si el objetivo ya actuó este turno o no seleccionó un movimiento de ataque (físico/especial)
        if move.id == "sucker-punch":
            def_cat = defender.volatiles.get("selected_move_category")
            if defender.volatiles.get("acted_this_turn") or def_cat not in ("physical", "special"):
                events.append({"type": "MESSAGE", "text": "¡Pero falló! (El objetivo no estaba preparando un ataque)"})
                return

        # Focus Punch falla si el usuario recibió daño directo antes de atacar este turno
        if move.id == "focus-punch" and actor.volatiles.get("took_damage_this_turn"):
            events.append({"type": "MESSAGE", "text": f"¡{actor.species} perdió la concentración y no pudo atacar!"})
            return

        # Poltergeist falla si el objetivo no lleva ningún objeto equipado
        if move.id == "poltergeist" and not defender.item:
            events.append({"type": "MESSAGE", "text": f"¡Pero falló! ({defender.species} no lleva ningún objeto)"})
            return

        # Protección (Protect / Detect / King's Shield / Spiky Shield / Baneful Bunker / Obstruct / Silk Trap / Burning Bulwark)
        if move.volatile_status == "protect":
            chance = 1.0 / (3 ** actor.protect_counter)
            if random.random() <= chance:
                actor.volatiles["protect"] = move.id
                actor.protect_counter += 1
                events.append({
                    "type": "VOLATILE",
                    "side": side,
                    "pokemon": actor.species,
                    "volatile": "protect",
                    "text": f"¡{actor.species} se protegió!",
                })
            else:
                actor.protect_counter = 0
                events.append({"type": "MESSAGE", "text": "¡Pero falló!"})
            return

        # Auto-debilitamiento previo a golpe (Explosion / Self-Destruct / Misty Explosion)
        # En Showdown, debilitan al usuario antes de calcular daño (incluso si el rival usa Protect o es Fantasma)
        if move.self_faint and move.id in ("explosion", "self-destruct", "misty-explosion"):
            self._last_self_faint_side = side
            actor.current_hp = 0
            self._check_and_emit_faint(side, actor, events)

        # Daño de retroceso del 50% de PS máx (Mind Blown / Steel Beam / Chloroblast):
        # En Showdown ocurre al ejecutarse (redondeado hacia arriba), ignora Rock Head, solo Magic Guard lo evita
        if move.id in ("mind-blown", "steel-beam", "chloroblast"):
            if (actor.ability or "").lower() != "magic guard":
                half_dmg = max(1, math.ceil(actor.max_hp / 2.0))
                actor.current_hp = max(0, actor.current_hp - half_dmg)
                events.append({
                    "type": "DAMAGE", "side": side, "pokemon": actor.species, "damage": half_dmg,
                    "remaining_hp": actor.current_hp, "max_hp": actor.max_hp, "hp_percent": round(actor.hp_percent, 3),
                    "text": f"¡{actor.species} perdió la mitad de sus PS máximos (-{half_dmg} PS)!",
                })
                if actor.current_hp <= 0:
                    self._last_self_faint_side = side
                    self._check_and_emit_faint(side, actor, events)
                else:
                    self._check_hp_berries(side, actor, events)

        targets_opponent = self._move_targets_opponent(move, actor=actor)

        # Bloqueo por Campo Psíquico (Psychic Terrain bloquea movimientos con prioridad > 0 contra rivales en tierra)
        eff_prio = get_effective_priority(actor, move)
        if targets_opponent and snapshot.terrain == "Psychic" and defender.is_grounded() and eff_prio > 0:
            events.append({
                "type": "MESSAGE",
                "text": f"¡El Campo Psíquico protege a {defender.species} de ataques con prioridad!",
            })
            return

        # Inmunidad de tipo Siniestro (Dark) a movimientos potenciados por Bromista (Prankster)
        if (
            targets_opponent
            and (actor.ability or "").lower() == "prankster"
            and move.category == "status"
            and "Dark" in defender.types
        ):
            events.append({
                "type": "IMMUNE",
                "side": def_side,
                "pokemon": defender.species,
                "text": f"No afecta a {defender.species} (inmune a Bromista)...",
            })
            return

        # Cuerpo Áureo (Good as Gold) bloquea movimientos de estado rivales
        if (
            targets_opponent
            and move.category == "status"
            and (defender.ability or "").lower() == "good as gold"
            and (actor.ability or "").lower() not in ("mold breaker", "teravolt", "turboblaze")
        ):
            events.append({
                "type": "IMMUNE",
                "side": def_side,
                "pokemon": defender.species,
                "text": f"¡Cuerpo Áureo hace a {defender.species} inmune al movimiento de estado!",
            })
            return

        # Chequeo de estado semi-invulnerable (Fly / Dig / Dive / Phantom Force)
        if targets_opponent and defender.volatiles.get("semi_invulnerable"):
            semi = defender.volatiles.get("semi_invulnerable")
            no_guard = (actor.ability or "").lower() == "no guard" or (defender.ability or "").lower() == "no guard"
            can_hit_semi = no_guard
            if semi == "ground" and move.id in ("earthquake", "magnitude", "fissure"):
                can_hit_semi = True
            elif semi == "water" and move.id in ("surf", "whirlpool"):
                can_hit_semi = True
            elif semi == "air" and move.id in ("thunder", "hurricane", "gust", "twister", "sky-uppercut", "smack-down", "thousand-arrows"):
                can_hit_semi = True
            if not can_hit_semi:
                events.append({
                    "type": "MISS",
                    "side": side,
                    "pokemon": actor.species,
                    "text": f"¡{actor.species} falló porque {defender.species} no está a su alcance!",
                })
                if move.id in ("high-jump-kick", "jump-kick") and not actor.is_fainted:
                    self._apply_crash_damage(side, actor, events)
                return

        # Chequeo de Protect en el defensor (y movimientos que rompen/atraviesan Protect como Feint/Phantom Force/Unseen Fist)
        def_protect = defender.volatiles.get("protect")
        if targets_opponent and def_protect:
            unseen_fist = (actor.ability or "").lower() == "unseen fist" and move.makes_contact
            if move.bypasses_protect or unseen_fist:
                if move.id in ("feint", "phantom-force", "shadow-force", "hyperspace-hole", "hyperspace-fury"):
                    defender.volatiles.pop("protect", None)
                    events.append({
                        "type": "MESSAGE",
                        "text": f"¡{actor.species} rompió la protección de {defender.species}!",
                    })
            else:
                # King's Shield / Obstruct / Silk Trap / Burning Bulwark no bloquean movimientos de estado (salvo Protect/Detect/Spiky/Baneful)
                if move.category == "status" and def_protect in ("kings-shield", "obstruct", "silk-trap", "burning-bulwark"):
                    pass
                else:
                    events.append({
                        "type": "PROTECTED",
                        "side": def_side,
                        "pokemon": defender.species,
                        "text": f"¡{defender.species} se protegió del ataque!",
                    })
                    # Penalización de contacto de variantes de Protect
                    if move.makes_contact and (actor.item or "").lower() != "protective pads" and not actor.is_fainted:
                        if def_protect == "kings-shield":
                            self._apply_stat_boosts(side, actor, {"atk": -1}, events)
                        elif def_protect == "obstruct":
                            self._apply_stat_boosts(side, actor, {"def": -2}, events)
                        elif def_protect == "silk-trap":
                            self._apply_stat_boosts(side, actor, {"spe": -1}, events)
                        elif def_protect == "spiky-shield" and (actor.ability or "").lower() != "magic guard":
                            sp_dmg = max(1, math.floor(actor.max_hp / 8.0))
                            actor.current_hp = max(0, actor.current_hp - sp_dmg)
                            events.append({
                                "type": "DAMAGE", "side": side, "pokemon": actor.species,
                                "damage": sp_dmg, "remaining_hp": actor.current_hp, "max_hp": actor.max_hp,
                                "hp_percent": round(actor.hp_percent, 3),
                                "text": f"¡Las púas del escudo hirieron a {actor.species} (-{sp_dmg} PS)!",
                            })
                            self._check_and_emit_faint(side, actor, events)
                        elif def_protect == "baneful-bunker":
                            self._try_inflict_status(side, actor, "PSN", snapshot, events)
                        elif def_protect == "burning-bulwark":
                            self._try_inflict_status(side, actor, "BRN", snapshot, events)
                    return

        # Chequeo de precisión y evasión (con overrides climáticos, Toxic de Veneno, OHKO, Compound Eyes)
        pursuit_auto_hit = move.id == "pursuit" and bool(actor.volatiles.get("pursuit_switch_boost"))
        if targets_opponent and not pursuit_auto_hit and not self._check_move_accuracy(actor, defender, move, snapshot.weather):
            events.append({
                "type": "MISS",
                "side": side,
                "pokemon": actor.species,
                "text": f"¡El ataque de {actor.species} falló!",
            })
            if move.id in ("high-jump-kick", "jump-kick") and not actor.is_fainted:
                self._apply_crash_damage(side, actor, events)
            return

        # Movimientos de estado (SOLO categoría "status" — ataques con base_power==0 como Low Kick/Seismic Toss siguen abajo!)
        if move.category == "status":
            self._resolve_status_move_effects(side, actor, def_side, defender, move, snapshot, events)
            return

        # =====================================================================
        # MOVIMIENTOS DE DAÑO FIJO / ESPECIAL / OHKO (Seismic Toss, Night Shade, Super Fang, Endeavor, Counter, Mirror Coat, Fissure...)
        # =====================================================================
        if move.fixed_damage:
            self._resolve_fixed_damage_move(side, actor, def_side, defender, move, snapshot, events)
            return

        # =====================================================================
        # MOVIMIENTOS DE DAÑO (Físicos / Especiales, incluyendo Multi-Hit)
        # =====================================================================
        own_side = snapshot.player_side if side == "player" else snapshot.ai_side
        defender_side = snapshot.player_side if def_side == "player" else snapshot.ai_side

        # Demolición (Brick Break) y Psicocolmillo (Psychic Fangs): destruyen pantallas antes de calcular el daño (salvo inmunidad)
        if move.id in ("brick-break", "brickbreak", "psychic-fangs", "psychicfangs"):
            eff_check, imm_check = _compute_move_effectiveness(move, defender, attacker=actor, weather=snapshot.weather)
            if not imm_check and eff_check > 0.0:
                cleared_scr = defender_side.clear_screens()
                if cleared_scr:
                    events.append({
                        "type": "FIELD",
                        "side": def_side,
                        "text": f"¡{actor.species} destruyó las barreras ({', '.join(cleared_scr)}) del campo rival!",
                    })

        num_hits = self._determine_num_hits(actor, move)
        parental_bond_active = (
            (actor.ability or "").lower() == "parental bond"
            and not move.multi_hit
            and not move.self_faint
            and move.id not in ("fling", "struggle")
        )
        if parental_bond_active:
            num_hits = 2
        per_hit_acc = move.id in ("triple-axel", "population-bomb")

        total_damage_dealt = 0
        hit_count_actual = 0
        hit_substitute = False
        sheer_force_active = ((actor.ability or "").lower() == "sheer force") and has_sheer_force_boost(move)
        ignores_def_ab = (actor.ability or "").lower() in ("mold breaker", "teravolt", "turboblaze")

        # Crit ratio efectivo (Focus Energy +2, Super Luck / Scope Lens / Razor Claw +1)
        eff_crit_ratio = int(move.crit_ratio)
        if actor.volatiles.get("focus_energy"):
            eff_crit_ratio += 2
        if (actor.ability or "").lower() == "super luck":
            eff_crit_ratio += 1
        if (actor.item or "").lower() in ("scope lens", "razor claw"):
            eff_crit_ratio += 1
        if (defender.ability or "").lower() in ("battle armor", "shell armor") and not ignores_def_ab:
            eff_crit_ratio = 0

        for hit_idx in range(num_hits):
            if defender.is_fainted or defender.current_hp <= 0:
                break

            # Para Triple Axel / Population Bomb, los golpes 2..N vuelven a comprobar precisión
            if per_hit_acc and hit_idx > 0:
                if not self._check_move_accuracy(actor, defender, move, snapshot.weather):
                    break

            is_crit = (eff_crit_ratio > 0) and (random.random() < get_crit_chance(eff_crit_ratio))
            rng_roll = random.uniform(0.85, 1.00)

            override_bp = None
            if move.id == "triple-axel":
                override_bp = float(20 * (hit_idx + 1))

            damage, effectiveness, is_immune = calculate_damage(
                actor,
                defender,
                move,
                weather=snapshot.weather,
                terrain=snapshot.terrain,
                defender_side=defender_side,
                rng_factor=rng_roll,
                is_critical=is_crit,
                attacker_side=own_side,
                override_base_power=override_bp,
            )

            if is_immune:
                eff_move_type = get_effective_move_type(actor, move, snapshot.weather)
                def_ab = (defender.ability or "").lower()
                if not ignores_def_ab and self._trigger_absorption_ability(def_side, defender, def_ab, eff_move_type, events):
                    return
                events.append({
                    "type": "IMMUNE",
                    "side": def_side,
                    "pokemon": defender.species,
                    "text": f"No afecta a {defender.species}...",
                })
                if move.id in ("high-jump-kick", "jump-kick") and not actor.is_fainted:
                    self._apply_crash_damage(side, actor, events)
                return

            if parental_bond_active and hit_idx == 1 and damage > 0:
                damage = max(1, math.floor(damage * 0.25))

            hit_count_actual += 1

            # Verificar si se consumió una Baya reductora de daño (Yache, Occa, Chilan, etc.)
            def_item_low = (defender.item or "").lower()
            eff_move_type = get_effective_move_type(actor, move, snapshot.weather)
            if def_item_low in RESIST_BERRIES and RESIST_BERRIES[def_item_low] == eff_move_type:
                if def_item_low == "chilan berry" or effectiveness > 1.0:
                    consumed_berry = defender.item
                    defender.item = None
                    events.append({
                        "type": "ITEM",
                        "side": def_side,
                        "pokemon": defender.species,
                        "text": f"¡La {consumed_berry} de {defender.species} redujo el daño recibido!",
                    })

            # Habilidad Disfraz (Disguise - Mimikyu): absorbe el primer golpe perdiendo 1/8 PS máx
            if (
                not ignores_def_ab
                and (defender.ability or "").lower() == "disguise"
                and not defender.volatiles.get("disguise_busted")
            ):
                defender.volatiles["disguise_busted"] = True
                bust_dmg = max(1, math.floor(defender.max_hp / 8.0))
                defender.current_hp = max(0, defender.current_hp - bust_dmg)
                events.append({
                    "type": "ABILITY",
                    "side": def_side,
                    "pokemon": defender.species,
                    "text": f"¡El Disfraz de {defender.species} absorbió el golpe y se rompió (-{bust_dmg} PS)!",
                })
                self._check_and_emit_faint(def_side, defender, events)
                continue

            # Verificar si el defensor tiene un Sustituto activo (salvo Infiltrator o movimientos de sonido)
            bypasses_sub = (actor.ability or "").lower() == "infiltrator" or move.sound_based
            if defender.substitute_hp > 0 and not bypasses_sub:
                hit_substitute = True
                sub_dmg = min(defender.substitute_hp, damage)
                defender.substitute_hp -= sub_dmg
                total_damage_dealt += sub_dmg
                if defender.substitute_hp <= 0:
                    defender.substitute_hp = 0
                    defender.volatiles.pop("substitute", None)
                    events.append({
                        "type": "VOLATILE_END",
                        "side": def_side,
                        "pokemon": defender.species,
                        "volatile": "substitute",
                        "text": f"¡El sustituto de {defender.species} recibió el golpe y se rompió!",
                    })
                else:
                    events.append({
                        "type": "MESSAGE",
                        "side": def_side,
                        "pokemon": defender.species,
                        "text": f"¡El sustituto absorbió el daño por {defender.species}!",
                    })
            else:
                # Chequeo de Focus Sash y Sturdy (sobrevivir con 1 PS si estaba con vida máxima)
                was_full_hp = defender.current_hp >= defender.max_hp
                actual_dmg = min(defender.current_hp, damage)

                if was_full_hp and damage >= defender.current_hp and defender.max_hp > 1:
                    if (defender.item or "").lower() == "focus sash":
                        actual_dmg = defender.current_hp - 1
                        defender.item = None
                        events.append({
                            "type": "ITEM",
                            "side": def_side,
                            "pokemon": defender.species,
                            "text": f"¡{defender.species} resistió el golpe usando su Focus Sash!",
                        })
                    elif (defender.ability or "").lower() == "sturdy" and not ignores_def_ab:
                        actual_dmg = defender.current_hp - 1
                        events.append({
                            "type": "ABILITY",
                            "side": def_side,
                            "pokemon": defender.species,
                            "text": f"¡{defender.species} resistió el golpe gracias a Sturdy!",
                        })

                defender.current_hp = max(0, defender.current_hp - actual_dmg)
                total_damage_dealt += actual_dmg
                defender.volatiles["took_damage_this_turn"] = int(defender.volatiles.get("took_damage_this_turn", 0)) + actual_dmg
                defender.volatiles["last_damage_taken"] = actual_dmg
                defender.volatiles["last_damage_category"] = move.category
                hp_pct = round(defender.hp_percent, 3)

                events.append({
                    "type": "DAMAGE",
                    "side": def_side,
                    "pokemon": defender.species,
                    "damage": actual_dmg,
                    "remaining_hp": defender.current_hp,
                    "max_hp": defender.max_hp,
                    "hp_percent": hp_pct,
                    "critical": is_crit,
                    "effectiveness": effectiveness,
                    "text": f"¡{defender.species} recibió {actual_dmg} puntos de daño!",
                })

                if is_crit:
                    events.append({"type": "MESSAGE", "text": "¡Un golpe crítico!"})

                if hit_count_actual == 1:
                    if effectiveness >= 2.0:
                        events.append({"type": "MESSAGE", "text": "¡Es súper eficaz!"})
                    elif 0.0 < effectiveness < 1.0:
                        events.append({"type": "MESSAGE", "text": "No es muy eficaz..."})

                # Si tenía Air Balloon, explota al recibir daño
                if (defender.item or "").lower() == "air balloon" and actual_dmg > 0:
                    defender.item = None
                    events.append({
                        "type": "MESSAGE",
                        "text": f"¡El Globo Helio de {defender.species} explotó!",
                    })

                # Knock Off / Thief / Covet / Incinerate / Bug Bite / Pluck (respetando Mega Piedras y Sticky Hold)
                def_has_sticky_hold = (defender.ability or "").lower() == "sticky hold" and not ignores_def_ab
                def_removable_item = bool(defender.item and not defender.can_mega and not defender.mega_stone)
                if move.id == "knock-off" and def_removable_item and actual_dmg > 0:
                    if def_has_sticky_hold:
                        events.append({
                            "type": "ABILITY",
                            "side": def_side,
                            "pokemon": defender.species,
                            "text": f"¡Viscosidad de {defender.species} impidió que perdiera su objeto!",
                        })
                    else:
                        lost_item = defender.item
                        defender.item = None
                        defender.volatiles.pop("choice_lock", None)
                        events.append({
                            "type": "ITEM",
                            "side": def_side,
                            "pokemon": defender.species,
                            "text": f"¡{actor.species} desarmó el {lost_item} de {defender.species}!",
                        })
                elif move.id in ("thief", "covet") and not actor.item and def_removable_item and actual_dmg > 0:
                    if def_has_sticky_hold:
                        events.append({
                            "type": "ABILITY",
                            "side": def_side,
                            "pokemon": defender.species,
                            "text": f"¡Viscosidad de {defender.species} impidió el robo de su objeto!",
                        })
                    else:
                        stolen_item = defender.item
                        defender.item = None
                        defender.volatiles.pop("choice_lock", None)
                        actor.item = stolen_item
                        events.append({
                            "type": "ITEM",
                            "side": side,
                            "pokemon": actor.species,
                            "text": f"¡{actor.species} robó {stolen_item} a {defender.species}!",
                        })
                elif move.id in ("incinerate", "bug-bite", "pluck") and def_removable_item and actual_dmg > 0:
                    if "berry" in (defender.item or "").lower() and not def_has_sticky_hold:
                        lost_berry = defender.item
                        defender.item = None
                        verb = "calcinó" if move.id == "incinerate" else "devoró"
                        events.append({
                            "type": "ITEM",
                            "side": def_side,
                            "pokemon": defender.species,
                            "text": f"¡{actor.species} {verb} la {lost_berry} de {defender.species}!",
                        })

                # Bayas de curación inmediata (Sitrus Berry / Oran Berry) si sobrevivió
                if defender.current_hp > 0:
                    self._check_hp_berries(def_side, defender, events)

                # Efectos de contacto (Rocky Helmet, Rough Skin, Iron Barbs, Static, Flame Body)
                if move.makes_contact and not actor.is_fainted and actor.current_hp > 0:
                    self._apply_contact_punishment(side, actor, def_side, defender, snapshot, events)

                fainted_now = self._check_and_emit_faint(def_side, defender, events)
                # Mismo Destino (Destiny Bond): si el defensor cae por ataque directo, arrastra al atacante
                if fainted_now and defender.volatiles.get("destiny_bond") and not actor.is_fainted and actor.current_hp > 0:
                    actor.current_hp = 0
                    events.append({
                        "type": "MESSAGE",
                        "text": f"¡{defender.species} arrastró consigo a {actor.species} por Mismo Destino!",
                    })
                    self._check_and_emit_faint(side, actor, events)

                # Habilidades que suben stats al debilitar un objetivo (Eelevate / Impulso Anguila, Beast Boost, Moxie, etc.)
                if fainted_now and not actor.is_fainted and actor.current_hp > 0:
                    self._apply_on_ko_ability(side, actor, events)

        if num_hits > 1 and hit_count_actual > 0:
            events.append({
                "type": "ABILITY" if parental_bond_active and hit_count_actual == 2 else "MESSAGE",
                "text": (
                    "¡Amor Filial permitió golpear 2 veces!"
                    if parental_bond_active and hit_count_actual == 2
                    else f"¡Golpeó {hit_count_actual} veces!"
                ),
            })

        # Drenaje de vida (Giga Drain, Drain Punch, Draining Kiss, Horn Leech, Bitter Blade)
        if move.drain_percent > 0 and total_damage_dealt > 0 and not actor.is_fainted and actor.current_hp > 0:
            heal_amt = max(1, math.floor(total_damage_dealt * move.drain_percent))
            actor.current_hp = min(actor.max_hp, actor.current_hp + heal_amt)
            events.append({
                "type": "HEAL",
                "side": side,
                "pokemon": actor.species,
                "heal_amount": heal_amt,
                "remaining_hp": actor.current_hp,
                "max_hp": actor.max_hp,
                "hp_percent": round(actor.hp_percent, 3),
                "text": f"¡{actor.species} drenó energía de {defender.species} (+{heal_amt} PS)!",
            })

        # Daño de retroceso: Struggle = 1/4 del max_hp (incluso con Rock Head/Magic Guard); resto = recoil_percent * daño
        if move.id == "struggle" and total_damage_dealt > 0 and not actor.is_fainted and actor.current_hp > 0:
            recoil_dmg = max(1, math.floor(actor.max_hp / 4.0))
            actor.current_hp = max(0, actor.current_hp - recoil_dmg)
            events.append({
                "type": "DAMAGE",
                "side": side,
                "pokemon": actor.species,
                "damage": recoil_dmg,
                "remaining_hp": actor.current_hp,
                "max_hp": actor.max_hp,
                "hp_percent": round(actor.hp_percent, 3),
                "text": f"¡{actor.species} sufrió {recoil_dmg} PS de daño por Forcejeo!",
            })
            self._check_and_emit_faint(side, actor, events)
        elif move.recoil_percent > 0 and total_damage_dealt > 0 and not actor.is_fainted and actor.current_hp > 0:
            if (actor.ability or "").lower() not in ("rock head", "magic guard"):
                recoil_dmg = max(1, math.floor(total_damage_dealt * move.recoil_percent))
                actor.current_hp = max(0, actor.current_hp - recoil_dmg)
                events.append({
                    "type": "DAMAGE",
                    "side": side,
                    "pokemon": actor.species,
                    "damage": recoil_dmg,
                    "remaining_hp": actor.current_hp,
                    "max_hp": actor.max_hp,
                    "hp_percent": round(actor.hp_percent, 3),
                    "text": f"¡{actor.species} sufrió {recoil_dmg} PS de daño por retroceso!",
                })
                if actor.current_hp > 0:
                    self._check_hp_berries(side, actor, events)
                self._check_and_emit_faint(side, actor, events)

        # Daño de Life Orb (10% del max HP del atacante; suprimido por Magic Guard o Sheer Force en ataque potenciado)
        if (
            (actor.item or "").lower() == "life orb"
            and total_damage_dealt > 0
            and not actor.is_fainted
            and actor.current_hp > 0
            and (actor.ability or "").lower() != "magic guard"
            and not sheer_force_active
        ):
            lo_dmg = max(1, math.floor(actor.max_hp * 0.10))
            actor.current_hp = max(0, actor.current_hp - lo_dmg)
            events.append({
                "type": "DAMAGE",
                "side": side,
                "pokemon": actor.species,
                "damage": lo_dmg,
                "remaining_hp": actor.current_hp,
                "max_hp": actor.max_hp,
                "hp_percent": round(actor.hp_percent, 3),
                "text": f"¡{actor.species} perdió salud por su Vidasfera (-{lo_dmg} PS)!",
            })
            self._check_and_emit_faint(side, actor, events)

        # Limpieza de Hazards con golpe (Rapid Spin / Mortal Spin)
        if move.hazard_clear == "rapid_spin" and not actor.is_fainted:
            cleared = own_side.clear_hazards()
            actor.volatiles.pop("leech_seed", None)
            actor.volatiles.pop("partially_trapped", None)
            if cleared:
                events.append({
                    "type": "FIELD",
                    "side": side,
                    "text": f"¡{actor.species} eliminó {', '.join(cleared)} de su campo!",
                })

        # Niebla Clara (Clear Smog): elimina todos los cambios de características del objetivo al golpear
        if move.id in ("clear-smog", "clearsmog") and hit_count_actual > 0 and not defender.is_fainted and not hit_substitute:
            defender.boosts.reset()
            events.append({
                "type": "CLEAR_BOOST",
                "side": def_side,
                "pokemon": defender.species,
                "boosts": defender.boosts.to_dict(),
                "text": f"¡Se eliminaron todos los cambios de características de {defender.species}!",
            })

        # Cambios de estadísticas propios tras golpear (Close Combat, Draco Meteor, Flame Charge, Power-Up Punch)
        if move.self_boosts and not actor.is_fainted:
            boost_times = hit_count_actual if parental_bond_active else 1
            for _ in range(max(1, boost_times)):
                self._apply_stat_boosts(side, actor, move.self_boosts, events)

        # Cambios de estadísticas primarios al objetivo
        if move.boosts and not defender.is_fainted and not hit_substitute:
            self._apply_stat_boosts(def_side, defender, move.boosts, events)

        # Estado volátil primario en movimiento de daño (ej. Fire Spin -> partially_trapped, Salt Cure -> salt_cure)
        if move.volatile_status and not defender.is_fainted and not hit_substitute:
            self._inflict_volatile(def_side, defender, move.volatile_status, events)

        # Efectos secundarios (Secondary: probabilidad de quemar, paralizar, congelar, retroceder, bajar stats)
        if move.secondary and not defender.is_fainted and defender.current_hp > 0:
            self._resolve_secondary_effects(side, actor, def_side, defender, move.secondary, hit_substitute, snapshot, events)

        # Bloqueo de furia (Outrage / Thrash / Petal Dance / Raging Fury: 2-3 turnos y luego confusión)
        if move.rampage and not actor.is_fainted and actor.current_hp > 0:
            rem_rampage = int(actor.volatiles.get("rampage_turns", 0))
            if rem_rampage <= 0:
                actor.volatiles["rampage_turns"] = random.choice([1, 2])
                actor.volatiles["rampage_move"] = move.id
            else:
                rem_rampage -= 1
                if rem_rampage <= 0:
                    actor.volatiles.pop("rampage_turns", None)
                    actor.volatiles.pop("rampage_move", None)
                    self._inflict_volatile(side, actor, "confusion", events)
                else:
                    actor.volatiles["rampage_turns"] = rem_rampage

        # Recarga en el siguiente turno (Hyper Beam / Giga Impact)
        if move.must_recharge and not actor.is_fainted:
            actor.volatiles["must_recharge"] = True

        # Phazing (Dragon Tail / Circle Throw): fuerza al rival a cambiar a un Pokémon aleatorio de su banca
        if move.force_switch and not defender.is_fainted and defender.current_hp > 0 and not hit_substitute:
            self._force_random_switch(def_side, snapshot, events)

        # Pivot (U-turn / Volt Switch / Flip Turn): el atacante vuelve a la banca tras golpear
        if move.self_switch and not actor.is_fainted and actor.current_hp > 0:
            self._auto_pivot_switch(side, snapshot, events)

    # =========================================================================
    # MOVIMIENTOS DE DAÑO FIJO / POR NIVEL / CONTRAATAQUE / OHKO
    # =========================================================================

    def _apply_crash_damage(
        self,
        side: str,
        actor: PokemonState,
        events: List[Dict[str, Any]],
    ) -> None:
        if (actor.ability or "").lower() == "magic guard":
            return
        crash_dmg = max(1, math.floor(actor.max_hp / 2.0))
        actor.current_hp = max(0, actor.current_hp - crash_dmg)
        events.append({
            "type": "DAMAGE",
            "side": side,
            "pokemon": actor.species,
            "damage": crash_dmg,
            "remaining_hp": actor.current_hp,
            "max_hp": actor.max_hp,
            "hp_percent": round(actor.hp_percent, 3),
            "text": f"¡{actor.species} siguió de largo y se golpeó a sí mismo (-{crash_dmg} PS)!",
        })
        if actor.current_hp > 0:
            self._check_hp_berries(side, actor, events)
        self._check_and_emit_faint(side, actor, events)

    def _resolve_fixed_damage_move(
        self,
        side: str,
        actor: PokemonState,
        def_side: str,
        defender: PokemonState,
        move: MoveState,
        snapshot: BattleSnapshot,
        events: List[Dict[str, Any]],
    ) -> None:
        fd = move.fixed_damage
        ignores_def_ab = (actor.ability or "").lower() in ("mold breaker", "teravolt", "turboblaze")

        # Verificar inmunidad de tipo (Seismic Toss vs Ghost, Night Shade vs Normal, Super Fang vs Ghost, Fissure vs Flying, etc.)
        eff, is_immune = _compute_move_effectiveness(move, defender, attacker=actor, weather=snapshot.weather)
        if is_immune or eff == 0.0:
            events.append({
                "type": "IMMUNE",
                "side": def_side,
                "pokemon": defender.species,
                "text": f"No afecta a {defender.species}...",
            })
            return

        if fd == "ohko":
            if (defender.ability or "").lower() == "sturdy" and not ignores_def_ab:
                events.append({"type": "IMMUNE", "side": def_side, "pokemon": defender.species, "text": f"¡Robustez protege a {defender.species} de ataques fulminantes!"})
                return
            if move.id == "sheer-cold" and "Ice" in defender.types:
                events.append({"type": "IMMUNE", "side": def_side, "pokemon": defender.species, "text": f"No afecta a {defender.species}..."})
                return
            if actor.level < defender.level:
                events.append({"type": "MESSAGE", "text": "¡Pero falló! (Nivel inferior al objetivo)"})
                return
            dmg = defender.current_hp
        elif fd == "level":
            dmg = max(1, int(actor.level))
        elif fd == "40":
            dmg = 40
        elif fd == "20":
            dmg = 20
        elif fd == "half_hp":
            dmg = max(1, math.floor(defender.current_hp / 2.0))
        elif fd == "endeavor":
            if actor.current_hp >= defender.current_hp:
                events.append({"type": "MESSAGE", "text": "¡Pero falló!"})
                return
            dmg = defender.current_hp - actor.current_hp
        elif fd == "final_gambit":
            dmg = actor.current_hp
            self._last_self_faint_side = side
            actor.current_hp = 0
            self._check_and_emit_faint(side, actor, events)
        elif fd == "counter":
            last_dmg = int(actor.volatiles.get("last_damage_taken", 0))
            last_cat = actor.volatiles.get("last_damage_category")
            if last_dmg <= 0 or last_cat != "physical":
                events.append({"type": "MESSAGE", "text": "¡Pero falló! (No recibió ningún ataque físico)"})
                return
            dmg = last_dmg * 2
        elif fd == "mirror_coat":
            last_dmg = int(actor.volatiles.get("last_damage_taken", 0))
            last_cat = actor.volatiles.get("last_damage_category")
            if last_dmg <= 0 or last_cat != "special":
                events.append({"type": "MESSAGE", "text": "¡Pero falló! (No recibió ningún ataque especial)"})
                return
            dmg = last_dmg * 2
        elif fd == "metal_burst":
            last_dmg = int(actor.volatiles.get("last_damage_taken", 0))
            if last_dmg <= 0:
                events.append({"type": "MESSAGE", "text": "¡Pero falló! (No recibió daño este turno)"})
                return
            dmg = max(1, math.floor(last_dmg * 1.5))
        else:
            return

        # Sustituto
        if defender.substitute_hp > 0 and (actor.ability or "").lower() != "infiltrator":
            sub_dmg = min(defender.substitute_hp, dmg)
            defender.substitute_hp -= sub_dmg
            if defender.substitute_hp <= 0:
                defender.substitute_hp = 0
                defender.volatiles.pop("substitute", None)
                events.append({
                    "type": "VOLATILE_END", "side": def_side, "pokemon": defender.species, "volatile": "substitute",
                    "text": f"¡El sustituto de {defender.species} recibió el golpe y se rompió!",
                })
            else:
                events.append({"type": "MESSAGE", "side": def_side, "pokemon": defender.species, "text": f"¡El sustituto absorbió el daño por {defender.species}!"})
            return

        was_full_hp = defender.current_hp >= defender.max_hp
        actual_dmg = min(defender.current_hp, dmg)
        if was_full_hp and dmg >= defender.current_hp and defender.max_hp > 1:
            if (defender.item or "").lower() == "focus sash":
                actual_dmg = defender.current_hp - 1
                defender.item = None
                events.append({"type": "ITEM", "side": def_side, "pokemon": defender.species, "text": f"¡{defender.species} resistió el golpe usando su Focus Sash!"})
            elif (defender.ability or "").lower() == "sturdy" and not ignores_def_ab and fd != "ohko":
                actual_dmg = defender.current_hp - 1
                events.append({"type": "ABILITY", "side": def_side, "pokemon": defender.species, "text": f"¡{defender.species} resistió el golpe gracias a Sturdy!"})

        defender.current_hp = max(0, defender.current_hp - actual_dmg)
        defender.volatiles["took_damage_this_turn"] = int(defender.volatiles.get("took_damage_this_turn", 0)) + actual_dmg
        defender.volatiles["last_damage_taken"] = actual_dmg
        defender.volatiles["last_damage_category"] = move.category
        events.append({
            "type": "DAMAGE",
            "side": def_side,
            "pokemon": defender.species,
            "damage": actual_dmg,
            "remaining_hp": defender.current_hp,
            "max_hp": defender.max_hp,
            "hp_percent": round(defender.hp_percent, 3),
            "critical": False,
            "effectiveness": 1.0,
            "text": "¡Golpe fulminante!" if fd == "ohko" else f"¡{defender.species} recibió {actual_dmg} puntos de daño!",
        })
        if defender.current_hp > 0:
            self._check_hp_berries(def_side, defender, events)
        if move.makes_contact and not actor.is_fainted and actor.current_hp > 0:
            self._apply_contact_punishment(side, actor, def_side, defender, snapshot, events)
        fainted_now = self._check_and_emit_faint(def_side, defender, events)
        if fainted_now and defender.volatiles.get("destiny_bond") and not actor.is_fainted and actor.current_hp > 0:
            actor.current_hp = 0
            events.append({"type": "MESSAGE", "text": f"¡{defender.species} arrastró consigo a {actor.species} por Mismo Destino!"})
            self._check_and_emit_faint(side, actor, events)

    # =========================================================================
    # EFECTOS DE MOVIMIENTOS DE ESTADO Y CAMPO
    # =========================================================================

    def _resolve_status_move_effects(
        self,
        side: str,
        actor: PokemonState,
        def_side: str,
        defender: PokemonState,
        move: MoveState,
        snapshot: BattleSnapshot,
        events: List[Dict[str, Any]],
    ) -> None:
        own_side = snapshot.player_side if side == "player" else snapshot.ai_side
        opp_side = snapshot.player_side if def_side == "player" else snapshot.ai_side

        # 0. Movimientos especiales de estado (Trick / Switcheroo, Curse, Belly Drum, Haze)
        if move.id in ("trick", "switcheroo"):
            ignores_ab = (actor.ability or "").lower() in ("mold breaker", "teravolt", "turboblaze")
            def_sticky = (defender.ability or "").lower() == "sticky hold" and not ignores_ab
            if (
                (not actor.item and not defender.item)
                or actor.mega_stone or actor.can_mega
                or defender.mega_stone or defender.can_mega
                or def_sticky
                or defender.substitute_hp > 0
            ):
                events.append({"type": "MESSAGE", "text": "¡Pero falló!"})
                return
            actor.item, defender.item = defender.item, actor.item
            actor.volatiles.pop("choice_lock", None)
            defender.volatiles.pop("choice_lock", None)
            events.append({
                "type": "ITEM",
                "side": side,
                "pokemon": actor.species,
                "text": f"¡{actor.species} intercambió objetos con {defender.species}!",
            })
            return

        if move.id == "curse":
            if "Ghost" in actor.types:
                if defender.volatiles.get("curse") or defender.is_fainted:
                    events.append({"type": "MESSAGE", "text": "¡Pero falló!"})
                    return
                cost = max(1, math.floor(actor.max_hp / 2.0))
                actor.current_hp = max(0, actor.current_hp - cost)
                defender.volatiles["curse"] = True
                events.append({
                    "type": "DAMAGE",
                    "side": side,
                    "pokemon": actor.species,
                    "damage": cost,
                    "remaining_hp": actor.current_hp,
                    "max_hp": actor.max_hp,
                    "hp_percent": round(actor.hp_percent, 3),
                    "text": f"¡{actor.species} redujo sus PS a la mitad y maldijo a {defender.species}!",
                })
                events.append({
                    "type": "VOLATILE",
                    "side": def_side,
                    "pokemon": defender.species,
                    "volatile": "curse",
                    "text": f"¡{defender.species} está bajo los efectos de una Maldición!",
                })
                self._check_and_emit_faint(side, actor, events)
                return
            else:
                self._apply_stat_boosts(side, actor, {"spe": -1, "atk": 1, "def": 1}, events)
                return

        if move.id in ("belly-drum", "bellydrum"):
            cost = math.floor(actor.max_hp / 2.0)
            if actor.current_hp <= cost or actor.boosts.atk >= 6:
                events.append({"type": "MESSAGE", "text": "¡Pero no tiene suficientes PS para usar Tambor!"})
                return
            actor.current_hp -= cost
            events.append({
                "type": "DAMAGE",
                "side": side,
                "pokemon": actor.species,
                "damage": cost,
                "remaining_hp": actor.current_hp,
                "max_hp": actor.max_hp,
                "hp_percent": round(actor.hp_percent, 3),
                "text": f"¡{actor.species} redujo sus PS a la mitad y maximizó su Ataque!",
            })
            self._apply_stat_boosts(side, actor, {"atk": 12}, events)
            return

        if move.id == "haze":
            actor.boosts.reset()
            defender.boosts.reset()
            events.append({
                "type": "CLEAR_BOOST",
                "side": "both",
                "player_boosts": snapshot.player_active.boosts.to_dict() if snapshot.player_active else {},
                "ai_boosts": snapshot.ai_active.boosts.to_dict() if snapshot.ai_active else {},
                "text": "¡Se han eliminado todos los cambios de características en el combate!",
            })
            return

        if move.id == "pain-split":
            avg_hp = max(1, math.floor((actor.current_hp + defender.current_hp) / 2.0))
            actor.current_hp = min(actor.max_hp, avg_hp)
            defender.current_hp = min(defender.max_hp, avg_hp)
            events.append({
                "type": "MESSAGE",
                "text": f"¡{actor.species} y {defender.species} compartieron su dolor (PS igualados a {avg_hp})!",
            })
            return

        if move.id == "wish":
            if own_side.wish_turns > 0:
                events.append({"type": "MESSAGE", "text": "¡Pero ya hay un Deseo pendiente!"})
            else:
                own_side.wish_turns = 2
                own_side.wish_heal = max(1, math.floor(actor.max_hp / 2.0))
                events.append({
                    "type": "FIELD",
                    "side": side,
                    "text": f"¡{actor.species} pidió un Deseo!",
                })
            return

        if move.id in ("heal-bell", "aromatherapy"):
            team = ([snapshot.player_active] + snapshot.player_bench) if side == "player" else ([snapshot.ai_active] + snapshot.ai_bench)
            cured = 0
            for p in team:
                if p and not p.is_fainted and p.status is not None:
                    p.status = None
                    p.status_counter = 0
                    p.sleep_turns = 0
                    cured += 1
            events.append({
                "type": "STATUS_CURE",
                "side": side,
                "pokemon": actor.species,
                "text": f"¡El sonido curativo sanó los problemas de estado del equipo ({cured} curados)!",
            })
            return

        if move.id == "perish-song":
            for s_lbl, p in ((side, actor), (def_side, defender)):
                if p and not p.is_fainted and "perish_count" not in p.volatiles and (p.ability or "").lower() != "soundproof":
                    p.volatiles["perish_count"] = 3
            events.append({
                "type": "MESSAGE",
                "text": "¡Todo Pokémon que escuchó el Canto Mortal caerá en 3 turnos!",
            })
            return

        if move.id == "clangorous-soul":
            cost = math.floor(actor.max_hp / 3.0)
            if actor.current_hp <= cost:
                events.append({"type": "MESSAGE", "text": "¡Pero no tiene suficientes PS!"})
                return
            actor.current_hp -= cost
            events.append({
                "type": "DAMAGE", "side": side, "pokemon": actor.species, "damage": cost,
                "remaining_hp": actor.current_hp, "max_hp": actor.max_hp, "hp_percent": round(actor.hp_percent, 3),
                "text": f"¡{actor.species} sacrificó PS (-{cost}) para potenciar todas sus estadísticas!",
            })
            self._apply_stat_boosts(side, actor, {"atk": 1, "def": 1, "spa": 1, "spd": 1, "spe": 1}, events)
            return

        if move.id == "fillet-away":
            cost = math.floor(actor.max_hp / 2.0)
            if actor.current_hp <= cost:
                events.append({"type": "MESSAGE", "text": "¡Pero no tiene suficientes PS!"})
                return
            actor.current_hp -= cost
            events.append({
                "type": "DAMAGE", "side": side, "pokemon": actor.species, "damage": cost,
                "remaining_hp": actor.current_hp, "max_hp": actor.max_hp, "hp_percent": round(actor.hp_percent, 3),
                "text": f"¡{actor.species} sacrificó la mitad de sus PS (-{cost})!",
            })
            self._apply_stat_boosts(side, actor, {"atk": 2, "spa": 2, "spe": 2}, events)
            return

        if move.id in ("healing-wish", "lunar-dance"):
            bench = snapshot.player_bench if side == "player" else snapshot.ai_bench
            has_alive_teammate = any(not p.is_fainted and p.current_hp > 0 for p in bench)
            if not has_alive_teammate:
                events.append({"type": "MESSAGE", "text": "¡Pero falló! (No hay compañeros disponibles en la banca)"})
                return
            self._last_self_faint_side = side
            actor.current_hp = 0
            self._check_and_emit_faint(side, actor, events)
            own_side.healing_wish_pending = move.id
            events.append({
                "type": "FIELD",
                "side": side,
                "text": f"¡El deseo curativo de {actor.species} aguardará al próximo aliado!",
            })
            return

        if move.id == "memento":
            if defender.substitute_hp > 0 or (defender.boosts.atk <= -6 and defender.boosts.spa <= -6):
                events.append({"type": "MESSAGE", "text": "¡Pero falló!"})
                return
            self._apply_stat_boosts(def_side, defender, {"atk": -2, "spa": -2}, events)
            self._last_self_faint_side = side
            actor.current_hp = 0
            self._check_and_emit_faint(side, actor, events)
            return

        # 1. Clima (Sunny Day, Rain Dance, Sandstorm, Snowscape) — Rocas climáticas extienden de 5 a 8 turnos
        if move.weather:
            weather_rock_map = {
                "Sun": "heat rock",
                "Rain": "damp rock",
                "Sandstorm": "smooth rock",
                "Snow": "icy rock",
            }
            w_turns = 8 if (actor.item or "").lower() == weather_rock_map.get(move.weather) else 5
            snapshot.weather = move.weather
            snapshot.weather_turns = w_turns
            weather_names = {
                "Sun": "¡El sol empezó a brillar con fuerza!",
                "Rain": "¡Empezó a llover intensamente!",
                "Sandstorm": "¡Se ha desatado una tormenta de arena!",
                "Snow": "¡Empezó a nevar!",
            }
            events.append({
                "type": "WEATHER",
                "weather": move.weather,
                "turns": w_turns,
                "text": weather_names.get(move.weather, f"¡El clima cambió a {move.weather}!"),
            })

        # 2. Terrenos (Electric, Grassy, Psychic, Misty Terrain)
        if move.terrain:
            snapshot.terrain = move.terrain
            snapshot.terrain_turns = 5
            terrain_names = {
                "Electric": "¡Se ha creado un Campo Eléctrico en el terreno de combate!",
                "Grassy": "¡El terreno de combate se cubrió de hierba (Campo de Hierba)!",
                "Psychic": "¡Una extraña energía psíquica envuelve el terreno (Campo Psíquico)!",
                "Misty": "¡La niebla envuelve el terreno de combate (Campo de Niebla)!",
            }
            events.append({
                "type": "TERRAIN",
                "terrain": move.terrain,
                "turns": 5,
                "text": terrain_names.get(move.terrain, f"¡El terreno cambió a {move.terrain}!"),
            })

        # 3. Espacio Raro (Trick Room)
        if move.pseudo_weather == "trick_room":
            if snapshot.trick_room_turns > 0:
                snapshot.trick_room_turns = 0
                events.append({
                    "type": "FIELD",
                    "text": "¡Se han restaurado las dimensiones alteradas del Espacio Raro!",
                })
            else:
                snapshot.trick_room_turns = 5
                events.append({
                    "type": "FIELD",
                    "text": f"¡{actor.species} alteró las dimensiones! ¡Los Pokémon más lentos se moverán primero!",
                })

        # 4. Condiciones de lado: Hazards y Pantallas / Tailwind
        if move.side_condition:
            sc = move.side_condition
            if sc == "stealth_rock":
                if not opp_side.stealth_rock:
                    opp_side.stealth_rock = True
                    events.append({"type": "SIDE_CONDITION", "side": def_side, "condition": sc, "text": "¡Rocas afiladas flotan en el campo rival (Trampa Rocas)!"})
                else:
                    events.append({"type": "MESSAGE", "text": "¡Pero ya había Trampa Rocas en el campo rival!"})
            elif sc == "spikes":
                if opp_side.spikes < 3:
                    opp_side.spikes += 1
                    events.append({"type": "SIDE_CONDITION", "side": def_side, "condition": sc, "layers": opp_side.spikes, "text": f"¡Se esparcieron Púas en el campo rival (Capa {opp_side.spikes}/3)!"})
                else:
                    events.append({"type": "MESSAGE", "text": "¡No se pueden colocar más capas de Púas!"})
            elif sc == "toxic_spikes":
                if opp_side.toxic_spikes < 2:
                    opp_side.toxic_spikes += 1
                    events.append({"type": "SIDE_CONDITION", "side": def_side, "condition": sc, "layers": opp_side.toxic_spikes, "text": f"¡Se esparcieron Púas Tóxicas en el campo rival (Capa {opp_side.toxic_spikes}/2)!"})
                else:
                    events.append({"type": "MESSAGE", "text": "¡No se pueden colocar más Púas Tóxicas!"})
            elif sc == "sticky_web":
                if not opp_side.sticky_web:
                    opp_side.sticky_web = True
                    events.append({"type": "SIDE_CONDITION", "side": def_side, "condition": sc, "text": "¡Una Red Viscosa se extendió a los pies del equipo rival!"})
                else:
                    events.append({"type": "MESSAGE", "text": "¡Pero ya había una Red Viscosa!"})
            elif sc == "reflect":
                if own_side.reflect_turns == 0:
                    turns = 8 if (actor.item or "").lower() == "light clay" else 5
                    own_side.reflect_turns = turns
                    events.append({"type": "SIDE_CONDITION", "side": side, "condition": sc, "text": "¡Reflejo aumentó la defensa física del equipo!"})
                else:
                    events.append({"type": "MESSAGE", "text": "¡Pero Reflejo ya está activo!"})
            elif sc == "light_screen":
                if own_side.light_screen_turns == 0:
                    turns = 8 if (actor.item or "").lower() == "light clay" else 5
                    own_side.light_screen_turns = turns
                    events.append({"type": "SIDE_CONDITION", "side": side, "condition": sc, "text": "¡Pantalla de Luz aumentó la defensa especial del equipo!"})
                else:
                    events.append({"type": "MESSAGE", "text": "¡Pero Pantalla de Luz ya está activa!"})
            elif sc == "aurora_veil":
                if snapshot.weather == "Snow" and own_side.aurora_veil_turns == 0:
                    turns = 8 if (actor.item or "").lower() == "light clay" else 5
                    own_side.aurora_veil_turns = turns
                    events.append({"type": "SIDE_CONDITION", "side": side, "condition": sc, "text": "¡Velo Aurora protege al equipo contra ataques físicos y especiales!"})
                else:
                    events.append({"type": "MESSAGE", "text": "¡Pero Velo Aurora falló (requiere Nieve)!"})
            elif sc == "tailwind":
                if own_side.tailwind_turns == 0:
                    own_side.tailwind_turns = 4
                    events.append({"type": "SIDE_CONDITION", "side": side, "condition": sc, "text": "¡El Viento Afín sopla a favor del equipo duplicando su Velocidad!"})
                else:
                    events.append({"type": "MESSAGE", "text": "¡El Viento Afín ya está activo!"})

        # 5. Despejar Hazards y Pantallas (Defog)
        if move.hazard_clear == "defog":
            c_opp_h = opp_side.clear_hazards()
            c_opp_s = opp_side.clear_screens()
            c_own_h = own_side.clear_hazards()
            snapshot.terrain = None
            snapshot.terrain_turns = 0
            all_cleared = c_opp_h + c_opp_s + c_own_h
            events.append({
                "type": "FIELD",
                "text": f"¡{actor.species} despejó el campo de batalla ({', '.join(all_cleared) if all_cleared else 'niebla despejada'})!",
            })

        # 6. Curación directa (Recover, Roost, Synthesis, Moonlight, Morning Sun, Soft-Boiled, Slack Off, Rest)
        if move.heal_fraction > 0:
            if actor.current_hp >= actor.max_hp:
                events.append({"type": "MESSAGE", "text": f"¡Los PS de {actor.species} ya están al máximo!"})
            else:
                frac = move.heal_fraction
                if move.id in ("synthesis", "moonlight", "morning-sun"):
                    if snapshot.weather == "Sun":
                        frac = 0.667
                    elif snapshot.weather in ("Rain", "Sandstorm", "Snow"):
                        frac = 0.25
                heal_amt = max(1, math.floor(actor.max_hp * frac))
                actor.current_hp = min(actor.max_hp, actor.current_hp + heal_amt)
                if move.id == "roost":
                    actor.volatiles["roosted"] = True
                if move.id == "rest":
                    actor.status = "SLP"
                    # En Showdown, Rest duerme exactamente 2 turnos completos y despierta en el 3º
                    # (como _can_execute_move decrementa antes de comprobar <= 0, 3 -> 2(duerme) -> 1(duerme) -> 0(despierta))
                    actor.sleep_turns = 3
                    actor.status_counter = 0
                    events.append({
                        "type": "STATUS",
                        "side": side,
                        "pokemon": actor.species,
                        "status": "SLP",
                        "text": f"¡{actor.species} se durmió y recuperó toda su salud!",
                    })
                    self._check_status_berries(side, actor, events)
                events.append({
                    "type": "HEAL",
                    "side": side,
                    "pokemon": actor.species,
                    "heal_amount": heal_amt,
                    "remaining_hp": actor.current_hp,
                    "max_hp": actor.max_hp,
                    "hp_percent": round(actor.hp_percent, 3),
                    "text": f"¡{actor.species} recuperó {heal_amt} PS!",
                })

        # 7. Sustituto (Substitute)
        if move.volatile_status == "substitute":
            sub_cost = math.floor(actor.max_hp * 0.25)
            if actor.substitute_hp > 0:
                events.append({"type": "MESSAGE", "text": f"¡{actor.species} ya tiene un sustituto!"})
            elif actor.current_hp <= sub_cost or sub_cost <= 0:
                events.append({"type": "MESSAGE", "text": "¡Pero no tiene suficiente salud para crear un sustituto!"})
            else:
                actor.current_hp -= sub_cost
                actor.substitute_hp = sub_cost
                actor.volatiles["substitute"] = True
                events.append({
                    "type": "VOLATILE",
                    "side": side,
                    "pokemon": actor.species,
                    "volatile": "substitute",
                    "remaining_hp": actor.current_hp,
                    "hp_percent": round(actor.hp_percent, 3),
                    "text": f"¡{actor.species} creó un sustituto ({sub_cost} PS)!",
                })

        # 8. Otros estados volátiles (propios como focus_energy/destiny_bond o rivales como Leech Seed/Taunt/Confusion/Encore/Yawn)
        elif move.volatile_status and move.volatile_status != "protect":
            if move.volatile_status in ("focus_energy", "destiny_bond"):
                actor.volatiles[move.volatile_status] = True
                v_msg = (
                    f"¡{actor.species} está concentrando su energía (críticos aumentados)!"
                    if move.volatile_status == "focus_energy"
                    else f"¡{actor.species} está intentando arrastrar a su rival con Mismo Destino!"
                )
                events.append({
                    "type": "VOLATILE",
                    "side": side,
                    "pokemon": actor.species,
                    "volatile": move.volatile_status,
                    "text": v_msg,
                })
            elif defender.substitute_hp > 0 and not move.sound_based:
                events.append({"type": "MESSAGE", "text": "¡Pero el sustituto bloqueó el efecto!"})
            else:
                self._inflict_volatile(def_side, defender, move.volatile_status, events, move_type=move.type)

        # 9. Estados alterados no volátiles al objetivo (Will-O-Wisp, Thunder Wave, Toxic, Spore, Sleep Powder)
        if move.target_status:
            if defender.substitute_hp > 0:
                events.append({"type": "MESSAGE", "text": "¡Pero el sustituto bloqueó el estado!"})
            else:
                applied = self._try_inflict_status(
                    def_side,
                    defender,
                    move.target_status,
                    snapshot,
                    events,
                    move_type=move.type,
                    is_powder=("powder" in move.id or "spore" in move.id),
                )
                if not applied:
                    events.append({"type": "MESSAGE", "text": f"¡No afectó a {defender.species}!"})

        # 10. Boosts propios (Swords Dance, Dragon Dance, Calm Mind, Nasty Plot, Quiver Dance, Bulk Up, Shell Smash, Growth)
        if move.self_boosts:
            boosts_to_apply = dict(move.self_boosts)
            if move.id == "growth" and snapshot.weather == "Sun":
                boosts_to_apply = {"atk": 2, "spa": 2}
            self._apply_stat_boosts(side, actor, boosts_to_apply, events)

        # 11. Boosts / drops al objetivo (Defog, Parting Shot, Charm, Scary Face)
        if move.boosts:
            if defender.substitute_hp > 0 and move.hazard_clear != "defog":
                events.append({"type": "MESSAGE", "text": "¡El sustituto de " + defender.species + " evitó la reducción!"})
            else:
                self._apply_stat_boosts(def_side, defender, move.boosts, events)

        # 12. Phazing (Roar / Whirlwind)
        if move.force_switch and not defender.is_fainted:
            self._force_random_switch(def_side, snapshot, events)

        # 13. Pivot de estado (Parting Shot / Teleport)
        if move.self_switch and not actor.is_fainted:
            self._auto_pivot_switch(side, snapshot, events)

    # =========================================================================
    # CAMBIOS (SWITCHES), ENTRY HAZARDS Y HABILIDADES DE ENTRADA
    # =========================================================================

    def _handle_switch(
        self,
        side: str,
        choice_id: str,
        snapshot: BattleSnapshot,
        events: List[Dict[str, Any]],
    ) -> None:
        bench = snapshot.player_bench if side == "player" else snapshot.ai_bench
        active = snapshot.player_active if side == "player" else snapshot.ai_active

        found_idx = -1
        for idx, p in enumerate(bench):
            if (p.id == choice_id or p.species.lower() == choice_id.lower()) and not p.is_fainted and p.current_hp > 0:
                found_idx = idx
                break

        if found_idx == -1:
            events.append({"type": "MESSAGE", "text": f"Cambio inválido: {choice_id} no está disponible."})
            return

        prev_species = active.species if active else None
        new_active = bench.pop(found_idx)
        if active:
            # Habilidades al salir del campo (Regenerator / Natural Cure)
            out_ability = (active.ability or "").lower()
            if not active.is_fainted and active.current_hp > 0:
                if out_ability == "regenerator" and active.current_hp < active.max_hp:
                    regen = max(1, math.floor(active.max_hp / 3.0))
                    actual_heal = min(active.max_hp - active.current_hp, regen)
                    active.current_hp += actual_heal
                    events.append({
                        "type": "ABILITY",
                        "side": side,
                        "pokemon": active.species,
                        "ability": "Regenerator",
                        "heal_amount": actual_heal,
                        "text": f"¡Regeneración restauró la salud de {active.species} al retirarse (+{actual_heal} PS)!",
                    })
                elif out_ability == "natural cure" and active.status is not None:
                    active.status = None
                    active.status_counter = 0
                    active.sleep_turns = 0
                    events.append({
                        "type": "ABILITY",
                        "side": side,
                        "pokemon": active.species,
                        "ability": "Natural Cure",
                        "text": f"¡Cura Natural eliminó el problema de estado de {active.species} al retirarse!",
                    })

            active.clear_volatile_state_on_switch()
            bench.append(active)

        new_active.active_turns = 0
        new_active.revealed = True
        new_active.volatiles["switched_in_this_turn"] = True
        if side == "player":
            snapshot.player_active = new_active
            events.append({
                "type": "SWITCH",
                "side": "player",
                "pokemon": new_active.species,
                "previous_pokemon": prev_species,
                "pokemon_state": new_active.to_dict(),
                "text": f"¡Adelante, {new_active.species}!",
            })
        else:
            snapshot.ai_active = new_active
            events.append({
                "type": "SWITCH",
                "side": "ai",
                "pokemon": new_active.species,
                "previous_pokemon": prev_species,
                "pokemon_state": new_active.to_dict(),
                "text": f"¡El rival envió a {new_active.species}!",
            })

        # Aplicar Entry Hazards al entrar al campo
        self._apply_switch_in_hazards(side, new_active, snapshot, events)

        # Deseo Cura (Healing Wish) / Danza Lunar (Lunar Dance): cura al aliado al entrar (Gen 8/9: solo si lo necesita)
        own_side = snapshot.player_side if side == "player" else snapshot.ai_side
        if own_side.healing_wish_pending and not new_active.is_fainted and new_active.current_hp > 0:
            hw_kind = own_side.healing_wish_pending
            needs_hp = new_active.current_hp < new_active.max_hp
            needs_status = new_active.status is not None
            needs_pp = (hw_kind == "lunar-dance") and any(m.pp < m.max_pp for m in new_active.moves)
            if needs_hp or needs_status or needs_pp:
                heal_amt = new_active.max_hp - new_active.current_hp
                new_active.current_hp = new_active.max_hp
                new_active.status = None
                new_active.status_counter = 0
                new_active.sleep_turns = 0
                if hw_kind == "lunar-dance":
                    for m in new_active.moves:
                        m.pp = m.max_pp
                own_side.healing_wish_pending = None
                hw_label = "La Danza Lunar" if hw_kind == "lunar-dance" else "El Deseo Cura"
                events.append({
                    "type": "HEAL",
                    "side": side,
                    "pokemon": new_active.species,
                    "heal_amount": heal_amt,
                    "remaining_hp": new_active.current_hp,
                    "max_hp": new_active.max_hp,
                    "hp_percent": 1.0,
                    "text": f"¡{hw_label} restauró por completo a {new_active.species}!",
                })

        # Si sobrevivió a las hazards, activar habilidades de entrada (Intimidate, Drizzle, Drought, etc.)
        if not new_active.is_fainted and new_active.current_hp > 0:
            opp_poke = snapshot.ai_active if side == "player" else snapshot.player_active
            self._trigger_entry_ability(side, new_active, opp_poke, snapshot, events)

    def _apply_switch_in_hazards(
        self,
        side: str,
        pokemon: PokemonState,
        snapshot: BattleSnapshot,
        events: List[Dict[str, Any]],
    ) -> None:
        side_cond = snapshot.player_side if side == "player" else snapshot.ai_side
        item_low = (pokemon.item or "").lower()
        ability_low = (pokemon.ability or "").lower()

        # Heavy-Duty Boots ignora todas las hazards de entrada
        if item_low == "heavy-duty boots":
            return

        # 1. Stealth Rock (afecta a todos salvo Magic Guard)
        if side_cond.stealth_rock and ability_low != "magic guard":
            eff = get_type_effectiveness("Rock", pokemon.types)
            sr_dmg = max(1, math.floor(pokemon.max_hp * 0.125 * eff))
            pokemon.current_hp = max(0, pokemon.current_hp - sr_dmg)
            pokemon.volatiles["took_damage_this_turn"] = int(pokemon.volatiles.get("took_damage_this_turn", 0)) + sr_dmg
            events.append({
                "type": "HAZARD_DAMAGE",
                "side": side,
                "pokemon": pokemon.species,
                "damage": sr_dmg,
                "remaining_hp": pokemon.current_hp,
                "max_hp": pokemon.max_hp,
                "hp_percent": round(pokemon.hp_percent, 3),
                "text": f"¡Las rocas afiladas hirieron a {pokemon.species} (-{sr_dmg} PS)!",
            })
            if self._check_and_emit_faint(side, pokemon, events):
                return

        # Las siguientes hazards solo afectan a Pokémon que tocan el suelo (is_grounded)
        if not pokemon.is_grounded():
            return

        # 2. Spikes (1 capa = 1/8, 2 capas = 1/6, 3 capas = 1/4)
        if side_cond.spikes > 0 and ability_low != "magic guard":
            frac_map = {1: 1.0 / 8.0, 2: 1.0 / 6.0, 3: 1.0 / 4.0}
            sp_dmg = max(1, math.floor(pokemon.max_hp * frac_map.get(side_cond.spikes, 0.125)))
            pokemon.current_hp = max(0, pokemon.current_hp - sp_dmg)
            pokemon.volatiles["took_damage_this_turn"] = int(pokemon.volatiles.get("took_damage_this_turn", 0)) + sp_dmg
            events.append({
                "type": "HAZARD_DAMAGE",
                "side": side,
                "pokemon": pokemon.species,
                "damage": sp_dmg,
                "remaining_hp": pokemon.current_hp,
                "max_hp": pokemon.max_hp,
                "hp_percent": round(pokemon.hp_percent, 3),
                "text": f"¡{pokemon.species} sufrió daño por las Púas (-{sp_dmg} PS)!",
            })
            if self._check_and_emit_faint(side, pokemon, events):
                return

        # 3. Toxic Spikes (Veneno en tierra las absorbe; 1 capa = PSN, 2 capas = TOX)
        if side_cond.toxic_spikes > 0:
            if "Poison" in pokemon.types:
                side_cond.toxic_spikes = 0
                events.append({
                    "type": "FIELD",
                    "side": side,
                    "text": f"¡{pokemon.species} absorbió las Púas Tóxicas del campo!",
                })
            elif "Steel" not in pokemon.types and pokemon.status is None:
                st_to_apply = "TOX" if side_cond.toxic_spikes >= 2 else "PSN"
                self._try_inflict_status(side, pokemon, st_to_apply, snapshot, events)

        # 4. Sticky Web (-1 Velocidad al entrar)
        if side_cond.sticky_web:
            events.append({
                "type": "MESSAGE",
                "side": side,
                "text": f"¡{pokemon.species} cayó en la Red Viscosa!",
            })
            self._apply_stat_boosts(side, pokemon, {"spe": -1}, events)

    def _trigger_entry_ability(
        self,
        side: str,
        pokemon: PokemonState,
        opponent: Optional[PokemonState],
        snapshot: BattleSnapshot,
        events: List[Dict[str, Any]],
    ) -> None:
        ability = (pokemon.ability or "").lower()
        if not ability:
            return

        opp_side = "ai" if side == "player" else "player"

        if ability == "intimidate" and opponent and not opponent.is_fainted and opponent.substitute_hp <= 0:
            opp_ab = (opponent.ability or "").lower()
            if opp_ab not in ("clear body", "white smoke", "hyper cutter", "inner focus", "oblivious", "scrappy"):
                events.append({
                    "type": "ABILITY",
                    "side": side,
                    "pokemon": pokemon.species,
                    "ability": "Intimidate",
                    "text": f"¡Intimidación de {pokemon.species} bajó el Ataque de {opponent.species}!",
                })
                self._apply_stat_boosts(opp_side, opponent, {"atk": -1}, events)

        elif ability in ("drizzle", "drought", "sand stream", "snow warning"):
            w_map = {
                "drizzle": ("Rain", "damp rock", "¡Llovizna de " + pokemon.species + " hizo que empezara a llover!"),
                "drought": ("Sun", "heat rock", "¡Sequía de " + pokemon.species + " intensificó los rayos del sol!"),
                "sand stream": ("Sandstorm", "smooth rock", "¡Chorro Arena de " + pokemon.species + " desató una tormenta de arena!"),
                "snow warning": ("Snow", "icy rock", "¡Nevada de " + pokemon.species + " hizo que empezara a nevar!"),
            }
            w_type, rock_item, w_text = w_map[ability]
            w_turns = 8 if (pokemon.item or "").lower() == rock_item else 5
            if snapshot.weather != w_type:
                snapshot.weather = w_type
                snapshot.weather_turns = w_turns
                events.append({"type": "WEATHER", "weather": w_type, "turns": w_turns, "text": w_text})

        elif ability in ("electric surge", "grassy surge", "psychic surge", "misty surge"):
            t_map = {
                "electric surge": ("Electric", f"¡Electrogénesis de {pokemon.species} creó un Campo Eléctrico!"),
                "grassy surge": ("Grassy", f"¡Herbogénesis de {pokemon.species} creó un Campo de Hierba!"),
                "psychic surge": ("Psychic", f"¡Psicogénesis de {pokemon.species} creó un Campo Psíquico!"),
                "misty surge": ("Misty", f"¡Nebulogénesis de {pokemon.species} creó un Campo de Niebla!"),
            }
            t_type, t_text = t_map[ability]
            if snapshot.terrain != t_type:
                snapshot.terrain = t_type
                snapshot.terrain_turns = 5
                events.append({"type": "TERRAIN", "terrain": t_type, "turns": 5, "text": t_text})

        elif ability == "imposter" and opponent and not opponent.is_fainted and opponent.substitute_hp <= 0:
            pokemon.types = list(opponent.types)
            pokemon.stats.atk = opponent.stats.atk
            pokemon.stats.def_ = opponent.stats.def_
            pokemon.stats.spa = opponent.stats.spa
            pokemon.stats.spd = opponent.stats.spd
            pokemon.stats.spe = opponent.stats.spe
            pokemon.boosts = type(opponent.boosts).from_dict(opponent.boosts.to_dict())
            pokemon.ability = opponent.ability
            copied_moves = []
            for m in opponent.moves:
                cloned = MoveState.from_dict(m.to_dict())
                cloned.max_pp = 5
                cloned.pp = 5
                copied_moves.append(cloned)
            if copied_moves:
                pokemon.moves = copied_moves
            pokemon.volatiles["transformed_into"] = opponent.species
            events.append({
                "type": "ABILITY",
                "side": side,
                "pokemon": pokemon.species,
                "ability": "Imposter",
                "pokemon_state": pokemon.to_dict(),
                "text": f"¡Impostor transformó a {pokemon.species} en {opponent.species}!",
            })

    def _trigger_absorption_ability(
        self,
        def_side: str,
        defender: PokemonState,
        def_ab: str,
        move_type: str,
        events: List[Dict[str, Any]],
    ) -> bool:
        """Aplica efectos de absorción/boost cuando una habilidad otorga inmunidad al tipo del ataque."""
        heal_map = {
            ("water absorb", "Water"): "Absorbe Agua",
            ("volt absorb", "Electric"): "Absorbe Electricidad",
            ("earth eater", "Ground"): "Geofagia",
            ("dry skin", "Water"): "Piel Seca",
        }
        if (def_ab, move_type) in heal_map:
            ab_es = heal_map[(def_ab, move_type)]
            if defender.current_hp < defender.max_hp:
                heal_amt = max(1, math.floor(defender.max_hp / 4.0))
                actual_heal = min(defender.max_hp - defender.current_hp, heal_amt)
                defender.current_hp += actual_heal
                events.append({
                    "type": "HEAL",
                    "side": def_side,
                    "pokemon": defender.species,
                    "heal_amount": actual_heal,
                    "remaining_hp": defender.current_hp,
                    "max_hp": defender.max_hp,
                    "hp_percent": round(defender.hp_percent, 3),
                    "text": f"¡{ab_es} de {defender.species} absorbió el ataque y restauró salud (+{actual_heal} PS)!",
                })
            else:
                events.append({
                    "type": "ABILITY",
                    "side": def_side,
                    "pokemon": defender.species,
                    "text": f"¡{ab_es} de {defender.species} absorbió el ataque sin recibir daño!",
                })
            return True

        boost_map = {
            ("storm drain", "Water"): ("Colector", {"spa": 1}),
            ("lightning rod", "Electric"): ("Pararrayos", {"spa": 1}),
            ("sap sipper", "Grass"): ("Herbívoro", {"atk": 1}),
            ("motor drive", "Electric"): ("Electromotor", {"spe": 1}),
            ("well-baked body", "Fire"): ("Cuerpo Horneado", {"def": 2}),
        }
        if (def_ab, move_type) in boost_map:
            ab_es, boosts = boost_map[(def_ab, move_type)]
            events.append({
                "type": "ABILITY",
                "side": def_side,
                "pokemon": defender.species,
                "text": f"¡{ab_es} de {defender.species} absorbió el ataque!",
            })
            self._apply_stat_boosts(def_side, defender, boosts, events)
            return True

        if def_ab == "flash fire" and move_type == "Fire":
            defender.volatiles["flash_fire"] = True
            events.append({
                "type": "ABILITY",
                "side": def_side,
                "pokemon": defender.species,
                "text": f"¡Absorbe Fuego de {defender.species} potenció sus ataques de tipo Fuego!",
            })
            return True

        return False

    # =========================================================================
    # EFECTOS DE FIN DE TURNO (Showdown runResiduals)
    # =========================================================================

    def _apply_end_of_turn_effects(
        self,
        snapshot: BattleSnapshot,
        events: List[Dict[str, Any]],
    ) -> None:
        # 1. Limpiar volátiles de 1 turno (Protect / Flinch / Roost) e incrementar active_turns
        for poke in (snapshot.player_active, snapshot.ai_active):
            if poke and not poke.is_fainted and poke.current_hp > 0:
                poke.volatiles.pop("protect", None)
                poke.volatiles.pop("flinch", None)
                poke.volatiles.pop("roosted", None)
                poke.active_turns += 1

        # 2. Clima: Daño residual de Tormenta de Arena y contador de turnos
        if snapshot.weather:
            if snapshot.weather == "Sandstorm":
                for side, poke in self._get_speed_ordered_actives(snapshot):
                    if not poke or poke.is_fainted or poke.current_hp <= 0:
                        continue
                    ab = (poke.ability or "").lower()
                    item = (poke.item or "").lower()
                    if (
                        not any(t in poke.types for t in ("Rock", "Ground", "Steel"))
                        and ab not in ("magic guard", "overcoat", "sand rush", "sand force", "sand veil")
                        and item != "safety goggles"
                    ):
                        sand_dmg = max(1, math.floor(poke.max_hp / 16.0))
                        poke.current_hp = max(0, poke.current_hp - sand_dmg)
                        events.append({
                            "type": "WEATHER_DAMAGE",
                            "side": side,
                            "pokemon": poke.species,
                            "damage": sand_dmg,
                            "remaining_hp": poke.current_hp,
                            "max_hp": poke.max_hp,
                            "hp_percent": round(poke.hp_percent, 3),
                            "text": f"¡La tormenta de arena zarandea a {poke.species} (-{sand_dmg} PS)!",
                        })
                        self._check_and_emit_faint(side, poke, events)

            # 2b. Habilidades climáticas de fin de turno (Rain Dish, Ice Body, Dry Skin, Hydration)
            for side, poke in self._get_speed_ordered_actives(snapshot):
                if not poke or poke.is_fainted or poke.current_hp <= 0:
                    continue
                ab = (poke.ability or "").lower()
                if snapshot.weather == "Rain":
                    if ab == "rain dish" and poke.current_hp < poke.max_hp:
                        heal = max(1, math.floor(poke.max_hp / 16.0))
                        actual = min(poke.max_hp - poke.current_hp, heal)
                        poke.current_hp += actual
                        events.append({
                            "type": "HEAL", "side": side, "pokemon": poke.species, "heal_amount": actual,
                            "remaining_hp": poke.current_hp, "max_hp": poke.max_hp, "hp_percent": round(poke.hp_percent, 3),
                            "text": f"¡Cura Lluvia restauró salud a {poke.species} (+{actual} PS)!",
                        })
                    elif ab == "dry skin" and poke.current_hp < poke.max_hp:
                        heal = max(1, math.floor(poke.max_hp / 8.0))
                        actual = min(poke.max_hp - poke.current_hp, heal)
                        poke.current_hp += actual
                        events.append({
                            "type": "HEAL", "side": side, "pokemon": poke.species, "heal_amount": actual,
                            "remaining_hp": poke.current_hp, "max_hp": poke.max_hp, "hp_percent": round(poke.hp_percent, 3),
                            "text": f"¡Piel Seca restauró salud a {poke.species} bajo la lluvia (+{actual} PS)!",
                        })
                    elif ab == "hydration" and poke.status is not None:
                        poke.status = None
                        poke.status_counter = 0
                        poke.sleep_turns = 0
                        events.append({
                            "type": "ABILITY", "side": side, "pokemon": poke.species, "ability": "Hydration",
                            "text": f"¡Hidratación curó el problema de estado de {poke.species} bajo la lluvia!",
                        })
                elif snapshot.weather == "Snow":
                    if ab == "ice body" and poke.current_hp < poke.max_hp:
                        heal = max(1, math.floor(poke.max_hp / 16.0))
                        actual = min(poke.max_hp - poke.current_hp, heal)
                        poke.current_hp += actual
                        events.append({
                            "type": "HEAL", "side": side, "pokemon": poke.species, "heal_amount": actual,
                            "remaining_hp": poke.current_hp, "max_hp": poke.max_hp, "hp_percent": round(poke.hp_percent, 3),
                            "text": f"¡Gélido restauró salud a {poke.species} bajo la nieve (+{actual} PS)!",
                        })
                elif snapshot.weather == "Sun":
                    if ab == "dry skin":
                        sun_dmg = max(1, math.floor(poke.max_hp / 8.0))
                        poke.current_hp = max(0, poke.current_hp - sun_dmg)
                        events.append({
                            "type": "WEATHER_DAMAGE", "side": side, "pokemon": poke.species, "damage": sun_dmg,
                            "remaining_hp": poke.current_hp, "max_hp": poke.max_hp, "hp_percent": round(poke.hp_percent, 3),
                            "text": f"¡Piel Seca hizo que el sol dañara a {poke.species} (-{sun_dmg} PS)!",
                        })
                        self._check_and_emit_faint(side, poke, events)

            if snapshot.weather_turns > 0:
                snapshot.weather_turns -= 1
                if snapshot.weather_turns <= 0:
                    old_w = snapshot.weather
                    snapshot.weather = None
                    events.append({"type": "WEATHER_END", "text": f"¡El efecto climático ({old_w}) se ha disipado!"})

        # 3. Terreno: Curación de Campo de Hierba (Grassy Terrain) y contador de turnos
        if snapshot.terrain:
            if snapshot.terrain == "Grassy":
                for side, poke in self._get_speed_ordered_actives(snapshot):
                    if poke and not poke.is_fainted and 0 < poke.current_hp < poke.max_hp and poke.is_grounded():
                        gt_heal = max(1, math.floor(poke.max_hp / 16.0))
                        poke.current_hp = min(poke.max_hp, poke.current_hp + gt_heal)
                        events.append({
                            "type": "HEAL",
                            "side": side,
                            "pokemon": poke.species,
                            "heal_amount": gt_heal,
                            "remaining_hp": poke.current_hp,
                            "max_hp": poke.max_hp,
                            "hp_percent": round(poke.hp_percent, 3),
                            "text": f"¡El Campo de Hierba restauró la salud de {poke.species} (+{gt_heal} PS)!",
                        })

            if snapshot.terrain_turns > 0:
                snapshot.terrain_turns -= 1
                if snapshot.terrain_turns <= 0:
                    old_t = snapshot.terrain
                    snapshot.terrain = None
                    events.append({"type": "TERRAIN_END", "text": f"¡El {old_t} Terrain desapareció del campo!"})

        # 4. Contador de Trick Room
        if snapshot.trick_room_turns > 0:
            snapshot.trick_room_turns -= 1
            if snapshot.trick_room_turns <= 0:
                events.append({"type": "FIELD", "text": "¡Se han restaurado las dimensiones alteradas del Espacio Raro!"})

        # 5. Contadores de Pantallas y Tailwind en ambos lados
        for side_label, sc in (("player", snapshot.player_side), ("ai", snapshot.ai_side)):
            if sc.reflect_turns > 0:
                sc.reflect_turns -= 1
                if sc.reflect_turns == 0:
                    events.append({"type": "FIELD", "side": side_label, "text": f"¡El Reflejo del lado {'jugador' if side_label == 'player' else 'rival'} se disipó!"})
            if sc.light_screen_turns > 0:
                sc.light_screen_turns -= 1
                if sc.light_screen_turns == 0:
                    events.append({"type": "FIELD", "side": side_label, "text": f"¡La Pantalla de Luz del lado {'jugador' if side_label == 'player' else 'rival'} se disipó!"})
            if sc.aurora_veil_turns > 0:
                sc.aurora_veil_turns -= 1
                if sc.aurora_veil_turns == 0:
                    events.append({"type": "FIELD", "side": side_label, "text": f"¡El Velo Aurora del lado {'jugador' if side_label == 'player' else 'rival'} se disipó!"})
            if sc.tailwind_turns > 0:
                sc.tailwind_turns -= 1
                if sc.tailwind_turns == 0:
                    events.append({"type": "FIELD", "side": side_label, "text": f"¡El Viento Afín del lado {'jugador' if side_label == 'player' else 'rival'} cesó!"})
            if sc.wish_turns > 0:
                sc.wish_turns -= 1
                if sc.wish_turns == 0:
                    target_p = snapshot.player_active if side_label == "player" else snapshot.ai_active
                    if target_p and not target_p.is_fainted and target_p.current_hp > 0:
                        heal_val = min(target_p.max_hp - target_p.current_hp, sc.wish_heal)
                        if heal_val > 0:
                            target_p.current_hp += heal_val
                            events.append({
                                "type": "HEAL", "side": side_label, "pokemon": target_p.species,
                                "heal_amount": heal_val, "remaining_hp": target_p.current_hp,
                                "max_hp": target_p.max_hp, "hp_percent": round(target_p.hp_percent, 3),
                                "text": f"¡El Deseo se hizo realidad y curó a {target_p.species} (+{heal_val} PS)!",
                            })
                    sc.wish_heal = 0

        # 6. Efectos residuales individuales en orden de velocidad (Objetos, Leech Seed, BRN, PSN, TOX, Trapped, Speed Boost)
        for side, poke in self._get_speed_ordered_actives(snapshot):
            if not poke or poke.is_fainted or poke.current_hp <= 0:
                continue

            opp_side = "ai" if side == "player" else "player"
            opp_poke = snapshot.ai_active if side == "player" else snapshot.player_active
            ability = (poke.ability or "").lower()
            item = (poke.item or "").lower()

            # 6a. Leftovers / Black Sludge
            if item == "leftovers" and poke.current_hp < poke.max_hp:
                heal = max(1, math.floor(poke.max_hp / 16.0))
                poke.current_hp = min(poke.max_hp, poke.current_hp + heal)
                events.append({
                    "type": "HEAL",
                    "side": side,
                    "pokemon": poke.species,
                    "heal_amount": heal,
                    "remaining_hp": poke.current_hp,
                    "max_hp": poke.max_hp,
                    "hp_percent": round(poke.hp_percent, 3),
                    "text": f"¡{poke.species} recuperó un poco de salud con sus Restos (+{heal} PS)!",
                })
            elif item == "black sludge":
                if "Poison" in poke.types:
                    if poke.current_hp < poke.max_hp:
                        heal = max(1, math.floor(poke.max_hp / 16.0))
                        poke.current_hp = min(poke.max_hp, poke.current_hp + heal)
                        events.append({
                            "type": "HEAL",
                            "side": side,
                            "pokemon": poke.species,
                            "heal_amount": heal,
                            "remaining_hp": poke.current_hp,
                            "max_hp": poke.max_hp,
                            "hp_percent": round(poke.hp_percent, 3),
                            "text": f"¡{poke.species} recuperó salud con su Lodo Negro (+{heal} PS)!",
                        })
                elif ability != "magic guard":
                    sludge_dmg = max(1, math.floor(poke.max_hp / 8.0))
                    poke.current_hp = max(0, poke.current_hp - sludge_dmg)
                    events.append({
                        "type": "DAMAGE",
                        "side": side,
                        "pokemon": poke.species,
                        "damage": sludge_dmg,
                        "text": f"¡El Lodo Negro dañó a {poke.species} (-{sludge_dmg} PS)!",
                    })
                    if self._check_and_emit_faint(side, poke, events):
                        continue

            # 6b. Drenadoras (Leech Seed: drena 1/8 de vida y cura al oponente activo)
            if poke.volatiles.get("leech_seed") and ability != "magic guard":
                if opp_poke and not opp_poke.is_fainted and opp_poke.current_hp > 0:
                    seed_dmg = max(1, math.floor(poke.max_hp / 8.0))
                    actual_drain = min(poke.current_hp, seed_dmg)
                    poke.current_hp = max(0, poke.current_hp - actual_drain)
                    opp_poke.current_hp = min(opp_poke.max_hp, opp_poke.current_hp + actual_drain)
                    events.append({
                        "type": "DAMAGE",
                        "side": side,
                        "pokemon": poke.species,
                        "damage": actual_drain,
                        "remaining_hp": poke.current_hp,
                        "max_hp": poke.max_hp,
                        "hp_percent": round(poke.hp_percent, 3),
                        "text": f"¡Las Drenadoras restaron salud a {poke.species} (-{actual_drain} PS)!",
                    })
                    if self._check_and_emit_faint(side, poke, events):
                        continue

            # 6c. Quemadura (BRN: 1/16 max HP en Gen 9)
            if poke.status == "BRN" and ability != "magic guard":
                burn_dmg = max(1, math.floor(poke.max_hp / 16.0))
                poke.current_hp = max(0, poke.current_hp - burn_dmg)
                events.append({
                    "type": "STATUS_DAMAGE",
                    "side": side,
                    "pokemon": poke.species,
                    "damage": burn_dmg,
                    "remaining_hp": poke.current_hp,
                    "max_hp": poke.max_hp,
                    "hp_percent": round(poke.hp_percent, 3),
                    "status": "BRN",
                    "text": f"¡La quemadura causa daño a {poke.species} (-{burn_dmg} PS)!",
                })
                if self._check_and_emit_faint(side, poke, events):
                    continue

            # 6d. Veneno normal (PSN: 1/8 max HP, o cura 1/8 con Poison Heal)
            elif poke.status == "PSN":
                if ability == "poison heal":
                    if poke.current_hp < poke.max_hp:
                        ph_heal = max(1, math.floor(poke.max_hp / 8.0))
                        poke.current_hp = min(poke.max_hp, poke.current_hp + ph_heal)
                        events.append({"type": "HEAL", "side": side, "pokemon": poke.species, "heal_amount": ph_heal, "text": f"¡Antídoto restauró salud a {poke.species} (+{ph_heal} PS)!"})
                elif ability != "magic guard":
                    psn_dmg = max(1, math.floor(poke.max_hp / 8.0))
                    poke.current_hp = max(0, poke.current_hp - psn_dmg)
                    events.append({
                        "type": "STATUS_DAMAGE",
                        "side": side,
                        "pokemon": poke.species,
                        "damage": psn_dmg,
                        "remaining_hp": poke.current_hp,
                        "max_hp": poke.max_hp,
                        "hp_percent": round(poke.hp_percent, 3),
                        "status": "PSN",
                        "text": f"¡El veneno causa daño a {poke.species} (-{psn_dmg} PS)!",
                    })
                    if self._check_and_emit_faint(side, poke, events):
                        continue

            # 6e. Veneno grave progresivo (TOX: N/16 max HP, incrementando N cada turno)
            elif poke.status == "TOX":
                if poke.status_counter <= 0:
                    poke.status_counter = 1
                if ability == "poison heal":
                    if poke.current_hp < poke.max_hp:
                        ph_heal = max(1, math.floor(poke.max_hp / 8.0))
                        poke.current_hp = min(poke.max_hp, poke.current_hp + ph_heal)
                        events.append({"type": "HEAL", "side": side, "pokemon": poke.species, "heal_amount": ph_heal, "text": f"¡Antídoto restauró salud a {poke.species} (+{ph_heal} PS)!"})
                elif ability != "magic guard":
                    tox_dmg = max(1, math.floor(poke.max_hp * poke.status_counter / 16.0))
                    poke.current_hp = max(0, poke.current_hp - tox_dmg)
                    events.append({
                        "type": "STATUS_DAMAGE",
                        "side": side,
                        "pokemon": poke.species,
                        "damage": tox_dmg,
                        "remaining_hp": poke.current_hp,
                        "max_hp": poke.max_hp,
                        "hp_percent": round(poke.hp_percent, 3),
                        "status": "TOX",
                        "text": f"¡El veneno grave daña a {poke.species} (-{tox_dmg} PS)!",
                    })
                    poke.status_counter = min(15, poke.status_counter + 1)
                    if self._check_and_emit_faint(side, poke, events):
                        continue

            # 6f. Daño por atrapamiento parcial (Fire Spin / Whirlpool / Magma Storm: 1/8 max HP)
            if "partially_trapped" in poke.volatiles and ability != "magic guard":
                trap_dmg = max(1, math.floor(poke.max_hp / 8.0))
                poke.current_hp = max(0, poke.current_hp - trap_dmg)
                events.append({
                    "type": "DAMAGE",
                    "side": side,
                    "pokemon": poke.species,
                    "damage": trap_dmg,
                    "remaining_hp": poke.current_hp,
                    "max_hp": poke.max_hp,
                    "hp_percent": round(poke.hp_percent, 3),
                    "text": f"¡{poke.species} sufre daño en el vórtice (-{trap_dmg} PS)!",
                })
                poke.volatiles["partially_trapped"] = int(poke.volatiles["partially_trapped"]) - 1
                if poke.volatiles["partially_trapped"] <= 0:
                    poke.volatiles.pop("partially_trapped", None)
                    events.append({"type": "MESSAGE", "text": f"¡{poke.species} se liberó del vórtice!"})
                if self._check_and_emit_faint(side, poke, events):
                    continue

            # 6f2. Daño por Maldición de tipo Fantasma (Curse: 1/4 max HP)
            if poke.volatiles.get("curse") and ability != "magic guard":
                curse_dmg = max(1, math.floor(poke.max_hp / 4.0))
                poke.current_hp = max(0, poke.current_hp - curse_dmg)
                events.append({
                    "type": "DAMAGE",
                    "side": side,
                    "pokemon": poke.species,
                    "damage": curse_dmg,
                    "remaining_hp": poke.current_hp,
                    "max_hp": poke.max_hp,
                    "hp_percent": round(poke.hp_percent, 3),
                    "text": f"¡La maldición resta salud a {poke.species} (-{curse_dmg} PS)!",
                })
                if self._check_and_emit_faint(side, poke, events):
                    continue

            # 6f3. Salazón (Salt Cure: 1/8 PS máx, o 1/4 si el objetivo es Agua o Acero)
            if poke.volatiles.get("salt_cure") and ability != "magic guard":
                frac = 0.25 if any(t in poke.types for t in ("Water", "Steel")) else 0.125
                sc_dmg = max(1, math.floor(poke.max_hp * frac))
                poke.current_hp = max(0, poke.current_hp - sc_dmg)
                events.append({
                    "type": "DAMAGE", "side": side, "pokemon": poke.species, "damage": sc_dmg,
                    "remaining_hp": poke.current_hp, "max_hp": poke.max_hp, "hp_percent": round(poke.hp_percent, 3),
                    "text": f"¡La Salazón deshidrata a {poke.species} (-{sc_dmg} PS)!",
                })
                if self._check_and_emit_faint(side, poke, events):
                    continue

            # 6g. Contadores de Mofa (Taunt), Otra Vez (Encore), Bostezo (Yawn) y Canto Mortal (Perish Song)
            if "taunt" in poke.volatiles:
                poke.volatiles["taunt"] = int(poke.volatiles["taunt"]) - 1
                if poke.volatiles["taunt"] <= 0:
                    poke.volatiles.pop("taunt", None)
                    events.append({"type": "MESSAGE", "side": side, "text": f"¡El efecto de la Mofa sobre {poke.species} terminó!"})

            if "encore_turns" in poke.volatiles:
                poke.volatiles["encore_turns"] = int(poke.volatiles["encore_turns"]) - 1
                if poke.volatiles["encore_turns"] <= 0:
                    poke.volatiles.pop("encore_turns", None)
                    poke.volatiles.pop("encore_move", None)
                    events.append({"type": "MESSAGE", "side": side, "text": f"¡El efecto de Otra Vez sobre {poke.species} terminó!"})

            if "yawn" in poke.volatiles:
                poke.volatiles["yawn"] = int(poke.volatiles["yawn"]) - 1
                if poke.volatiles["yawn"] <= 0:
                    poke.volatiles.pop("yawn", None)
                    self._try_inflict_status(side, poke, "SLP", snapshot, events)

            if "perish_count" in poke.volatiles:
                poke.volatiles["perish_count"] = int(poke.volatiles["perish_count"]) - 1
                rem_p = poke.volatiles["perish_count"]
                events.append({"type": "MESSAGE", "side": side, "text": f"¡El contador de Canto Mortal de {poke.species} bajó a {rem_p}!"})
                if rem_p <= 0:
                    poke.volatiles.pop("perish_count", None)
                    poke.current_hp = 0
                    if self._check_and_emit_faint(side, poke, events):
                        continue

            # 6h. Activación de Flame Orb / Toxic Orb al final del turno
            if item == "flame orb" and poke.status is None:
                self._try_inflict_status(side, poke, "BRN", snapshot, events)
            elif item == "toxic orb" and poke.status is None:
                self._try_inflict_status(side, poke, "TOX", snapshot, events)

            # 6i. Habilidad Mudar (Shed Skin): 30% de curar estado al final del turno
            if ability == "shed skin" and poke.status is not None and random.random() < 0.30:
                poke.status = None
                poke.status_counter = 0
                poke.sleep_turns = 0
                events.append({
                    "type": "ABILITY", "side": side, "pokemon": poke.species, "ability": "Shed Skin",
                    "text": f"¡Mudar curó el problema de estado de {poke.species}!",
                })

            # 6j. Habilidad Impulso (Speed Boost): NO se activa el mismo turno en que entra por cambio
            if ability == "speed boost" and not poke.volatiles.get("switched_in_this_turn"):
                events.append({"type": "ABILITY", "side": side, "pokemon": poke.species, "text": f"¡Impulso de {poke.species} aumentó su Velocidad!"})
                self._apply_stat_boosts(side, poke, {"spe": 1}, events)
            poke.volatiles.pop("switched_in_this_turn", None)

    # =========================================================================
    # MÉTODOS AUXILIARES DE ESTADOS, BOOSTS, SECUNDARIOS Y PRECISIÓN
    # =========================================================================

    def _move_targets_opponent(self, move: MoveState, actor: Optional[PokemonState] = None) -> bool:
        """Determina si el movimiento apunta al Pokémon oponente (y por tanto está sujeto a Protect/Precisión)."""
        if move.category in ("physical", "special"):
            return True
        if move.target_status or move.boosts or move.force_switch:
            return True
        if move.volatile_status in ("leech_seed", "taunt", "confusion", "partially_trapped", "encore", "yawn", "salt_cure"):
            return True
        if move.id in ("pain-split", "memento", "trick", "switcheroo"):
            return True
        if move.id == "curse" and actor and "Ghost" in actor.types:
            return True
        return False

    def _check_move_accuracy(
        self,
        actor: PokemonState,
        defender: PokemonState,
        move: MoveState,
        weather: Optional[str],
    ) -> bool:
        # Movimientos OHKO usan fórmula especial de nivel de Showdown (ignoran etapas de precisión/evasión)
        if move.fixed_damage == "ohko":
            if actor.level < defender.level:
                return False
            if (actor.ability or "").lower() == "no guard" or (defender.ability or "").lower() == "no guard":
                return True
            base_ohko = 0.20 if (move.id == "sheer-cold" and "Ice" not in actor.types) else 0.30
            ohko_acc = min(1.0, base_ohko + 0.01 * (actor.level - defender.level))
            return random.random() <= ohko_acc

        if move.never_miss or move.accuracy > 1.0:
            return True
        # En Showdown (Gen 6+), Tóxico nunca falla si el usuario es de tipo Veneno
        if move.id == "toxic" and "Poison" in actor.types:
            return True
        if (actor.ability or "").lower() == "no guard" or (defender.ability or "").lower() == "no guard":
            return True

        base_acc = float(move.accuracy)

        # Reglas climáticas de Showdown para Thunder, Hurricane y Blizzard
        if move.id in ("thunder", "hurricane"):
            if weather == "Rain":
                return True
            if weather == "Sun":
                base_acc = 0.50
        elif move.id == "blizzard" and weather == "Snow":
            return True

        atk_ab = (actor.ability or "").lower()
        if atk_ab == "compound eyes":
            base_acc *= 1.3
        elif atk_ab == "hustle" and move.category == "physical":
            base_acc *= 0.8
        if (actor.item or "").lower() == "wide lens":
            base_acc *= 1.1

        stage_mult = get_accuracy_evasion_multiplier(actor.boosts.accuracy, defender.boosts.evasion)
        final_acc = base_acc * stage_mult
        return random.random() <= final_acc

    def _determine_num_hits(self, actor: PokemonState, move: MoveState) -> int:
        if not move.multi_hit:
            return 1
        min_h, max_h = move.multi_hit
        if min_h == max_h:
            return min_h
        if (actor.ability or "").lower() == "skill link":
            return max_h
        if (actor.item or "").lower() == "loaded dice":
            return random.randint(max(min_h, 4), max_h)
        if (min_h, max_h) == (2, 5):
            # Distribución oficial de Showdown: 35% 2 golpes, 35% 3 golpes, 15% 4 golpes, 15% 5 golpes
            return random.choices([2, 3, 4, 5], weights=[35, 35, 15, 15], k=1)[0]
        return random.randint(min_h, max_h)

    def _apply_on_ko_ability(
        self,
        side: str,
        actor: PokemonState,
        events: List[Dict[str, Any]],
    ) -> None:
        """Aplica habilidades que suben estadísticas cuando el usuario debilita a otro Pokémon."""
        ability = (actor.ability or "").lower()
        if ability in ("eelevate", "impulso anguila", "beast boost"):
            # Orden oficial de desempate Showdown: atk > def > spa > spd > spe
            stat_pairs = [
                ("atk", actor.stats.atk),
                ("def", actor.stats.def_),
                ("spa", actor.stats.spa),
                ("spd", actor.stats.spd),
                ("spe", actor.stats.spe),
            ]
            best_stat = max(stat_pairs, key=lambda pair: pair[1])[0]
            self._apply_stat_boosts(side, actor, {best_stat: 1}, events)
        elif ability in ("moxie", "chilling neigh"):
            self._apply_stat_boosts(side, actor, {"atk": 1}, events)
        elif ability in ("grim neigh", "soul-heart"):
            self._apply_stat_boosts(side, actor, {"spa": 1}, events)

    def _apply_stat_boosts(
        self,
        side: str,
        target: PokemonState,
        changes: Dict[str, int],
        events: List[Dict[str, Any]],
    ) -> None:
        # Habilidad Contrary invierte las subidas y bajadas de estadísticas
        effective_changes = dict(changes)
        if (target.ability or "").lower() == "contrary":
            effective_changes = {k: -v for k, v in effective_changes.items()}

        applied = target.boosts.apply_boosts(effective_changes)
        current_boosts = target.boosts.to_dict()
        for stat_key, delta in applied.items():
            stat_label = STAT_LABELS_ES.get(stat_key, stat_key.upper())
            if delta > 0:
                adverb = "drásticamente" if delta >= 2 else ""
                events.append({
                    "type": "BOOST",
                    "side": side,
                    "pokemon": target.species,
                    "stat": stat_key,
                    "stages": delta,
                    "boosts": dict(current_boosts),
                    "text": f"¡{stat_label} de {target.species} subió {adverb}!".replace("  ", " ").replace(" !", "!"),
                })
            elif delta < 0:
                adverb = "drásticamente" if delta <= -2 else ""
                events.append({
                    "type": "UNBOOST",
                    "side": side,
                    "pokemon": target.species,
                    "stat": stat_key,
                    "stages": delta,
                    "boosts": dict(current_boosts),
                    "text": f"¡{stat_label} de {target.species} bajó {adverb}!".replace("  ", " ").replace(" !", "!"),
                })
            else:
                req_delta = effective_changes.get(stat_key, 0)
                if req_delta != 0:
                    verb = "subir" if req_delta > 0 else "bajar"
                    events.append({
                        "type": "MESSAGE",
                        "side": side,
                        "pokemon": target.species,
                        "text": f"¡{stat_label} de {target.species} ya no puede {verb} más!",
                    })

    def _try_inflict_status(
        self,
        side: str,
        target: PokemonState,
        status_code: str,
        snapshot: BattleSnapshot,
        events: List[Dict[str, Any]],
        move_type: Optional[str] = None,
        is_powder: bool = False,
    ) -> bool:
        if target.status is not None or target.is_fainted or target.current_hp <= 0:
            return False

        st = status_code.upper()
        t_types = [t.capitalize() for t in target.types if t]
        ability = (target.ability or "").lower()

        # Inmunidad de tipo Grass o Overcoat/Safety Goggles a movimientos de polvo/esporas
        if is_powder and ("Grass" in t_types or ability == "overcoat" or (target.item or "").lower() == "safety goggles"):
            return False

        # Inmunidades por Terreno (Campo de Niebla bloquea cualquier estado; Campo Eléctrico bloquea Sueño)
        if snapshot.terrain == "Misty" and target.is_grounded():
            return False
        if snapshot.terrain == "Electric" and st == "SLP" and target.is_grounded():
            return False

        # Inmunidades elementales de Showdown
        if st == "BRN" and ("Fire" in t_types or ability == "water veil"):
            return False
        if st == "PAR":
            if "Electric" in t_types or ability == "limber":
                return False
            if move_type and move_type.capitalize() == "Electric" and "Ground" in t_types:
                return False
        if st in ("PSN", "TOX") and ("Poison" in t_types or "Steel" in t_types or ability == "immunity"):
            return False
        if st == "FRZ" and ("Ice" in t_types or snapshot.weather == "Sun" or ability == "magma armor"):
            return False
        if st == "SLP" and ability in ("insomnia", "vital spirit"):
            return False
        if ability in ("purifying salt", "comatose", "good as gold"):
            return False

        target.status = st
        if st == "TOX":
            target.status_counter = 1
        elif st == "SLP":
            target.sleep_turns = random.randint(1, 3)

        status_texts = {
            "BRN": f"¡{target.species} ha sufrido una quemadura!",
            "PAR": f"¡{target.species} ha quedado paralizado! ¡Quizá no se pueda mover!",
            "PSN": f"¡{target.species} ha sido envenenado!",
            "TOX": f"¡{target.species} ha sido gravemente envenenado!",
            "SLP": f"¡{target.species} se quedó dormido!",
            "FRZ": f"¡{target.species} se ha congelado!",
        }
        events.append({
            "type": "STATUS",
            "side": side,
            "pokemon": target.species,
            "status": st,
            "text": status_texts.get(st, f"¡{target.species} sufrió {st}!"),
        })
        self._check_status_berries(side, target, events)
        return True

    def _inflict_volatile(
        self,
        side: str,
        target: PokemonState,
        volatile: str,
        events: List[Dict[str, Any]],
        move_type: Optional[str] = None,
    ) -> bool:
        if target.is_fainted or target.current_hp <= 0:
            return False

        if volatile == "leech_seed":
            if "Grass" in target.types or "leech_seed" in target.volatiles:
                events.append({"type": "MESSAGE", "text": f"¡No afectó a {target.species}!"})
                return False
            target.volatiles["leech_seed"] = True
            events.append({"type": "VOLATILE", "side": side, "pokemon": target.species, "volatile": "leech_seed", "text": f"¡{target.species} fue infectado por Drenadoras!"})
            return True

        if volatile == "taunt":
            target.volatiles["taunt"] = 3
            events.append({"type": "VOLATILE", "side": side, "pokemon": target.species, "volatile": "taunt", "text": f"¡{target.species} cayó en la Mofa!"})
            return True

        if volatile == "confusion":
            if "confusion" in target.volatiles or (target.ability or "").lower() == "own tempo":
                return False
            target.volatiles["confusion"] = random.randint(2, 5)
            events.append({"type": "VOLATILE", "side": side, "pokemon": target.species, "volatile": "confusion", "text": f"¡{target.species} se ha confundido!"})
            self._check_status_berries(side, target, events)
            return True

        if volatile == "partially_trapped":
            if "partially_trapped" not in target.volatiles:
                target.volatiles["partially_trapped"] = random.randint(4, 5)
                events.append({"type": "VOLATILE", "side": side, "pokemon": target.species, "volatile": "partially_trapped", "text": f"¡{target.species} quedó atrapado en el vórtice!"})
                return True

        if volatile == "salt_cure":
            if "salt_cure" not in target.volatiles:
                target.volatiles["salt_cure"] = True
                events.append({"type": "VOLATILE", "side": side, "pokemon": target.species, "volatile": "salt_cure", "text": f"¡{target.species} ha quedado cubierto de sal (Salazón)!"})
                return True

        if volatile == "yawn":
            if target.status is None and "yawn" not in target.volatiles:
                target.volatiles["yawn"] = 2
                events.append({"type": "VOLATILE", "side": side, "pokemon": target.species, "volatile": "yawn", "text": f"¡{target.species} empezó a adormecerse por el Bostezo!"})
                return True
            events.append({"type": "MESSAGE", "text": "¡Pero falló!"})
            return False

        if volatile == "encore":
            last_m = target.volatiles.get("last_move_used")
            if last_m and last_m != "struggle" and "encore_move" not in target.volatiles:
                target.volatiles["encore_move"] = last_m
                target.volatiles["encore_turns"] = 3
                events.append({"type": "VOLATILE", "side": side, "pokemon": target.species, "volatile": "encore", "text": f"¡{target.species} ha quedado encerrado por Otra Vez!"})
                return True
            events.append({"type": "MESSAGE", "text": "¡Pero falló!"})
            return False

        return False

    def _check_hp_berries(
        self,
        side: str,
        pokemon: PokemonState,
        events: List[Dict[str, Any]],
    ) -> None:
        """Comprueba bayas curativas (Sitrus Berry / Oran Berry) al bajar al 50% de PS o menos."""
        if pokemon.is_fainted or pokemon.current_hp <= 0:
            return
        item_low = (pokemon.item or "").lower()
        if pokemon.current_hp * 2 <= pokemon.max_hp:
            if item_low == "sitrus berry":
                heal = max(1, math.floor(pokemon.max_hp / 4.0))
                pokemon.current_hp = min(pokemon.max_hp, pokemon.current_hp + heal)
                pokemon.item = None
                events.append({
                    "type": "HEAL", "side": side, "pokemon": pokemon.species, "heal_amount": heal,
                    "remaining_hp": pokemon.current_hp, "max_hp": pokemon.max_hp,
                    "hp_percent": round(pokemon.hp_percent, 3),
                    "text": f"¡{pokemon.species} comió su Baya Zidra y recuperó {heal} PS!",
                })
            elif item_low == "oran berry":
                heal = 10
                pokemon.current_hp = min(pokemon.max_hp, pokemon.current_hp + heal)
                pokemon.item = None
                events.append({
                    "type": "HEAL", "side": side, "pokemon": pokemon.species, "heal_amount": heal,
                    "remaining_hp": pokemon.current_hp, "max_hp": pokemon.max_hp,
                    "hp_percent": round(pokemon.hp_percent, 3),
                    "text": f"¡{pokemon.species} comió su Baya Aranja y recuperó {heal} PS!",
                })

        # Bayas de 25% HP (o 50% con Gluttony): curación 1/3 (Figy/Wiki/Mago/Aguav/Iapapa) y boosts (Liechi/Ganlon/Salac/Petaya/Apicot)
        pinch_mult = 2 if (pokemon.ability or "").lower() == "gluttony" else 4
        if pokemon.current_hp * pinch_mult <= pokemon.max_hp:
            if item_low in ("figy berry", "wiki berry", "mago berry", "aguav berry", "iapapa berry"):
                heal = max(1, math.floor(pokemon.max_hp / 3.0))
                berry_name = pokemon.item
                pokemon.current_hp = min(pokemon.max_hp, pokemon.current_hp + heal)
                pokemon.item = None
                events.append({
                    "type": "HEAL", "side": side, "pokemon": pokemon.species, "heal_amount": heal,
                    "remaining_hp": pokemon.current_hp, "max_hp": pokemon.max_hp,
                    "hp_percent": round(pokemon.hp_percent, 3),
                    "text": f"¡{pokemon.species} comió su {berry_name} y recuperó {heal} PS!",
                })
            else:
                pinch_boosts = {
                    "liechi berry": {"atk": 1},
                    "ganlon berry": {"def": 1},
                    "salac berry": {"spe": 1},
                    "petaya berry": {"spa": 1},
                    "apicot berry": {"spd": 1},
                }
                if item_low in pinch_boosts:
                    berry_name = pokemon.item
                    pokemon.item = None
                    events.append({
                        "type": "ITEM", "side": side, "pokemon": pokemon.species,
                        "text": f"¡{pokemon.species} comió su {berry_name}!",
                    })
                    self._apply_stat_boosts(side, pokemon, pinch_boosts[item_low], events)

    def _check_status_berries(
        self,
        side: str,
        pokemon: PokemonState,
        events: List[Dict[str, Any]],
    ) -> None:
        """Comprueba bayas curativas de estado (Lum, Chesto, Pecha, Rawst, Cheri, Aspear, Persim)."""
        if pokemon.is_fainted or pokemon.current_hp <= 0:
            return
        item_low = (pokemon.item or "").lower()
        if not item_low:
            return

        if item_low == "lum berry" and (pokemon.status is not None or "confusion" in pokemon.volatiles):
            cured_st = pokemon.status or "confusion"
            pokemon.status = None
            pokemon.status_counter = 0
            pokemon.sleep_turns = 0
            pokemon.volatiles.pop("confusion", None)
            pokemon.item = None
            events.append({
                "type": "STATUS_CURE", "side": side, "pokemon": pokemon.species, "status": cured_st,
                "text": f"¡La Baya Ziuela curó los problemas de estado de {pokemon.species}!",
            })
            return

        berry_status_map = {
            "chesto berry": ("SLP", "Baya Atania"),
            "pecha berry": ("PSN", "Baya Meloc"),
            "rawst berry": ("BRN", "Baya Safre"),
            "cheri berry": ("PAR", "Baya Zreza"),
            "aspear berry": ("FRZ", "Baya Perasi"),
        }
        if item_low in berry_status_map:
            req_st, b_es = berry_status_map[item_low]
            matches = (pokemon.status == req_st) or (req_st == "PSN" and pokemon.status == "TOX")
            if matches:
                old_st = pokemon.status
                pokemon.status = None
                pokemon.status_counter = 0
                pokemon.sleep_turns = 0
                pokemon.item = None
                events.append({
                    "type": "STATUS_CURE", "side": side, "pokemon": pokemon.species, "status": old_st,
                    "text": f"¡La {b_es} curó el estado de {pokemon.species}!",
                })
        elif item_low == "persim berry" and "confusion" in pokemon.volatiles:
            pokemon.volatiles.pop("confusion", None)
            pokemon.item = None
            events.append({
                "type": "MESSAGE", "side": side, "pokemon": pokemon.species,
                "text": f"¡La Baya Caquic quitó la confusión a {pokemon.species}!",
            })

    def _resolve_secondary_effects(
        self,
        atk_side: str,
        actor: PokemonState,
        def_side: str,
        defender: PokemonState,
        secondary: Dict[str, Any],
        hit_substitute: bool,
        snapshot: BattleSnapshot,
        events: List[Dict[str, Any]],
    ) -> None:
        chance = float(secondary.get("chance", 1.0))
        if (actor.ability or "").lower() == "serene grace":
            chance = min(1.0, chance * 2.0)

        # Habilidad Sheer Force anula efectos secundarios a cambio de potencia
        if (actor.ability or "").lower() == "sheer force":
            return

        if random.random() > chance:
            return

        # Self boosts del efecto secundario (ej. Meteor Mash +1 Atk, Fiery Dance +1 SpA) ocurren aunque golpee un sustituto
        if secondary.get("self_boosts") and not actor.is_fainted:
            self._apply_stat_boosts(atk_side, actor, secondary["self_boosts"], events)

        # El resto de efectos secundarios sobre el defensor son bloqueados por Sustituto o Shield Dust / Covert Cloak
        if hit_substitute:
            return
        if (defender.ability or "").lower() == "shield dust" or (defender.item or "").lower() == "covert cloak":
            return

        if secondary.get("status"):
            self._try_inflict_status(def_side, defender, secondary["status"], snapshot, events)

        if secondary.get("volatile_status"):
            self._inflict_volatile(def_side, defender, secondary["volatile_status"], events)

        if secondary.get("flinch"):
            defender.volatiles["flinch"] = True

        if secondary.get("boosts"):
            self._apply_stat_boosts(def_side, defender, secondary["boosts"], events)

    def _apply_contact_punishment(
        self,
        atk_side: str,
        actor: PokemonState,
        def_side: str,
        defender: PokemonState,
        snapshot: BattleSnapshot,
        events: List[Dict[str, Any]],
    ) -> None:
        if (actor.item or "").lower() == "protective pads":
            return

        def_item = (defender.item or "").lower()
        def_ab = (defender.ability or "").lower()

        if def_item == "rocky helmet" and (actor.ability or "").lower() != "magic guard":
            rh_dmg = max(1, math.floor(actor.max_hp / 6.0))
            actor.current_hp = max(0, actor.current_hp - rh_dmg)
            events.append({
                "type": "DAMAGE",
                "side": atk_side,
                "pokemon": actor.species,
                "damage": rh_dmg,
                "remaining_hp": actor.current_hp,
                "max_hp": actor.max_hp,
                "hp_percent": round(actor.hp_percent, 3),
                "text": f"¡{actor.species} se hirió con el Casco Dentado de {defender.species} (-{rh_dmg} PS)!",
            })
            self._check_and_emit_faint(atk_side, actor, events)

        if def_ab in ("rough skin", "iron barbs") and not actor.is_fainted and (actor.ability or "").lower() != "magic guard":
            ab_dmg = max(1, math.floor(actor.max_hp / 8.0))
            actor.current_hp = max(0, actor.current_hp - ab_dmg)
            events.append({
                "type": "DAMAGE",
                "side": atk_side,
                "pokemon": actor.species,
                "damage": ab_dmg,
                "remaining_hp": actor.current_hp,
                "max_hp": actor.max_hp,
                "hp_percent": round(actor.hp_percent, 3),
                "text": f"¡La habilidad de {defender.species} hirió a {actor.species} al contacto (-{ab_dmg} PS)!",
            })
            self._check_and_emit_faint(atk_side, actor, events)

        # Static (30% PAR), Flame Body (30% BRN), Poison Point (30% PSN)
        if not actor.is_fainted and actor.current_hp > 0:
            if def_ab == "static" and random.random() < 0.30:
                self._try_inflict_status(atk_side, actor, "PAR", snapshot, events)
            elif def_ab == "flame body" and random.random() < 0.30:
                self._try_inflict_status(atk_side, actor, "BRN", snapshot, events)
            elif def_ab == "poison point" and random.random() < 0.30:
                self._try_inflict_status(atk_side, actor, "PSN", snapshot, events)

    def _force_random_switch(
        self,
        target_side: str,
        snapshot: BattleSnapshot,
        events: List[Dict[str, Any]],
    ) -> None:
        bench = snapshot.player_bench if target_side == "player" else snapshot.ai_bench
        alive_bench = [p for p in bench if not p.is_fainted and p.current_hp > 0]
        if not alive_bench:
            return
        chosen = random.choice(alive_bench)
        self._handle_switch(target_side, chosen.id, snapshot, events)

    def _auto_pivot_switch(
        self,
        side: str,
        snapshot: BattleSnapshot,
        events: List[Dict[str, Any]],
    ) -> None:
        bench = snapshot.player_bench if side == "player" else snapshot.ai_bench
        alive_bench = [p for p in bench if not p.is_fainted and p.current_hp > 0]
        if not alive_bench:
            return
        chosen = alive_bench[0]
        self._handle_switch(side, chosen.id, snapshot, events)

    def _get_speed_ordered_actives(self, snapshot: BattleSnapshot) -> List[Tuple[str, Optional[PokemonState]]]:
        p = snapshot.player_active
        ai = snapshot.ai_active
        p_spd = get_effective_speed(p, snapshot.player_side, snapshot.weather) if p else 0
        ai_spd = get_effective_speed(ai, snapshot.ai_side, snapshot.weather) if ai else 0

        if snapshot.trick_room_turns > 0:
            if p_spd <= ai_spd:
                return [("player", p), ("ai", ai)]
            return [("ai", ai), ("player", p)]

        if p_spd >= ai_spd:
            return [("player", p), ("ai", ai)]
        return [("ai", ai), ("player", p)]

    def _check_and_emit_faint(
        self,
        side: str,
        pokemon: PokemonState,
        events: List[Dict[str, Any]],
    ) -> bool:
        if pokemon.current_hp <= 0 and not pokemon.is_fainted:
            pokemon.current_hp = 0
            pokemon.is_fainted = True
            events.append({
                "type": "FAINT",
                "side": side,
                "pokemon": pokemon.species,
                "text": f"¡{pokemon.species} se ha debilitado!",
            })
            return True
        return pokemon.is_fainted

    def _check_battle_status(self, snapshot: BattleSnapshot) -> str:
        ai_alive = [p for p in ([snapshot.ai_active] + snapshot.ai_bench) if p and not p.is_fainted and p.current_hp > 0]
        player_alive = [p for p in ([snapshot.player_active] + snapshot.player_bench) if p and not p.is_fainted and p.current_hp > 0]

        # En Showdown, si ambos equipos caen en el mismo turno por un ataque suicida (Explosion/Final Gambit), pierde quien lo usó
        if not ai_alive and not player_alive:
            if self._last_self_faint_side == "player":
                return "lost"
            return "won"

        if not ai_alive:
            return "won"

        if not player_alive:
            return "lost"

        p_fainted = bool(snapshot.player_active and snapshot.player_active.is_fainted)
        ai_fainted = bool(snapshot.ai_active and snapshot.ai_active.is_fainted)
        if p_fainted and ai_fainted:
            return "waiting_both_switches"

        if p_fainted:
            return "waiting_player_switch"

        if ai_fainted:
            return "waiting_ai_switch"

        return "in_progress"

    def _resolve_effective_move(self, pokemon: PokemonState, move_id_or_name: str) -> Optional[MoveState]:
        """
        Resuelve el movimiento efectivo respetando bloqueos de Showdown:
        1) Movimiento en carga de 2 turnos (Fly, Dig, Solar Beam, etc.)
        2) Movimiento de furia (Outrage, Thrash, Petal Dance)
        3) Encore (Otra Vez)
        4) Bloqueo de objeto Choice (Band / Specs / Scarf)
        5) Si no quedan movimientos con PP disponible, devuelve None (se ejecuta Struggle)
        """
        forced_id = (
            pokemon.volatiles.get("charging_move")
            or pokemon.volatiles.get("rampage_move")
            or pokemon.volatiles.get("encore_move")
            or (
                pokemon.volatiles.get("choice_lock")
                if (pokemon.item or "").lower() in ("choice band", "choice specs", "choice scarf")
                else None
            )
        )
        if forced_id:
            m = self._find_move(pokemon, str(forced_id))
            if m and (m.pp > 0 or pokemon.volatiles.get("charging_move") or pokemon.volatiles.get("rampage_move")):
                return m

        chosen = self._find_move(pokemon, move_id_or_name)
        if chosen and chosen.pp > 0:
            return chosen

        # Si el movimiento elegido se quedó sin PP, buscar si queda alguno con PP; si ninguno tiene PP -> Struggle (None)
        if chosen and chosen.pp <= 0:
            usable = [m for m in pokemon.moves if m.pp > 0]
            if not usable:
                return None
            return chosen
        return chosen

    def _find_move(self, pokemon: PokemonState, move_id_or_name: str) -> Optional[MoveState]:
        clean = move_id_or_name.strip().lower()
        for m in pokemon.moves:
            if m.id.lower() == clean or m.name.lower() == clean:
                return m
        return pokemon.moves[0] if pokemon.moves else None
