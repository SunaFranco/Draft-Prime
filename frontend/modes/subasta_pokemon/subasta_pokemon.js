/**
 * frontend/modes/subasta_pokemon/subasta_pokemon.js — UI Controller para Subasta Pokémon
 */

import { BaseGameModeUI } from "../base_mode.js";
import { showScreen, logEvent } from "../../js/core/ui.js";
import { getMoveTextEs, getAbilityTextEs, getItemTextEs } from "../../js/showdown_text_es.js";
import { openPveTeamBuilderModal, openPvpTeamBuilderModal } from "./subasta_pve_team_builder.js";
import { PvpBattleOverlayController } from "./subasta_pvp_battle_overlay.js";
import {
  renderOrderDraftModal,
  renderOrderHudBanner,
  renderLujuriaFusionChoiceModal,
  attachOrderUiListeners,
} from "./subasta_orders_ui.js";
import {
  renderGlobalQuestsHud,
  renderGlobalQuestsModal,
  attachGlobalQuestsListeners,
  showGlobalQuestCompletionFeedback,
} from "./subasta_quests_ui.js";
import {
  renderConfigForm,
  readConfigForm,
  renderAuctionView,
  renderTurnEventsView,
  renderExportView,
  renderAdminAndStandingsView,
  renderMyPokemonInventory,
  renderFarmingView,
  POKEMON_CARD_COLORS,
  formatMoneyCompact,
  NATURE_EFFECTS,
  formatNature,
  getTmMoveName,
  checkTmCompatibility,
  buildItemSpriteUrl,
  buildPokemonSpriteMarkup,
  showBoxOddsModal,
} from "./subasta_ui_components.js";

const ROULETTE_ITEMS = [
  "Leftovers", "Life Orb", "Choice Band", "Choice Specs", "Choice Scarf",
  "Focus Sash", "Assault Vest", "Heavy-Duty Boots", "Eviolite", "Rocky Helmet",
  "Capsula Habilidad", "MT Earthquake", "MT Ice Beam", "MT Flamethrower",
  "MT Thunderbolt", "MT Psychic", "MT Shadow Ball", "MT Protect",
  "MT Substitute", "MT Swords Dance", "MT Calm Mind",
];

function rouletteItemName(item) {
  if (typeof item === "object" && item !== null) {
    const raw = item.name || item.display || "";
    const translated = getItemTextEs(raw);
    return translated.es !== raw ? translated.es : raw;
  }
  const raw = String(item || "");
  if (!raw) return "";
  return getItemTextEs(raw).es || raw;
}

function rouletteItemImage(item) {
  if (typeof item === "object" && item !== null && item.image) {
    return item.image;
  }
  const rawName = typeof item === "object" && item !== null ? item.name : item;
  return buildItemSpriteUrl(rawName);
}

function buildRouletteItems(count) {
  return Array.from({ length: count }, () => ROULETTE_ITEMS[Math.floor(Math.random() * ROULETTE_ITEMS.length)]);
}

function wait(milliseconds) {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

const ROULETTE_SPIN_DURATION_MS = 3000;
const ROULETTE_RESULT_PAUSE_MS = 800;

async function playMysteryBoxRoulette(boxData, onComplete, onReroll = null) {
  const overlay = document.createElement("div");
  overlay.className = "event-roulette-overlay";
  const canReroll = Boolean(boxData.can_reroll && typeof onReroll === "function");
  overlay.innerHTML = `
    <div class="event-roulette-modal">
      <div class="event-roulette-kicker">🎁 ${boxData.store_title || "TIENDA DEL PRIMER AÑO"}${boxData.free_spin ? " · 🍔 ¡TIRADA GRATIS!" : ""}</div>
      <h2>${boxData.box_name || "Caja Misteriosa"}</h2>
      <div class="event-roulette-stage">
        <div class="event-roulette-pointer">▼</div>
        <div class="event-roulette-window"><div class="event-roulette-strip"></div></div>
      </div>
      <p class="event-roulette-status">La suerte está girando...</p>
      <div class="event-roulette-actions" style="margin-top: 1.25rem; display: none; gap: 0.75rem; justify-content: center; flex-wrap: wrap;">
        <button type="button" class="btn btn-primary btn-large btn-roulette-close">¡Genial!</button>
        ${canReroll ? `<button type="button" class="btn btn-warning btn-large btn-roulette-reroll">🍔 Re-roll Glotón (Gratis)</button>` : ""}
      </div>
    </div>
  `;
  document.body.appendChild(overlay);

  const strip = overlay.querySelector(".event-roulette-strip");
  const rouletteWindow = overlay.querySelector(".event-roulette-window");
  const status = overlay.querySelector(".event-roulette-status");
  const actionsEl = overlay.querySelector(".event-roulette-actions");
  const closeBtn = overlay.querySelector(".btn-roulette-close");

  const pool = Array.isArray(boxData.pool) && boxData.pool.length > 0 ? boxData.pool : ROULETTE_ITEMS;
  const reward = boxData.reward || { name: "Recompensa", display: "Recompensa" };

  const targetIndex = 22 + Math.floor(Math.random() * 5);
  const options = [
    ...Array.from({ length: targetIndex }, () => pool[Math.floor(Math.random() * pool.length)]),
    reward,
    ...Array.from({ length: 6 }, () => pool[Math.floor(Math.random() * pool.length)]),
  ];

  strip.innerHTML = options.map((item, idx) => `
    <div class="event-roulette-slot" data-slot-index="${idx}">
      <img src="${rouletteItemImage(item)}" alt="" onerror="this.style.display='none'" />
      <span>${rouletteItemName(item)}</span>
    </div>
  `).join("");

  strip.classList.remove("event-roulette-strip--spinning");
  strip.style.transition = "none";
  strip.style.transform = "translateX(0)";
  void strip.offsetWidth;

  const targetOffset = targetIndex * 125 - (rouletteWindow.clientWidth / 2 - 62.5);
  strip.style.transition = `transform ${ROULETTE_SPIN_DURATION_MS}ms cubic-bezier(0.12, 0.7, 0.18, 1)`;
  strip.style.transform = `translateX(-${targetOffset}px)`;

  await wait(ROULETTE_SPIN_DURATION_MS);

  const winningSlot = strip.querySelector(`[data-slot-index="${targetIndex}"]`);
  if (winningSlot) {
    winningSlot.classList.add("is-winner");
    if (reward.is_negative) {
      winningSlot.style.borderColor = "#ef4444";
      winningSlot.style.boxShadow = "0 0 18px rgba(239, 68, 68, 0.55)";
    }
  }

  const resultColor = reward.is_negative ? "#ef4444" : "var(--accent-gold)";
  const resultPrefix = reward.is_negative ? "Resultado: " : "Has obtenido: ";
  const translatedRewardLabel = (reward.display && reward.display !== reward.name)
    ? reward.display
    : rouletteItemName(reward);
  status.innerHTML = `<span style="color: ${resultColor}; font-size: 1.1rem; font-weight: bold;">${resultPrefix}${translatedRewardLabel}</span>`;
  if (reward.is_negative && closeBtn) {
    closeBtn.textContent = "Aceptar";
  }
  actionsEl.style.display = "flex";

  const closeOverlay = () => {
    overlay.remove();
    if (onComplete) onComplete();
  };

  closeBtn.addEventListener("click", closeOverlay);
  const rerollBtn = overlay.querySelector(".btn-roulette-reroll");
  if (rerollBtn && typeof onReroll === "function") {
    rerollBtn.addEventListener("click", () => {
      rerollBtn.disabled = true;
      overlay.remove();
      onReroll();
    });
  }
  overlay.addEventListener("click", (e) => {
    if (e.target === overlay) closeOverlay();
  });
}

async function playEventRoulette(event, onComplete) {
  const rewards = event.granted_items?.length ? event.granted_items : [event.granted_item];
  const overlay = document.createElement("div");
  overlay.className = "event-roulette-overlay";
  overlay.innerHTML = `
    <div class="event-roulette-modal">
      <div class="event-roulette-kicker">RECOMPENSA DEL EVENTO</div>
      <h2>${event.title || "Ruleta de objetos"}</h2>
      <div class="event-roulette-stage">
        <div class="event-roulette-pointer">▼</div>
        <div class="event-roulette-window"><div class="event-roulette-strip"></div></div>
      </div>
      <p class="event-roulette-status">La suerte está girando...</p>
    </div>
  `;
  document.body.appendChild(overlay);
  const strip = overlay.querySelector(".event-roulette-strip");
  const rouletteWindow = overlay.querySelector(".event-roulette-window");
  const status = overlay.querySelector(".event-roulette-status");

  const pool = Array.isArray(event.roulette_pool) && event.roulette_pool.length > 0
    ? event.roulette_pool
    : ROULETTE_ITEMS;
  const buildItems = (count) => Array.from({ length: count }, () => pool[Math.floor(Math.random() * pool.length)]);

  for (let index = 0; index < rewards.length; index += 1) {
    const reward = rewards[index];
    const targetIndex = 18 + Math.floor(Math.random() * 5);
    const options = [
      ...buildItems(targetIndex),
      reward,
      ...buildItems(6),
    ];
    strip.innerHTML = options.map((item) => `
      <div class="event-roulette-slot">
        <img src="${rouletteItemImage(item)}" alt="" onerror="this.style.display='none'" />
        <span>${rouletteItemName(item)}</span>
      </div>
    `).join("");
    strip.classList.remove("event-roulette-strip--spinning");
    strip.style.transition = "none";
    strip.style.transform = "translateX(0)";
    void strip.offsetWidth;
    const targetOffset = targetIndex * 125 - (rouletteWindow.clientWidth / 2 - 62.5);
    strip.style.transition = `transform ${ROULETTE_SPIN_DURATION_MS}ms cubic-bezier(0.12, 0.7, 0.18, 1)`;
    strip.style.transform = `translateX(-${targetOffset}px)`;
    await wait(ROULETTE_SPIN_DURATION_MS);
    status.textContent = rewards.length > 1 ? `Premio ${index + 1} de ${rewards.length}: ${rouletteItemName(reward)}` : `Has obtenido: ${rouletteItemName(reward)}`;
    await wait(ROULETTE_RESULT_PAUSE_MS);
  }

  overlay.remove();
  onComplete();
}

async function playTrafficAnimation(finalAmount, onComplete) {
  const overlay = document.createElement("div");
  overlay.className = "event-roulette-overlay";
  overlay.innerHTML = `
    <div class="event-roulette-modal">
      <div class="event-roulette-kicker">🕶️ TRÁFICO POKÉMON</div>
      <h2>💰 Vendiendo Pokémon...</h2>
      <div class="traffic-counter" style="font-size: 2.5rem; font-weight: bold; color: #f59e0b; margin: 1.5rem 0; text-align: center;">
        $0K
      </div>
      <p class="event-roulette-status">Negociando el precio...</p>
    </div>
  `;
  document.body.appendChild(overlay);

  const counter = overlay.querySelector(".traffic-counter");
  const status = overlay.querySelector(".event-roulette-status");

  const step = 5000;
  const maxAmount = 125000;

  if (finalAmount === 0) {
    await wait(1800);
    counter.style.color = "#ef4444";
    status.innerHTML = `<span style="color: #ef4444; font-size: 1.1rem; font-weight: bold;">¡Te estafaron! No recibiste nada y perdiste tu Pokémon...</span>`;
  } else {
    // Animación notablemente más lenta para generar suspenso
    for (let current = step; current <= finalAmount; current += step) {
      counter.textContent = `$${formatMoneyCompact(current)}`;
      const progress = current / maxAmount;
      // Empieza en 350ms y se va ralentizando hasta ~950ms conforme sube el valor
      const delay = 350 + progress * 600;
      await wait(delay);
    }
    counter.textContent = `$${formatMoneyCompact(finalAmount)}`;
    counter.style.color = "#22c55e";
    status.innerHTML = `<span style="color: #22c55e; font-size: 1.1rem; font-weight: bold;">¡Vendido por $${formatMoneyCompact(finalAmount)}!</span>`;
  }

  await wait(3000);
  overlay.remove();
  onComplete();
}

async function playCoinflipAnimation(event, onAccept) {
  const won = event.coinflip_won === true;
  const amount = formatMoneyCompact(event.coinflip_amount || 0);
  const overlay = document.createElement("div");
  overlay.className = "event-roulette-overlay coinflip-overlay";
  overlay.innerHTML = `
    <div class="event-roulette-modal coinflip-modal">
      <div class="event-roulette-kicker">COINFLIP</div>
      <h2>¡La moneda está en el aire!</h2>
      <div class="subasta-coin-scene" aria-live="polite">
        <div class="subasta-coin-3d">
          <div class="subasta-coin-face subasta-coin-face--front">
            <strong>CARA</strong>
            <span>×2</span>
          </div>
          <div class="subasta-coin-face subasta-coin-face--back">
            <strong>CRUZ</strong>
            <span>0</span>
          </div>
        </div>
      </div>
      <p class="event-roulette-status">Apostaste $${amount}</p>
    </div>
  `;
  document.body.appendChild(overlay);

  const coinEl = overlay.querySelector(".subasta-coin-3d");
  // Forzar reflow y girar en 3D hasta CARA (múltiplo par de 360) si ganó, o CRUZ (+180) si perdió
  if (coinEl) {
    coinEl.getBoundingClientRect();
    const finalDeg = won ? 1440 : 1620;
    coinEl.style.transform = `rotateY(${finalDeg}deg)`;
  }

  await wait(1400);

  const modal = overlay.querySelector(".coinflip-modal");
  modal.classList.add(won ? "coinflip-modal--won" : "coinflip-modal--lost");
  modal.querySelector("h2").textContent = won ? "¡Ganaste!" : "No hubo suerte";
  modal.querySelector(".event-roulette-status").textContent = won
    ? `Ganaste $${amount}`
    : `Perdiste $${amount}`;
  const acceptButton = document.createElement("button");
  acceptButton.className = "btn btn-primary btn-large";
  acceptButton.textContent = "Continuar";
  acceptButton.addEventListener("click", () => {
    acceptButton.disabled = true;
    overlay.remove();
    onAccept();
  });
  modal.appendChild(acceptButton);
}

export class SubastaPokemonModeUI extends BaseGameModeUI {
  constructor() {
    super("subasta_pokemon", "Subasta (Pokemon)");
    this.latestState = null;
    this._lockedShowdownText = null;
    this._lockedShowdownStage = null;
    this._selectedPvpIndices = null;
    this._pvpOverlay = new PvpBattleOverlayController();
    this._isRouletteSpinning = false;
    this._lastCoinflipAnimationKey = null;
    this._activePokemonBoxId = null;
    this._selectedPokemonIndex = null;
    this._pokemonColorStorageKey = null;
    this._pokemonCardColors = {};
    this._pokemonMoveUiStates = {};
    this._lastFusionResult = null;
    this._lastFusionFailureMessage = null;
    this._animTracker = {
      lotKey: null,
      revealedLotKey: null,
      dittoRevealedLotKey: null,
      statsLotKey: null,
      soldLotKey: null,
      bidAmount: null,
      bidder: null,
      hints: {},
      playerMoney: null,
    };
    this._seenQuestCompletionIds = new Set();
  }

  renderConfigFields(containerEl, data, isHost) {
    const cubeSelect = document.getElementById("cube-select");
    const packCount = document.getElementById("pack-count");
    const cardsPerPack = document.getElementById("cards-per-pack");

    [cubeSelect, packCount, cardsPerPack].forEach((el) => {
      if (el) {
        el.style.display = "none";
        const label = document.querySelector(`label[for="${el.id}"]`);
        if (label) label.style.display = "none";
      }
    });

    const fieldsContainer = document.getElementById("mode-config-fields") || containerEl;
    renderConfigForm(fieldsContainer, data, isHost);
  }

  readConfigFields(containerEl) {
    const fieldsContainer = document.getElementById("mode-config-fields") || containerEl;
    return readConfigForm(fieldsContainer);
  }

  handleEvent(event, data, context) {
    if (event === "pvp_battle_update") {
      this._pvpOverlay.handleServerUpdate(data, context.sessionClient);
      return true;
    }
    if (event === "subasta_fusion_preview") {
      const container = document.getElementById("fusion-preview-results");
      if (container) {
        const entries = Array.isArray(data.pokemon) ? data.pokemon : [];
        const futureEntries = Array.isArray(data.future_pokemon) ? data.future_pokemon : [];
        const currentYear = Number(data.current_year || 0);
        const showYearTag = currentYear === 1 || currentYear === 2;
        container.replaceChildren();
        const combinations = document.createElement("p");
        combinations.textContent = entries.length
          ? `Combinaciones disponibles: ${(data.combinations || []).map((entry) => entry.types.join(" / ")).join(", ")}`
          : data.message || "No hay combinaciones disponibles para estos Pokémon.";
        container.appendChild(combinations);
        const fusionButton = document.getElementById("btn-fuse-pokemon");
        if (fusionButton) {
          fusionButton.dataset.hasCombinations = String(entries.length > 0);
          fusionButton.disabled = !entries.length || fusionButton.dataset.hasSplicers !== "true";
        }
        if (entries.length || futureEntries.length) {
          const list = document.createElement("ul");
          entries.forEach((entry) => {
            const row = document.createElement("li");
            const yearLabel = showYearTag && entry.tier !== "legendary" && entry.year
              ? ` (${entry.year})`
              : "";
            const legLabel = entry.tier === "legendary" ? " (legendario)" : "";
            row.textContent = `${entry.name}${yearLabel} — ${((entry.probability || 0) * 100).toFixed(2)}%${legLabel}`;
            list.appendChild(row);
          });
          if (data.failure_chance && data.failure_chance > 0) {
            const failRow = document.createElement("li");
            failRow.style.color = "#ef4444";
            failRow.textContent = `Fallo (se pierden ambos Pokémon) — ${(data.failure_chance * 100).toFixed(2)}%`;
            list.appendChild(failRow);
          }
          if (showYearTag && futureEntries.length) {
            futureEntries.forEach((entry) => {
              const futureRow = document.createElement("li");
              futureRow.style.opacity = "0.65";
              futureRow.textContent = `${entry.name} (${entry.year})`;
              list.appendChild(futureRow);
            });
          }
          container.appendChild(list);
        }
      }
      return true;
    }
    if (event === "subasta_lujuria_fusion_choices") {
      document.querySelectorAll(".inventory-modal-overlay.is-open").forEach((el) => {
        el.classList.remove("is-open");
        el.setAttribute("aria-hidden", "true");
      });
      document.body.style.overflow = "";
      return true;
    }
    if (event === "subasta_fusion_result") {
      const names = (data.sacrificed || []).join(" y ");
      const fusionOpen = Boolean(document.querySelector('.inventory-modal-overlay[data-modal="fusion-menu"].is-open'));
      if (!fusionOpen) {
        this._openFusionModalOnNextRender = true;
      }
      if (data.failed || !data.pokemon) {
        this._lastFusionResult = null;
        this._lastFusionFailureMessage = data.message || "algo fallo y los dos pokemon fallecieron";
        this.renderFusionFailure(this._lastFusionFailureMessage);
      } else {
        this._lastFusionFailureMessage = null;
        this._lastFusionResult = data.pokemon;
        this.renderFusionResult(data.pokemon, `¡Fusión completada! ${names} se fusionaron.`);
      }
      return true;
    }
    if (event === "subasta_recycle_result") {
      this._lastRecycleResult = data;
      logEvent(`♻️ Reciclador (${data.recipe_label || "Mezcla"}): obtuviste ${data.reward_item}.`);
      if (data.genesect_drive_found) {
        logEvent(`🧬 ¡Hallazgo secreto en el Reciclador! Rescataste un módulo perdido: ${data.genesect_drive_found}.`);
      }
      return true;
    }
    if (event === "subasta_mystery_box_result") {
      playMysteryBoxRoulette(
        data,
        () => {
          this._isRouletteSpinning = false;
        },
        data.can_reroll
          ? () => {
              this._isRouletteSpinning = true;
              context.sessionClient.send({ action: "subasta_reroll_roulette" });
            }
          : null
      );
      return true;
    }
    if (event === "error") {
      this._isRouletteSpinning = false;
    }
    if (event === "player_joined" || event === "player_left") {
      if (this.latestState && Array.isArray(data.players)) {
        this.latestState.connected_players = (data.players || [])
          .filter((player) => player.connected)
          .map((player) => player.username);
      }
      if (this.latestState) {
        this.renderCurrentStageView(this.latestState, context.sessionClient, context.isHost);
      }
      return false;
    }

    if (event === "subasta_state_update" || (event === "session_state" && data.draft_state)) {
      const state = event === "subasta_state_update" ? data : data.draft_state;
      if (!state || Object.keys(state).length === 0) return false;

      if (event === "session_state") {
        state.connected_players = (data.players || [])
          .filter((player) => player.connected)
          .map((player) => player.username);
      }
      this.latestState = state;
      this.renderCurrentStageView(state, context.sessionClient, context.isHost);
      return true;
    }
    return false;
  }

  renderFusionResult(pokemon, message = "") {
    const resultSlot = document.getElementById("fusion-result-slot");
    const resultArt = document.getElementById("fusion-result-art");
    const resultName = document.getElementById("fusion-result-name");
    const resultMessage = document.getElementById("fusion-result-message");
    if (!resultSlot || !resultArt || !resultName || !pokemon) return;

    const diagram = resultSlot.closest(".fusion-diagram");
    if (diagram) {
      diagram.classList.remove("is-fusing");
      void diagram.offsetWidth;
      diagram.classList.add("is-fusing");
      window.setTimeout(() => diagram.classList.remove("is-fusing"), 520);
    }

    resultSlot.classList.remove("has-failed", "is-fusion-burst");
    void resultSlot.offsetWidth;
    resultSlot.classList.add("has-pokemon", "is-fusion-burst");
    resultArt.innerHTML = buildPokemonSpriteMarkup(pokemon);
    resultName.textContent = pokemon.name || "Pokémon fusionado";
    if (resultMessage) {
      resultMessage.textContent = message || "Resultado de la fusión.";
      resultMessage.style.color = "";
    }
    window.setTimeout(() => resultSlot.classList.remove("is-fusion-burst"), 620);
  }

  renderFusionFailure(message = "algo fallo y los dos pokemon fallecieron") {
    const resultSlot = document.getElementById("fusion-result-slot");
    const resultArt = document.getElementById("fusion-result-art");
    const resultName = document.getElementById("fusion-result-name");
    const resultMessage = document.getElementById("fusion-result-message");
    if (!resultSlot || !resultArt || !resultName) return;

    resultSlot.classList.remove("has-pokemon");
    resultSlot.classList.add("has-failed");
    resultArt.innerHTML = '<span style="font-size: 2rem;">💀</span>';
    resultName.textContent = "Fusión fallida";
    if (resultMessage) {
      resultMessage.textContent = message;
      resultMessage.style.color = "#ef4444";
    }
  }

  renderCurrentStageView(state, sessionClient, isHost) {
    if (
      this._isFarmingDragging
      && [5, 9].includes(Number(state?.stage))
      && Number(state?.stage) === Number(this.latestState?.stage)
      && (state?.farming_phase?.status || "planning") === "planning"
    ) {
      this._pendingFarmingRender = { state, sessionClient, isHost };
      return;
    }
    this._cleanupFarmingDrag?.();

    showScreen("draft");
    const draftContainer = document.getElementById("screen-draft");
    if (!draftContainer) return;

    const colorStorageKey = `draft_prime_subasta_pokemon_colors:${sessionClient.currentSessionId}:${sessionClient.currentUsername}`;
    const sessionChanged = this._pokemonColorStorageKey !== colorStorageKey;
    if (sessionChanged) {
      this._pokemonColorStorageKey = colorStorageKey;
      this._pokemonCardColors = {};
      this._pokemonMoveUiStates = {};
      this._seenQuestCompletionIds = new Set();
      try {
        const savedColors = JSON.parse(localStorage.getItem(colorStorageKey) || "{}");
        if (savedColors && typeof savedColors === "object" && !Array.isArray(savedColors)) {
          this._pokemonCardColors = Object.fromEntries(
            Object.entries(savedColors).filter(([, colorId]) => Object.prototype.hasOwnProperty.call(POKEMON_CARD_COLORS, colorId))
          );
        }
      } catch (error) {
        console.warn("No se pudieron cargar los colores de Pokémon guardados:", error);
      }
    }

    if (!sessionChanged) draftContainer.querySelectorAll(".moves-selector-box").forEach((panel) => {
      const pokeIdx = panel.dataset.pokeIdx;
      const pokemon = state.my_data?.pokemon?.[Number(pokeIdx)];
      if (!pokemon || panel.dataset.mode === "closed") {
        delete this._pokemonMoveUiStates[pokeIdx];
        return;
      }
      this._pokemonMoveUiStates[pokeIdx] = {
        name: pokemon.name,
        mode: panel.dataset.mode,
        selectedMoves: Array.from(panel.querySelectorAll(".move-link.is-selected"))
          .map((move) => move.dataset.moveName),
      };
    });
    const bagItemState = Array.from(document.querySelectorAll(".bag-item-row")).map((item) => ({
      name: item.dataset.itemName,
      isOpen: item.open,
    }));

    const stage = state.stage || 2;
    const isTeamLocked = false;

    const currentMoney = Number(state.my_data?.money);
    let moneyDelta = 0;
    if (Number.isFinite(currentMoney)) {
      if (!sessionChanged && this._animTracker.playerMoney !== null && currentMoney !== this._animTracker.playerMoney) {
        moneyDelta = currentMoney - this._animTracker.playerMoney;
      }
      this._animTracker.playerMoney = currentMoney;
    }

    let html = "";
    if ([2, 6, 10].includes(stage)) {
      // Subastas (Año 1, 2, 3) — calcular flags de animación por diff de estado
      const auction = state.current_auction || {};
      const poke = auction.pokemon || {};
      const lotKey = `${state.current_year ?? 0}:${stage}:${state.current_pool_phase_index ?? 0}:${state.current_phase_rounds_completed ?? 0}:${auction.base_price ?? 0}`;
      const isNewLot = sessionChanged || this._animTracker.lotKey !== lotKey;
      if (isNewLot) {
        this._animTracker.lotKey = lotKey;
        this._animTracker.bidAmount = Number(auction.current_bid || 0);
        this._animTracker.bidder = auction.high_bidder || null;
        this._animTracker.hints = {};
      }

      const revealPrice = Number(auction.reveal_price || 0);
      const isWinnerPendingSecret = Boolean(auction.awaiting_secret_choice && auction.winner === sessionClient.currentUsername);
      const canWinnerPreview = Boolean(isWinnerPendingSecret && poke.name && poke.image_url);
      const isRevealed = Boolean(
        auction.early_reveal === true ||
        auction.pokemon_revealed === true ||
        (revealPrice > 0 && (Number(auction.current_bid) || 0) >= revealPrice) ||
        (!auction.awaiting_secret_choice && auction.finished && poke.name && poke.image_url) ||
        canWinnerPreview
      );

      const revealKey = isRevealed ? `${lotKey}:${poke.name || "revealed"}` : null;
      const animateReveal = Boolean(revealKey && this._animTracker.revealedLotKey !== revealKey);
      if (revealKey) this._animTracker.revealedLotKey = revealKey;

      const hasDittoReveal = Boolean(
        auction.ditto_reveal &&
        (canWinnerPreview || (isRevealed && auction.publicly_revealed))
      );
      const dittoRevealKey = hasDittoReveal ? `${lotKey}:ditto` : null;
      const animateDittoReveal = Boolean(dittoRevealKey && this._animTracker.dittoRevealedLotKey !== dittoRevealKey);
      if (dittoRevealKey) this._animTracker.dittoRevealedLotKey = dittoRevealKey;

      const hasStats = Boolean(isRevealed && poke && typeof poke.stats === "object" && Object.values(poke.stats).some((v) => Number(v) > 0));
      const statsKey = hasStats ? `${lotKey}:${poke.name || "stats"}` : null;
      const animateStats = Boolean(statsKey && this._animTracker.statsLotKey !== statsKey);
      if (statsKey) this._animTracker.statsLotKey = statsKey;

      const currentBid = Number(auction.current_bid || 0);
      const currentBidder = auction.high_bidder || null;
      const animateBid = !isNewLot && currentBid > (this._animTracker.bidAmount ?? 0);
      const animateBidder = !isNewLot && Boolean(currentBidder) && currentBidder !== this._animTracker.bidder;
      this._animTracker.bidAmount = currentBid;
      this._animTracker.bidder = currentBidder;

      const soldKey = auction.finished ? `${lotKey}:sold` : null;
      const animateSold = Boolean(soldKey && this._animTracker.soldLotKey !== soldKey);
      if (soldKey) this._animTracker.soldLotKey = soldKey;

      const hintsObj = auction.hints || {};
      const unlockedHints = new Set();
      ["primary_type", "secondary_type", "ability", "nature"].forEach((key) => {
        const val = hintsObj[key];
        const isUnlocked = Boolean(val && !String(val).includes("🔒"));
        if (!isNewLot && isUnlocked && !this._animTracker.hints[key]) {
          unlockedHints.add(key);
        }
        this._animTracker.hints[key] = isUnlocked;
      });

      html = renderAuctionView(state, sessionClient, isHost, {
        animateStats,
        animateReveal,
        animateDittoReveal,
        animateBid,
        animateBidder,
        animateSold,
        unlockedHints,
        moneyDelta,
      });
    } else if ([3, 7, 11].includes(stage)) {
      // Eventos de Turno (Año 1, 2, 3)
      html = renderTurnEventsView(state, sessionClient, isHost);
    } else if ([4, 8, 12].includes(stage)) {
      // Torneo PvP (Año 1, 2, 3)
      html = renderExportView(state, sessionClient, isHost, this._selectedPvpIndices);
    } else if ([5, 9].includes(stage)) {
      // Fase de Farmeo (Año 1, 2)
      html = renderFarmingView(state, sessionClient, isHost);
    } else {
      // Resultados y Administración (Etapa 13 o intermedia)
      html = renderAdminAndStandingsView(state, sessionClient, isHost);
    }

    const auctionStages = [2, 6, 10];
    const playerMoney = Number(state.my_data?.money);
    const nonAuctionMoneyDeltaHtml = moneyDelta !== 0
      ? `<span class="subasta-money-delta ${moneyDelta > 0 ? "subasta-money-delta--gain" : "subasta-money-delta--loss"}">${moneyDelta > 0 ? "+" : "-"}$${formatMoneyCompact(Math.abs(moneyDelta))}</span>`
      : "";
    const balanceHtml = !auctionStages.includes(Number(stage))
      && state.my_data?.money !== null
      && state.my_data?.money !== undefined
      && Number.isFinite(playerMoney)
      ? `
        <div class="subasta-header subasta-player-balance">
          <span class="badge badge-success subasta-balance-badge">💰 Mi Saldo: $${formatMoneyCompact(playerMoney)}${nonAuctionMoneyDeltaHtml}</span>
        </div>
      `
      : "";

    const openModal = isTeamLocked ? null : document.querySelector(".inventory-modal-overlay.is-open");
    const currentlyOpenTarget = openModal ? openModal.dataset.modal : null;
    document.querySelectorAll("body > .inventory-modal-overlay").forEach((el) => el.remove());

    const boxes = state.my_data?.pokemon_boxes || [];
    const pokemon = state.my_data?.pokemon || [];
    if (!this._activePokemonBoxId || !boxes.some((box) => box.id === this._activePokemonBoxId)) {
      this._activePokemonBoxId = boxes[0]?.id || "box-1";
    }
    const pokemonInActiveBox = pokemon
      .map((poke, index) => ({ poke, index }))
      .filter(({ poke }) => (poke.box_id || boxes[0]?.id || "box-1") === this._activePokemonBoxId);
    if (!pokemonInActiveBox.some(({ index }) => index === this._selectedPokemonIndex)) {
      this._selectedPokemonIndex = pokemonInActiveBox[0]?.index ?? null;
    }

    const inventoryHtml = isTeamLocked ? "" : renderMyPokemonInventory(
      state,
      sessionClient,
      isHost,
      this._activePokemonBoxId,
      this._pokemonCardColors,
      this._pokemonMoveUiStates,
      this._selectedPokemonIndex
    );
    const orderHudHtml = renderOrderHudBanner(state);
    const globalQuestsHudHtml = renderGlobalQuestsHud(state);
    const globalQuestsModalHtml = renderGlobalQuestsModal(state);
    const orderDraftModalHtml = renderOrderDraftModal(state);
    const lujuriaChoiceModalHtml = renderLujuriaFusionChoiceModal(state);
    draftContainer.innerHTML = orderHudHtml + globalQuestsHudHtml + balanceHtml + html + "<br/>" + inventoryHtml + globalQuestsModalHtml + orderDraftModalHtml + lujuriaChoiceModalHtml;

    const recentCompletions = state.global_quests?.recent_completions || [];
    recentCompletions.forEach((evt) => {
      if (!evt?.event_id || this._seenQuestCompletionIds.has(evt.event_id)) return;
      this._seenQuestCompletionIds.add(evt.event_id);
      showGlobalQuestCompletionFeedback(evt, sessionClient.currentUsername);
    });
    if (this._lastFusionResult) {
      this.renderFusionResult(this._lastFusionResult);
    } else if (this._lastFusionFailureMessage) {
      this.renderFusionFailure(this._lastFusionFailureMessage);
    }
    this.attachEventListeners(state, sessionClient, isHost);

    bagItemState.forEach(({ name, isOpen }) => {
      const item = Array.from(draftContainer.querySelectorAll(".bag-item-row"))
        .find((candidate) => candidate.dataset.itemName === name);
      if (item) item.open = isOpen;
    });

    const hasPendingLujuria = Boolean(state.pending_lujuria_fusion?.options?.length);
    const targetToRestore = hasPendingLujuria
      ? null
      : (this._openFusionModalOnNextRender ? "fusion-menu" : currentlyOpenTarget);
    this._openFusionModalOnNextRender = false;

    if (targetToRestore) {
      const modalToRestore = document.querySelector(`.inventory-modal-overlay[data-modal="${targetToRestore}"]`);
      if (modalToRestore) {
        document.body.appendChild(modalToRestore);
        modalToRestore.classList.add("is-open");
        modalToRestore.setAttribute("aria-hidden", "false");
        const btn = document.querySelector(`[data-menu-target="${targetToRestore}"]`);
        if (btn) btn.setAttribute("aria-expanded", "true");
        document.body.style.overflow = "hidden";
      }
    } else if (hasPendingLujuria) {
      document.body.style.overflow = "";
    }
  }


  attachEventListeners(state, sessionClient, isHost) {
    this.startRevealCountdown(state);
    attachOrderUiListeners(document.getElementById("screen-draft"), state, sessionClient);
    attachGlobalQuestsListeners(document.getElementById("screen-draft"));

    const stage = Number(state.stage || 0);
    if ([5, 9].includes(stage)) {
      this.attachFarmingEventListeners(state, sessionClient, isHost);
    }

    const updateMoveUiState = (panel, mode) => {
      const pokeIdx = panel.dataset.pokeIdx;
      const pokemon = state.my_data?.pokemon?.[Number(pokeIdx)];
      if (!pokemon) return;
      panel.dataset.mode = mode;
      this._pokemonMoveUiStates[pokeIdx] = {
        name: pokemon.name,
        mode,
        selectedMoves: Array.from(panel.querySelectorAll(".move-link.is-selected"))
          .map((move) => move.dataset.moveName),
      };
    };

    const refreshSelectedMoves = (panel) => {
      const selectedMoves = Array.from(panel.querySelectorAll(".move-link.is-selected"))
        .map((move) => move.dataset.moveName);
      const selectedMovesList = panel.querySelector(".saved-moves-list");
      if (selectedMovesList) {
        const movePills = selectedMoves.map((moveName) => {
          const mvInfo = getMoveTextEs(moveName);
          const pill = document.createElement("span");
          pill.className = "move-pill";
          pill.title = mvInfo.desc || mvInfo.en;
          const strong = document.createElement("strong");
          strong.textContent = mvInfo.es;
          pill.appendChild(strong);
          if (mvInfo.statsLabel) {
            const statsSub = document.createElement("span");
            statsSub.className = "move-stats-sub";
            statsSub.textContent = mvInfo.statsLabel;
            pill.appendChild(statsSub);
          }
          return pill;
        });
        if (!movePills.length) {
          const emptyLabel = document.createElement("span");
          emptyLabel.className = "text-muted";
          emptyLabel.textContent = "Sin movimientos seleccionados";
          movePills.push(emptyLabel);
        }
        selectedMovesList.replaceChildren(...movePills);
      }
      updateMoveUiState(panel, panel.dataset.mode);
    };

    document.querySelectorAll(".btn-open-moves").forEach((button) => {
      button.addEventListener("click", () => {
        const panel = button.closest(".moves-selector-box");
        if (panel) updateMoveUiState(panel, "view");
      });
    });

    document.querySelectorAll(".btn-edit-moves").forEach((button) => {
      button.addEventListener("click", () => {
        const panel = button.closest(".moves-selector-box");
        if (panel) updateMoveUiState(panel, "editing");
      });
    });

    document.querySelectorAll(".btn-back-moves").forEach((button) => {
      button.addEventListener("click", () => {
        const panel = button.closest(".moves-selector-box");
        if (!panel) return;
        if (panel.dataset.mode === "editing") {
          panel.querySelectorAll(".move-link").forEach((move) => {
            move.classList.toggle("is-selected", move.dataset.initiallySelected === "true");
          });
          refreshSelectedMoves(panel);
          updateMoveUiState(panel, "view");
        } else {
          panel.dataset.mode = "closed";
          delete this._pokemonMoveUiStates[panel.dataset.pokeIdx];
        }
      });
    });

    document.querySelectorAll(".move-link").forEach((move) => {
      move.addEventListener("click", (event) => {
        const panel = move.closest(".moves-selector-box");
        if (panel?.dataset.mode !== "editing") return;
        event.preventDefault();
        move.classList.toggle("is-selected");
        refreshSelectedMoves(panel);
      });
    });

    document.querySelectorAll(".pokemon-color-toggle").forEach((button) => {
      button.addEventListener("click", (event) => {
        event.stopPropagation();
        const options = button.parentElement?.querySelector(".pokemon-color-options");
        if (!options) return;
        const shouldOpen = options.classList.contains("hidden");
        document.querySelectorAll(".pokemon-color-options").forEach((menu) => {
          menu.classList.add("hidden");
          menu.parentElement?.querySelector(".pokemon-color-toggle")?.setAttribute("aria-expanded", "false");
        });
        options.classList.toggle("hidden", !shouldOpen);
        button.setAttribute("aria-expanded", String(shouldOpen));
      });
    });

    document.querySelectorAll(".pokemon-color-option").forEach((button) => {
      button.addEventListener("click", (event) => {
        event.stopPropagation();
        const colorId = button.dataset.colorId;
        const color = POKEMON_CARD_COLORS[colorId];
        const card = button.closest(".poke-inventory-item");
        if (!color || !card) return;

        card.dataset.colorId = colorId;
        card.style.setProperty("--pokemon-accent", color.hex);
        card.style.setProperty("--pokemon-accent-rgb", color.rgb);
        const pokemonSlot = document.querySelector(`.pokemon-box-slot[data-poke-idx="${card.dataset.pokeIdx}"]`);
        pokemonSlot?.style.setProperty("--pokemon-accent", color.hex);
        pokemonSlot?.style.setProperty("--pokemon-accent-rgb", color.rgb);
        card.querySelectorAll(".pokemon-color-option").forEach((option) => {
          option.classList.toggle("is-selected", option.dataset.colorId === colorId);
        });
        const options = button.closest(".pokemon-color-options");
        options?.classList.add("hidden");
        card.querySelector(".pokemon-color-toggle")?.setAttribute("aria-expanded", "false");

        this._pokemonCardColors[card.dataset.pokemonColorKey] = colorId;
        try {
          localStorage.setItem(this._pokemonColorStorageKey, JSON.stringify(this._pokemonCardColors));
        } catch (error) {
          console.warn("No se pudo guardar el color del Pokémon:", error);
        }
      });
    });

    const turnEvent = state.current_turn_event || {};
    if (
      turnEvent.type === "coinflip"
      && turnEvent.awaiting_confirmation === true
      && typeof turnEvent.coinflip_won === "boolean"
    ) {
      const animationKey = `${state.current_year}:${state.current_turn}:${sessionClient.currentUsername}`;
      if (animationKey !== this._lastCoinflipAnimationKey) {
        this._lastCoinflipAnimationKey = animationKey;
        playCoinflipAnimation(turnEvent, () => {
          sessionClient.send({ action: "subasta_confirm_event_result" });
        });
      }
    }

    const startTradeButton = document.getElementById("btn-start-trade");
    if (startTradeButton) {
      startTradeButton.addEventListener("click", () => {
        sessionClient.send({
          action: "subasta_trade_start",
          target_username: document.getElementById("trade-target-player").value,
          poke_index: parseInt(document.getElementById("trade-own-pokemon").value, 10),
        });
      });
    }

    const selectTradeButton = document.getElementById("btn-select-trade-pokemon");
    if (selectTradeButton) {
      selectTradeButton.addEventListener("click", () => {
        sessionClient.send({
          action: "subasta_trade_select",
          poke_index: parseInt(document.getElementById("trade-target-pokemon").value, 10),
        });
      });
    }

    const confirmTradeButton = document.getElementById("btn-confirm-trade");
    if (confirmTradeButton) {
      confirmTradeButton.addEventListener("click", () => {
        confirmTradeButton.disabled = true;
        const tradeCard = confirmTradeButton.closest(".trade-banner, .card");
        if (tradeCard) tradeCard.classList.add("subasta-trade-swapping");
        window.setTimeout(() => {
          sessionClient.send({ action: "subasta_trade_confirm" });
        }, 240);
      });
    }

    const cancelTradeButton = document.getElementById("btn-cancel-trade");
    if (cancelTradeButton) {
      cancelTradeButton.addEventListener("click", () => {
        sessionClient.send({ action: "subasta_trade_cancel" });
      });
    }

    // Puja Personalizada
    const btnBidCustom = document.getElementById("btn-bid-custom");
    if (btnBidCustom) {
      btnBidCustom.addEventListener("click", () => {
        const val = parseInt(document.getElementById("custom-bid-amount").value, 10);
        if (val) {
          btnBidCustom.disabled = true;
          sessionClient.send({ action: "subasta_bid", bid_amount: val });
        }
      });
    }

    // Compra Directa
    const btnBuyout = document.getElementById("btn-buyout");
    if (btnBuyout) {
      btnBuyout.addEventListener("click", () => {
        btnBuyout.disabled = true;
        sessionClient.send({ action: "subasta_buyout" });
      });
    }

    // Retirarse (Fold)
    const btnFold = document.getElementById("btn-fold");
    if (btnFold) {
      btnFold.addEventListener("click", () => {
        btnFold.disabled = true;
        sessionClient.send({ action: "subasta_fold" });
      });
    }

    // Elección Secreta (Ganador)
    const btnSecretYes = document.getElementById("btn-secret-yes");
    const btnSecretNo = document.getElementById("btn-secret-no");
    if (btnSecretYes) {
      btnSecretYes.addEventListener("click", () => {
        btnSecretYes.disabled = true;
        if (btnSecretNo) btnSecretNo.disabled = true;
        sessionClient.send({ action: "subasta_secret_choice", keep_secret: true });
      });
    }
    if (btnSecretNo) {
      btnSecretNo.addEventListener("click", () => {
        btnSecretNo.disabled = true;
        if (btnSecretYes) btnSecretYes.disabled = true;
        sessionClient.send({ action: "subasta_secret_choice", keep_secret: false });
      });
    }

    // Resolver Evento de Turno
    const btnResolveEvent = document.getElementById("btn-resolve-event");
    if (btnResolveEvent) {
      btnResolveEvent.addEventListener("click", () => {
        const event = state.current_turn_event || {};
        const isRouletteEvent = event.reward_is_random === true
          && (event.granted_item || event.granted_items?.length);
        if (isRouletteEvent) {
          btnResolveEvent.disabled = true;
          playEventRoulette(event, () => sessionClient.send({ action: "subasta_resolve_event" }));
          return;
        }
        sessionClient.send({ action: "subasta_resolve_event" });
      });
    }

    const btnConfirmEventResult = document.getElementById("btn-confirm-event-result");
    if (btnConfirmEventResult) {
      btnConfirmEventResult.addEventListener("click", () => {
        btnConfirmEventResult.disabled = true;
        sessionClient.send({ action: "subasta_confirm_event_result" });
      });
    }

    const btnChangeNature = document.getElementById("btn-change-nature");
    if (btnChangeNature) {
      const pokemonSelect = document.getElementById("nature-change-pokemon");
      const natureSelect = document.getElementById("nature-change-nature");
      const natureNames = Object.keys(NATURE_EFFECTS);
      const updateNatureOptions = () => {
        const selectedPokemon = state.my_data?.pokemon?.[parseInt(pokemonSelect.value, 10)];
        const currentNature = selectedPokemon?.nature || "";
        natureSelect.innerHTML = natureNames
          .filter((nature) => nature !== currentNature)
          .map((nature) => `<option value="${nature}">${formatNature(nature)}</option>`)
          .join("");
      };
      if (pokemonSelect && natureSelect) {
        pokemonSelect.addEventListener("change", updateNatureOptions);
        btnChangeNature.addEventListener("click", () => {
          sessionClient.send({
            action: "subasta_change_nature",
            poke_index: parseInt(pokemonSelect.value, 10),
            nature: natureSelect.value,
          });
        });
      }
    }

    // Tráfico Pokémon
    const btnTrafficSell = document.getElementById("btn-pokemon-traffic-sell");
    if (btnTrafficSell) {
      btnTrafficSell.addEventListener("click", () => {
        const select = document.getElementById("traffic-pokemon-select");
        const pokeIdx = parseInt(select.value, 10);
        const event = state.current_turn_event || {};
        btnTrafficSell.disabled = true;
        const skipBtn = document.getElementById("btn-pokemon-traffic-skip");
        if (skipBtn) skipBtn.disabled = true;
        playTrafficAnimation(event.traffic_amount || 0, () => {
          sessionClient.send({ action: "subasta_pokemon_traffic", poke_index: pokeIdx });
        });
      });
    }
    const btnTrafficSkip = document.getElementById("btn-pokemon-traffic-skip");
    if (btnTrafficSkip) {
      btnTrafficSkip.addEventListener("click", () => {
        btnTrafficSkip.disabled = true;
        const sellBtn = document.getElementById("btn-pokemon-traffic-sell");
        if (sellBtn) sellBtn.disabled = true;
        sessionClient.send({ action: "subasta_pokemon_traffic", poke_index: -1 });
      });
    }

    const btnWonderTrade = document.getElementById("btn-wonder-trade");
    if (btnWonderTrade) {
      btnWonderTrade.addEventListener("click", () => {
        const select = document.getElementById("wonder-trade-pokemon-select");
        if (!select || select.value === "") return;
        btnWonderTrade.disabled = true;
        sessionClient.send({
          action: "subasta_wonder_trade",
          poke_index: parseInt(select.value, 10),
        });
      });
    }

    const resolveEventButtons = [
      "btn-coinflip-decline",
      "btn-master-disk-decline",
    ];
    resolveEventButtons.forEach((buttonId) => {
      const button = document.getElementById(buttonId);
      if (button) {
        button.addEventListener("click", () => {
          button.disabled = true;
          sessionClient.send({ action: "subasta_resolve_event" });
        });
      }
    });

    const btnCoinflip = document.getElementById("btn-coinflip-accept");
    if (btnCoinflip) {
      btnCoinflip.addEventListener("click", () => {
        const maxBet = Number(state.current_turn_event?.max_bet || 100000);
        const amountInThousands = Number(document.getElementById("coinflip-amount")?.value);
        const amount = Math.round(amountInThousands * 1000);
        if (!Number.isInteger(amount) || amount < 1 || amount > maxBet) return;
        btnCoinflip.disabled = true;
        document.getElementById("btn-coinflip-decline").disabled = true;
        sessionClient.send({ action: "subasta_event_coinflip", amount });
      });
    }

    const btnMasterDisk = document.getElementById("btn-master-disk-accept");
    if (btnMasterDisk) {
      btnMasterDisk.addEventListener("click", () => {
        btnMasterDisk.disabled = true;
        document.getElementById("btn-master-disk-decline").disabled = true;
        sessionClient.send({ action: "subasta_event_master_disk", accept: true });
      });
    }

    const pokeradarTypeOne = document.getElementById("pokeradar-type-one");
    const btnPokeradar = document.getElementById("btn-pokeradar-accept");
    if (btnPokeradar) {
      btnPokeradar.addEventListener("click", () => {
        const typeOne = pokeradarTypeOne?.value;
        if (!typeOne) return;
        btnPokeradar.disabled = true;
        sessionClient.send({
          action: "subasta_event_pokeradar",
          types: [typeOne],
        });
      });
    }

    const btnChampionOmni = document.getElementById("btn-champion-relic-omni");
    if (btnChampionOmni) {
      btnChampionOmni.addEventListener("click", () => {
        btnChampionOmni.disabled = true;
        sessionClient.send({ action: "subasta_event_champion_relic", choice: "omnipiedra" });
      });
    }
    const btnChampionMint = document.getElementById("btn-champion-relic-mint");
    if (btnChampionMint) {
      btnChampionMint.addEventListener("click", () => {
        const mintItem = document.getElementById("champion-relic-mint")?.value;
        if (!mintItem) return;
        btnChampionMint.disabled = true;
        sessionClient.send({ action: "subasta_event_champion_relic", choice: "mint", mint_item: mintItem });
      });
    }

    const btnBlackMarketAccept = document.getElementById("btn-black-market-accept");
    if (btnBlackMarketAccept) {
      btnBlackMarketAccept.addEventListener("click", () => {
        btnBlackMarketAccept.disabled = true;
        sessionClient.send({ action: "subasta_event_black_market", accept: true });
      });
    }
    const btnBlackMarketDecline = document.getElementById("btn-black-market-decline");
    if (btnBlackMarketDecline) {
      btnBlackMarketDecline.addEventListener("click", () => {
        btnBlackMarketDecline.disabled = true;
        sessionClient.send({ action: "subasta_event_black_market", accept: false });
      });
    }

    const btnRiskyAccept = document.getElementById("btn-risky-expedition-accept");
    if (btnRiskyAccept) {
      btnRiskyAccept.addEventListener("click", () => {
        btnRiskyAccept.disabled = true;
        sessionClient.send({ action: "subasta_event_risky_expedition", accept: true });
      });
    }
    const btnRiskyDecline = document.getElementById("btn-risky-expedition-decline");
    if (btnRiskyDecline) {
      btnRiskyDecline.addEventListener("click", () => {
        btnRiskyDecline.disabled = true;
        sessionClient.send({ action: "subasta_event_risky_expedition", accept: false });
      });
    }

    const btnSupplyAccept = document.getElementById("btn-supply-liquidation-accept");
    if (btnSupplyAccept) {
      btnSupplyAccept.addEventListener("click", () => {
        const itemName = document.getElementById("supply-liquidation-item")?.value;
        if (!itemName) return;
        btnSupplyAccept.disabled = true;
        sessionClient.send({ action: "subasta_event_supply_liquidation", accept: true, item_name: itemName });
      });
    }
    const btnSupplyDecline = document.getElementById("btn-supply-liquidation-decline");
    if (btnSupplyDecline) {
      btnSupplyDecline.addEventListener("click", () => {
        btnSupplyDecline.disabled = true;
        sessionClient.send({ action: "subasta_event_supply_liquidation", accept: false });
      });
    }

    const btnLabDopingAccept = document.getElementById("btn-lab-doping-accept");
    if (btnLabDopingAccept) {
      btnLabDopingAccept.addEventListener("click", () => {
        const pokeSelect = document.getElementById("lab-doping-pokemon");
        const payload = { action: "subasta_event_lab_doping", accept: true };
        if (pokeSelect && pokeSelect.value !== "") {
          payload.poke_index = parseInt(pokeSelect.value, 10);
        }
        btnLabDopingAccept.disabled = true;
        sessionClient.send(payload);
      });
    }
    const btnLabDopingDecline = document.getElementById("btn-lab-doping-decline");
    if (btnLabDopingDecline) {
      btnLabDopingDecline.addEventListener("click", () => {
        btnLabDopingDecline.disabled = true;
        sessionClient.send({ action: "subasta_event_lab_doping", accept: false });
      });
    }

    // Avanzar Etapa (Host)
    const btnForceNext = document.getElementById("btn-force-next-stage");
    [btnForceNext].forEach((btn) => {
      if (btn) {
        btn.addEventListener("click", () => {
          if ([2, 6, 10].includes(Number(state.stage))) {
            if (!confirm("¿Terminar la subasta actual y pasar directamente a los Eventos del año?")) {
              return;
            }
          }
          sessionClient.send({ action: "subasta_next_stage" });
        });
      }
    });

    // Torneo PvP: Editar alineación (2x3) y Confirmar equipo
    const btnOpenPvpBuilder = document.getElementById("btn-open-pvp-team-builder");
    if (btnOpenPvpBuilder) {
      btnOpenPvpBuilder.addEventListener("click", () => {
        openPvpTeamBuilderModal({
          state,
          initialIndices: this._selectedPvpIndices,
          sessionClient,
          onConfirm: (indices) => {
            this._selectedPvpIndices = indices;
            this.renderCurrentStageView(state, sessionClient, isHost);
          },
        });
      });
    }

    const btnLockPvpTeam = document.getElementById("btn-lock-pvp-team");
    if (btnLockPvpTeam) {
      btnLockPvpTeam.addEventListener("click", () => {
        const owned = state.my_data?.pokemon || [];
        let indices = Array.isArray(this._selectedPvpIndices) && this._selectedPvpIndices.length > 0
          ? this._selectedPvpIndices.filter((i) => Boolean(owned[i]))
          : [];
        if (indices.length === 0) {
          try {
            const rawSaved = JSON.parse(localStorage.getItem("pvp_team_saved_order") || "[]");
            if (Array.isArray(rawSaved)) {
              indices = rawSaved.filter((i) => typeof i === "number" && Boolean(owned[i]));
            }
          } catch (_) {}
        }
        if (indices.length === 0) {
          indices = owned.slice(0, 6).map((_, i) => i);
        }
        btnLockPvpTeam.disabled = true;
        sessionClient.send({
          action: "subasta_lock_pvp_team",
          pokemon_indices: indices.slice(0, 6),
        });
      });
    }

    // Entrar a combatir o espectar un cruce del torneo
    document.querySelectorAll(".btn-pvp-enter-match, .btn-pvp-spectate-match").forEach((btn) => {
      btn.addEventListener("click", () => {
        const matchId = btn.dataset.matchId;
        if (!matchId) return;
        sessionClient.send({
          action: "subasta_pvp_open_match",
          match_id: matchId,
        });
      });
    });

    // Adjudicación manual de cruce por el Admin (desconexiones)
    const adminMatchSel = document.getElementById("admin-pvp-resolve-match");
    const adminWinnerSel = document.getElementById("admin-pvp-resolve-winner");
    if (adminMatchSel && adminWinnerSel) {
      adminMatchSel.addEventListener("change", () => {
        const opt = adminMatchSel.selectedOptions?.[0];
        if (!opt) return;
        const p1 = opt.dataset.p1 || "";
        const p2 = opt.dataset.p2 || "";
        adminWinnerSel.innerHTML = `
          <option value="${p1}">Gana ${p1} (+3 pts)</option>
          <option value="${p2}">Gana ${p2} (+3 pts)</option>
        `;
      });
    }
    const btnAdminResolvePvp = document.getElementById("btn-admin-resolve-pvp-match");
    if (btnAdminResolvePvp && adminMatchSel && adminWinnerSel) {
      btnAdminResolvePvp.addEventListener("click", () => {
        const matchId = adminMatchSel.value;
        const winner = adminWinnerSel.value;
        if (!matchId || !winner) return;
        if (!confirm(`¿Adjudicar la victoria de este cruce a ${winner} (+3 pts)?`)) return;
        sessionClient.send({
          action: "subasta_admin_resolve_pvp_match",
          match_id: matchId,
          winner,
        });
      });
    }

    document.querySelectorAll(".btn-sell-pokemon").forEach((button) => {
      button.addEventListener("click", () => {
        const pokemonIndex = parseInt(button.getAttribute("data-pokemon-index"), 10);
        button.disabled = true;
        sessionClient.send({ action: "subasta_sell_pokemon", pokemon_index: pokemonIndex });
      });
    });

    // Desafío PVE contra IA: abrir mini-caja 2x3 para elegir equipo de 6
    const btnLaunchPve = document.getElementById("btn-launch-pve");
    if (btnLaunchPve) {
      btnLaunchPve.addEventListener("click", () => {
        const myData = state.my_data || {};
        const myPokemon = myData.pokemon || [];
        if (!myPokemon || myPokemon.length === 0) {
          alert("No tienes Pokémon en tu equipo para combatir.");
          return;
        }

        const presetId = document.getElementById("select-pve-preset")?.value || "brock-rock";
        openPveTeamBuilderModal(state, presetId, sessionClient);
      });
    }

    const btnFinalizeEvent = document.getElementById("btn-finalize-event");
    if (btnFinalizeEvent) {
      btnFinalizeEvent.addEventListener("click", () => {
        sessionClient.send({ action: "subasta_finalize_event" });
      });
    }

    const trophyCheckboxes = Array.from(document.querySelectorAll(".trophy-pokemon-checkbox"));
    const trophyCount = document.getElementById("trophy-selection-count");
    const saveTrophySelection = document.getElementById("btn-save-trophy-selection");
    const updateTrophySelectionControls = () => {
      const checked = trophyCheckboxes.filter((checkbox) => checkbox.checked);
      if (trophyCount) trophyCount.textContent = String(checked.length);
      if (saveTrophySelection) saveTrophySelection.disabled = checked.length !== 6;
      if (checked.length >= 6) {
        trophyCheckboxes.filter((checkbox) => !checkbox.checked).forEach((checkbox) => { checkbox.disabled = true; });
      } else {
        trophyCheckboxes.forEach((checkbox) => { checkbox.disabled = false; });
      }
    };
    trophyCheckboxes.forEach((checkbox) => checkbox.addEventListener("change", updateTrophySelectionControls));
    if (saveTrophySelection) {
      updateTrophySelectionControls();
      saveTrophySelection.addEventListener("click", () => {
        const pokemonIndices = trophyCheckboxes.filter((checkbox) => checkbox.checked).map((checkbox) => Number(checkbox.value));
        if (pokemonIndices.length !== 6) return;
        sessionClient.send({ action: "subasta_save_trophy_selection", pokemon_indices: pokemonIndices });
      });
    }

    // Registrar Resultado de Enfrentamiento (Admin / Host)
    const btnSubmitMatch = document.getElementById("btn-submit-match");
    if (btnSubmitMatch) {
      btnSubmitMatch.addEventListener("click", () => {
        const playerOne = document.getElementById("admin-match-player-one").value;
        const playerTwo = document.getElementById("admin-match-player-two").value;
        const pointsOne = Number(document.getElementById("admin-match-points-one").value);
        const pointsTwo = Number(document.getElementById("admin-match-points-two").value);
        if (playerOne && playerTwo && playerOne !== playerTwo) {
          sessionClient.send({
            action: "subasta_admin_submit_match",
            player_one: playerOne,
            points_one: pointsOne,
            player_two: playerTwo,
            points_two: pointsTwo,
          });
        } else {
          alert("Selecciona dos jugadores diferentes.");
        }
      });
    }
    // Guardar 4 Movimientos Seleccionados
    document.querySelectorAll(".btn-save-moves").forEach((btn) => {
      btn.addEventListener("click", () => {
        const pokeIdx = parseInt(btn.getAttribute("data-poke-idx"), 10);
        const panel = btn.closest(".moves-selector-box");
        if (!panel) return;
        const selectedMoves = Array.from(panel.querySelectorAll(".move-link.is-selected"))
          .map((move) => move.dataset.moveName);

        if (selectedMoves.length > 4) {
          alert("Solo puedes seleccionar un máximo de 4 movimientos.");
          return;
        }

        refreshSelectedMoves(panel);
        panel.dataset.mode = "closed";
        delete this._pokemonMoveUiStates[pokeIdx];
        sessionClient.send({
          action: "subasta_select_moves",
          poke_index: pokeIdx,
          selected_moves: selectedMoves,
        });
      });
    });

    document.querySelectorAll(".btn-evolve-pokemon").forEach((btn) => {
      btn.addEventListener("click", () => {
        const pokeIdx = parseInt(btn.getAttribute("data-poke-idx"), 10);
        const targetName = btn.getAttribute("data-target-name") || undefined;
        sessionClient.send({ action: "subasta_evolve_pokemon", poke_index: pokeIdx, target_name: targetName });
      });
    });

    document.querySelectorAll(".btn-toggle-evolution-menu").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const pokeIdx = btn.getAttribute("data-poke-idx");
        const menu = document.getElementById(`evo-menu-${pokeIdx}`);
        if (menu) {
          document.querySelectorAll(".evolution-menu").forEach((m) => {
            if (m !== menu) m.classList.add("hidden");
          });
          menu.classList.toggle("hidden");
        }
      });
    });

    document.querySelectorAll(".btn-evolve-target-option").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const pokeIdx = parseInt(btn.getAttribute("data-poke-idx"), 10);
        const targetName = btn.getAttribute("data-target-name");
        if (!targetName) return;
        sessionClient.send({ action: "subasta_evolve_pokemon", poke_index: pokeIdx, target_name: targetName });
      });
    });

    document.addEventListener("click", () => {
      document.querySelectorAll(".evolution-menu").forEach((m) => m.classList.add("hidden"));
    });

    document.querySelectorAll(".btn-equip-item").forEach((btn) => {
      btn.addEventListener("click", () => {
        const pokeIdx = parseInt(btn.getAttribute("data-poke-idx"), 10);
        const select = document.querySelector(`.poke-item-select[data-poke-idx="${pokeIdx}"]`);
        const itemName = select ? select.value : "";
        if (!itemName) return;
        sessionClient.send({ action: "subasta_item_assign", poke_index: pokeIdx, item_name: itemName });
      });
    });

    document.querySelectorAll(".btn-remove-item").forEach((btn) => {
      btn.addEventListener("click", () => {
        const pokeIdx = parseInt(btn.getAttribute("data-poke-idx"), 10);
        sessionClient.send({ action: "subasta_item_remove", poke_index: pokeIdx });
      });
    });

    const closeAllInventoryModals = () => {
      document.querySelectorAll(".inventory-modal-overlay.is-open").forEach((modal) => {
        modal.classList.remove("is-open");
        modal.setAttribute("aria-hidden", "true");
        const target = modal.dataset.modal;
        const btn = document.querySelector(`[data-menu-target="${target}"]`);
        if (btn) btn.setAttribute("aria-expanded", "false");
      });
      document.body.style.overflow = "";
    };

    document.querySelectorAll(".btn-close-menu").forEach((closeBtn) => {
      closeBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        closeAllInventoryModals();
      });
    });

    document.querySelectorAll(".inventory-modal-overlay").forEach((overlay) => {
      overlay.addEventListener("click", (e) => {
        if (e.target === overlay) {
          closeAllInventoryModals();
        }
      });
    });

    this.attachRecyclerEventListeners(state, sessionClient);

    document.querySelectorAll(".inventory-menu-toggle").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const target = btn.dataset.menuTarget;
        const modal = document.querySelector(`.inventory-modal-overlay[data-modal="${target}"]`);
        if (!modal) return;

        const willOpen = !modal.classList.contains("is-open");
        closeAllInventoryModals();

        if (willOpen) {
          if (modal.parentElement !== document.body) {
            document.body.appendChild(modal);
          }
          modal.classList.add("is-open");
          modal.setAttribute("aria-hidden", "false");
          btn.setAttribute("aria-expanded", "true");
          document.body.style.overflow = "hidden";
        }
      });
    });

    document.querySelectorAll(".pokemon-box-tab").forEach((button) => {
      button.addEventListener("click", () => {
        this._activePokemonBoxId = button.dataset.pokemonBoxId;
        const nextBoxPokemon = (state.my_data?.pokemon || [])
          .map((poke, index) => ({ poke, index }))
          .find(({ poke }) => (poke.box_id || state.my_data?.pokemon_boxes?.[0]?.id || "box-1") === this._activePokemonBoxId);
        this._selectedPokemonIndex = nextBoxPokemon?.index ?? null;
        this.renderCurrentStageView(state, sessionClient, isHost);
      });
    });

    document.querySelectorAll(".pokemon-box-slot[data-poke-idx]").forEach((slot) => {
      slot.addEventListener("click", (event) => {
        if (slot.dataset.dragged === "true") {
          event.preventDefault();
          slot.dataset.dragged = "false";
          return;
        }
        this._selectedPokemonIndex = Number(slot.dataset.pokeIdx);
        this.renderCurrentStageView(state, sessionClient, isHost);
        if (window.matchMedia("(max-width: 760px)").matches) {
          document.querySelector(".pokemon-info-panel")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
        }
      });

      let holdTimer = null;
      let dragStarted = false;
      let startX = 0;
      let startY = 0;
      let pointerId = null;
      let dragGhost = null;
      const clearDropTargets = () => document.querySelectorAll(".pokemon-box-drop-target")
        .forEach((target) => target.classList.remove("pokemon-box-drop-target"));
      const startDrag = () => {
        if (dragStarted) return;
        dragStarted = true;
        slot.classList.add("pokemon-box-slot--dragging");
        slot.dataset.dragged = "true";
        dragGhost = slot.cloneNode(true);
        dragGhost.classList.add("pokemon-box-drag-ghost");
        dragGhost.style.transform = `translate3d(${startX}px, ${startY}px, 0) translate(-50%, -50%) scale(1.12)`;
        document.body.appendChild(dragGhost);
        if (pointerId !== null) slot.setPointerCapture?.(pointerId);
      };

      slot.addEventListener("pointerdown", (event) => {
        if (event.pointerType === "mouse" && event.button !== 0) return;
        startX = event.clientX;
        startY = event.clientY;
        pointerId = event.pointerId;
        dragStarted = false;
        if (event.pointerType === "mouse") {
          slot.setPointerCapture?.(pointerId);
        } else {
          holdTimer = window.setTimeout(() => {
            holdTimer = null;
            startDrag();
          }, 180);
        }
      });

      slot.addEventListener("pointermove", (event) => {
        if (pointerId === null || event.pointerId !== pointerId) return;
        const distance = Math.hypot(event.clientX - startX, event.clientY - startY);
        if (!dragStarted && event.pointerType === "mouse" && distance > 5) startDrag();
        if (!dragStarted && holdTimer && distance > 24) {
          window.clearTimeout(holdTimer);
          holdTimer = null;
        }
        if (!dragStarted) return;
        event.preventDefault();
        if (dragGhost) {
          dragGhost.style.transform = `translate3d(${event.clientX}px, ${event.clientY}px, 0) translate(-50%, -50%) scale(1.12)`;
        }
        clearDropTargets();
        const target = document.elementFromPoint(event.clientX, event.clientY)
          ?.closest(".pokemon-box-slot, .pokemon-box-tab");
        target?.classList.add("pokemon-box-drop-target");
      });

      const finishDrag = (event) => {
        if (holdTimer) window.clearTimeout(holdTimer);
        holdTimer = null;
        if (!dragStarted) {
          pointerId = null;
          return;
        }
        event.preventDefault();
        const sourceIndex = Number(slot.dataset.pokeIdx);
        const target = document.elementFromPoint(event.clientX, event.clientY)
          ?.closest(".pokemon-box-slot, .pokemon-box-tab");
        clearDropTargets();
        slot.classList.remove("pokemon-box-slot--dragging");
        dragGhost?.remove();
        dragGhost = null;
        dragStarted = false;
        pointerId = null;
        const sourcePokemon = state.my_data?.pokemon?.[sourceIndex];
        if (!sourcePokemon || !target) return;

        this._selectedPokemonIndex = sourceIndex;
        if (target.classList.contains("pokemon-box-tab")) {
          const targetBoxId = target.dataset.pokemonBoxId;
          if (!targetBoxId || targetBoxId === this._activePokemonBoxId) return;
          this._activePokemonBoxId = targetBoxId;
          sessionClient.send({ action: "subasta_move_pokemon_box", poke_index: sourceIndex, box_id: targetBoxId });
          return;
        }

        const targetPosition = Number(target.dataset.slotPosition);
        if (Number.isInteger(targetPosition) && targetPosition >= 0) {
          const boxIndexes = (state.my_data?.pokemon || [])
            .map((poke, index) => ({ poke, index }))
            .filter(({ poke }) => (poke.box_id || state.my_data?.pokemon_boxes?.[0]?.id || "box-1") === this._activePokemonBoxId)
            .map(({ index }) => index);
          this._selectedPokemonIndex = boxIndexes[Math.min(targetPosition, boxIndexes.length - 1)] ?? sourceIndex;
          sessionClient.send({
            action: "subasta_reorder_pokemon",
            poke_index: sourceIndex,
            box_id: this._activePokemonBoxId,
            target_position: targetPosition,
          });
        }
      };

      slot.addEventListener("pointerup", finishDrag);
      slot.addEventListener("pointercancel", (event) => {
        if (holdTimer) window.clearTimeout(holdTimer);
        holdTimer = null;
        dragStarted = false;
        pointerId = null;
        slot.classList.remove("pokemon-box-slot--dragging");
        slot.dataset.dragged = "false";
        dragGhost?.remove();
        dragGhost = null;
        clearDropTargets();
      });
    });

    document.querySelectorAll(".btn-create-pokemon-box").forEach((button) => {
      button.addEventListener("click", () => {
        const boxCount = state.my_data?.pokemon_boxes?.length || 1;
        this._activePokemonBoxId = `box-${boxCount + 1}`;
        sessionClient.send({ action: "subasta_create_pokemon_box" });
      });
    });

    document.querySelectorAll(".pokemon-box-select").forEach((select) => {
      select.addEventListener("change", () => {
        const pokeIdx = parseInt(select.dataset.pokeIdx, 10);
        if (Number.isNaN(pokeIdx) || !select.value) return;
        sessionClient.send({
          action: "subasta_move_pokemon_box",
          poke_index: pokeIdx,
          box_id: select.value,
        });
      });
    });

    document.querySelectorAll(".btn-item-give").forEach((btn) => {
      btn.addEventListener("click", () => {
        const itemName = btn.getAttribute("data-item-name");
        const row = btn.closest(".bag-item-row");
        const select = row ? row.querySelector(".bag-item-select") : null;
        const pokeIdx = select ? parseInt(select.value, 10) : -1;
        if (!itemName || pokeIdx < 0) return;
        sessionClient.send({ action: "subasta_item_assign", poke_index: pokeIdx, item_name: itemName });
      });
    });

    document.querySelectorAll(".ability-capsule-pokemon-select").forEach((pokemonSelect) => {
      const row = pokemonSelect.closest(".bag-item-row");
      const abilitySelect = row?.querySelector(".ability-capsule-select");
      const updateAbilities = () => {
        const poke = state.my_data?.pokemon?.[parseInt(pokemonSelect.value, 10)];
        if (!abilitySelect) return;
        abilitySelect.dataset.pokeIdx = pokemonSelect.value;
        abilitySelect.innerHTML = (poke?.abilities || [])
          .filter((ability) => ability !== poke?.ability)
          .map((ability) => {
            const abEs = getAbilityTextEs(ability);
            return `<option value="${ability}">${abEs.es}${abEs.desc ? ` — ${abEs.desc}` : ""}</option>`;
          })
          .join("");
      };
      pokemonSelect.addEventListener("change", updateAbilities);
      updateAbilities();
    });

    document.querySelectorAll(".btn-use-ability-capsule").forEach((btn) => {
      btn.addEventListener("click", () => {
        const row = btn.closest(".bag-item-row");
        const pokemonSelect = row?.querySelector(".ability-capsule-pokemon-select");
        const abilitySelect = row?.querySelector(".ability-capsule-select");
        if (!pokemonSelect || !abilitySelect || !abilitySelect.value) return;
        sessionClient.send({
          action: "subasta_use_ability_capsule",
          poke_index: parseInt(pokemonSelect.value, 10),
          ability: abilitySelect.value,
        });
      });
    });

    document.querySelectorAll(".btn-use-mint").forEach((btn) => {
      btn.addEventListener("click", () => {
        const row = btn.closest(".bag-item-row");
        const pokemonSelect = row?.querySelector(".mint-pokemon-select");
        const itemName = btn.getAttribute("data-item-name");
        if (!pokemonSelect || !itemName || pokemonSelect.value === "") return;
        sessionClient.send({
          action: "subasta_use_mint",
          poke_index: parseInt(pokemonSelect.value, 10),
          item_name: itemName,
        });
      });
    });

    document.querySelectorAll(".tm-pokemon-select").forEach((pokemonSelect) => {
      const row = pokemonSelect.closest(".bag-item-row");
      const useBtn = row?.querySelector(".btn-use-tm");
      const statusBadge = row?.querySelector(".tm-compat-status");
      const itemName = pokemonSelect.getAttribute("data-item-name");
      const moveName = getTmMoveName(itemName);

      const updateCompatibility = () => {
        const val = pokemonSelect.value;
        if (val === "" || val === undefined || isNaN(parseInt(val, 10))) {
          pokemonSelect.classList.remove("is-compatible", "is-warning");
          pokemonSelect.classList.add("is-incompatible");
          if (statusBadge) {
            statusBadge.className = "tm-compat-status badge badge-danger";
            statusBadge.textContent = "❌ Sin compatibles";
          }
          if (useBtn) {
            useBtn.disabled = true;
            useBtn.title = "Ningún Pokémon compatible seleccionado";
          }
          return;
        }
        const pokeIdx = parseInt(val, 10);
        const poke = state.my_data?.pokemon?.[pokeIdx];
        const compat = checkTmCompatibility(poke, moveName);

        pokemonSelect.classList.remove("is-compatible", "is-incompatible", "is-warning");
        if (compat.canLearn) {
          pokemonSelect.classList.add("is-compatible");
        } else if (compat.reason === "already_learned") {
          pokemonSelect.classList.add("is-warning");
        } else {
          pokemonSelect.classList.add("is-incompatible");
        }

        if (statusBadge) {
          statusBadge.className = `tm-compat-status badge ${compat.badgeClass}`;
          statusBadge.textContent = compat.label;
        }
        if (useBtn) {
          useBtn.disabled = !compat.canLearn;
          useBtn.title = compat.canLearn
            ? `Enseñar ${moveName} a ${poke?.name || "Pokémon"}`
            : `${poke?.name || "Este Pokémon"} no puede aprender esta MT`;
        }
      };

      pokemonSelect.addEventListener("change", updateCompatibility);
    });

    document.querySelectorAll(".btn-use-tm").forEach((btn) => {
      btn.addEventListener("click", () => {
        const row = btn.closest(".bag-item-row");
        const pokemonSelect = row?.querySelector(".tm-pokemon-select");
        if (!pokemonSelect) return;
        const rawVal = pokemonSelect.value;
        if (rawVal === "" || isNaN(parseInt(rawVal, 10))) {
          alert("Selecciona un Pokémon que pueda aprender esta MT.");
          return;
        }
        const pokeIdx = parseInt(rawVal, 10);
        const itemName = btn.getAttribute("data-item-name");
        const poke = state.my_data?.pokemon?.[pokeIdx];
        const moveName = getTmMoveName(itemName);
        const compat = checkTmCompatibility(poke, moveName);

        if (!compat.canLearn) {
          if (compat.reason === "already_learned") {
            alert(`⚠️ ${poke?.name || "Este Pokémon"} ya conoce el movimiento ${moveName}.`);
          } else {
            alert(`❌ ${poke?.name || "Este Pokémon"} no puede aprender la ${itemName}.`);
          }
          return;
        }

        sessionClient.send({
          action: "subasta_use_tm",
          poke_index: pokeIdx,
          item_name: itemName,
        });
      });
    });

    document.querySelectorAll(".form-change-pokemon-select").forEach((pokemonSelect) => {
      const row = pokemonSelect.closest(".bag-item-row");
      const formSelect = row?.querySelector(".form-change-form-select");
      const updateFormOptions = () => {
        const poke = state.my_data?.pokemon?.[parseInt(pokemonSelect.value, 10)];
        if (!formSelect) return;
        const formOptions = Array.isArray(poke?.regional_form_options) ? poke.regional_form_options : [];
        formSelect.innerHTML = formOptions.length
          ? formOptions.map((option) => `<option value="${option.target_name}">${option.display_name}</option>`).join("")
          : '<option value="">Sin formas regionales</option>';
      };
      pokemonSelect.addEventListener("change", updateFormOptions);
      updateFormOptions();
    });

    document.querySelectorAll(".btn-use-form-change").forEach((btn) => {
      btn.addEventListener("click", () => {
        const row = btn.closest(".bag-item-row");
        const pokemonSelect = row?.querySelector(".form-change-pokemon-select");
        const formSelect = row?.querySelector(".form-change-form-select");
        if (!pokemonSelect || !formSelect || !formSelect.value) return;
        sessionClient.send({
          action: "subasta_use_form_change",
          poke_index: parseInt(pokemonSelect.value, 10),
          target_form: formSelect.value,
        });
      });
    });

    document.querySelectorAll(".btn-buy-item").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (this._isRouletteSpinning) return;
        const itemName = btn.getAttribute("data-item-name");
        if (!itemName) return;
        if (
          itemName.startsWith("Caja Misteriosa")
          || itemName.startsWith("Regalo del Primo")
          || itemName === "Ruleta Inicial"
          || itemName === "Ruleta Plates"
          || itemName === "Ruleta Piedras"
          || itemName === "Ruleta Mentas"
          || itemName === "Ruleta de Utilidad"
          || itemName === "Ruleta MT Táctica"
          || itemName === "Ruleta Choice"
          || itemName === "Ruleta MT OP"
        ) {
          this._isRouletteSpinning = true;
        }
        sessionClient.send({ action: "subasta_shop_buy", item_name: itemName });
      });
    });

    const fusionOne = document.getElementById("fusion-pokemon-one");
    const fusionTwo = document.getElementById("fusion-pokemon-two");
    const fusionPicker = document.getElementById("fusion-picker");
    const fusionPickerTitle = document.getElementById("fusion-picker-title");
    const fusionPickerMessage = document.getElementById("fusion-picker-message");
    let activeFusionSlot = null;
    const getFusionPokemon = (select) => {
      if (!select || select.value === "") return null;
      return state.my_data?.pokemon?.[Number(select.value)] || null;
    };
    const updateFusionSlot = (slot) => {
      const select = slot === "one" ? fusionOne : fusionTwo;
      const pokemon = getFusionPokemon(select);
      const button = document.querySelector(`[data-fusion-slot="${slot}"]`);
      if (!button) return;
      const art = button.querySelector(".fusion-slot-art");
      const name = button.querySelector(".fusion-slot-name");
      button.classList.toggle("has-pokemon", Boolean(pokemon));
      if (art) art.innerHTML = pokemon ? buildPokemonSpriteMarkup(pokemon) : "＋";
      if (name) name.textContent = pokemon?.name || (slot === "one" ? "Primer Pokémon" : "Segundo Pokémon");
    };
    const updateFusionButton = () => {
      const button = document.getElementById("btn-fuse-pokemon");
      if (button) {
        button.disabled = !fusionOne?.value
          || !fusionTwo?.value
          || fusionOne.value === fusionTwo.value
          || button.dataset.hasSplicers !== "true"
          || button.dataset.hasCombinations !== "true";
      }
    };
    const requestFusionPreview = () => {
      if (!fusionOne?.value || !fusionTwo?.value || fusionOne.value === fusionTwo.value) return;
      sessionClient.send({
        action: "subasta_fusion_preview",
        pokemon_index_one: parseInt(fusionOne.value, 10),
        pokemon_index_two: parseInt(fusionTwo.value, 10),
      });
    };
    const closeFusionPicker = () => {
      if (fusionPicker) fusionPicker.hidden = true;
      activeFusionSlot = null;
    };
    document.querySelectorAll("[data-fusion-slot]").forEach((slotButton) => {
      slotButton.addEventListener("click", () => {
        if (!fusionPicker || !fusionPickerTitle) return;
        activeFusionSlot = slotButton.dataset.fusionSlot;
        fusionPickerTitle.textContent = activeFusionSlot === "one" ? "Elige el primer Pokémon" : "Elige el segundo Pokémon";
        const selectedPokemon = activeFusionSlot === "one" ? fusionOne?.value : fusionTwo?.value;
        const otherPokemon = activeFusionSlot === "one" ? fusionTwo?.value : fusionOne?.value;
        fusionPicker.querySelectorAll(".fusion-pokemon-option").forEach((option) => {
          const isSelectedElsewhere = option.dataset.pokemonIndex === otherPokemon;
          option.disabled = isSelectedElsewhere;
          option.classList.toggle("is-selected", option.dataset.pokemonIndex === selectedPokemon);
          option.classList.toggle("is-unavailable", isSelectedElsewhere);
        });
        if (fusionPickerMessage) fusionPickerMessage.textContent = "";
        fusionPicker.hidden = false;
        fusionPicker.scrollIntoView({ block: "nearest", behavior: "smooth" });
      });
    });
    fusionPicker?.querySelector("#fusion-picker-close")?.addEventListener("click", closeFusionPicker);
    fusionPicker?.querySelectorAll(".fusion-pokemon-option").forEach((option) => {
      option.addEventListener("click", () => {
        if (!activeFusionSlot) return;
        const targetSelect = activeFusionSlot === "one" ? fusionOne : fusionTwo;
        if (!targetSelect) return;
        targetSelect.value = option.dataset.pokemonIndex;
        this._lastFusionResult = null;
        this._lastFusionFailureMessage = null;
        const fusionButton = document.getElementById("btn-fuse-pokemon");
        if (fusionButton) fusionButton.dataset.hasCombinations = "false";
        const resultSlot = document.getElementById("fusion-result-slot");
        const resultArt = document.getElementById("fusion-result-art");
        const resultName = document.getElementById("fusion-result-name");
        const resultMessage = document.getElementById("fusion-result-message");
        resultSlot?.classList.remove("has-pokemon", "has-failed");
        if (resultArt) resultArt.textContent = "?";
        if (resultName) resultName.textContent = "Resultado";
        if (resultMessage) {
          resultMessage.textContent = "El Pokémon fusionado aparecerá aquí.";
          resultMessage.style.color = "";
        }
        updateFusionSlot(activeFusionSlot);
        closeFusionPicker();
        updateFusionButton();
        const preview = document.getElementById("fusion-preview-results");
        if (preview) {
          preview.innerHTML = fusionOne?.value && fusionTwo?.value
            ? '<p class="text-muted">Consultando combinaciones...</p>'
            : '<p class="text-muted">Elige el otro Pokémon para consultar las combinaciones.</p>';
        }
        requestFusionPreview();
      });
    });
    updateFusionSlot("one");
    updateFusionSlot("two");
    updateFusionButton();
    const fusionButton = document.getElementById("btn-fuse-pokemon");
    fusionButton?.addEventListener("click", () => {
      if (!fusionOne?.value || !fusionTwo?.value || fusionButton.disabled || fusionOne.value === fusionTwo.value) return;
      fusionButton.disabled = true;
      sessionClient.send({
        action: "subasta_fusion",
        pokemon_index_one: parseInt(fusionOne.value, 10),
        pokemon_index_two: parseInt(fusionTwo.value, 10),
      });
    });

    document.querySelectorAll(".btn-show-box-odds").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        e.preventDefault();
        const boxName = btn.getAttribute("data-box-name");
        if (boxName) {
          showBoxOddsModal(boxName);
        }
      });
    });

  }

  startRevealCountdown(state) {
    const revealUntil = Number((state.current_auction || {}).reveal_hold_until || 0) * 1000;
    const revealBar = document.querySelector("[data-reveal-bar]");
    const revealFill = document.querySelector("[data-reveal-fill]");

    if (!revealUntil || !revealBar || !revealFill) {
      if (window.__subastaRevealTimer) {
        clearInterval(window.__subastaRevealTimer);
        window.__subastaRevealTimer = null;
      }
      return;
    }

    const tick = () => {
      const remaining = Math.max(0, revealUntil - Date.now());
      const percent = Math.max(0, Math.min(100, (remaining / 5000) * 100));
      revealFill.style.width = `${percent}%`;
      const text = document.querySelector("[data-reveal-bar] ~ div");
      if (text && text.tagName === "DIV") {
      }
      if (remaining <= 0) {
        clearInterval(window.__subastaRevealTimer);
        window.__subastaRevealTimer = null;
      }
    };

    if (window.__subastaRevealTimer) {
      clearInterval(window.__subastaRevealTimer);
    }
    tick();
    window.__subastaRevealTimer = setInterval(tick, 100);
  }

  attachFarmingEventListeners(state, sessionClient, isHost) {
    const farming = state.farming_phase || {};
    const status = farming.status || "planning";

    // --- SUBFASE DE REVELACIÓN DE RECOMPENSAS ---
    if (status === "revealing") {
      const revealButtons = document.querySelectorAll(".btn-reveal-reward");

      const revealButton = (btn) => {
        if (!btn || btn.dataset.revealed === "true") return;
        btn.dataset.revealed = "true";
        const isSuccess = btn.dataset.success === "1";
        const rewardText = btn.dataset.rewardText || "";
        const rawItemName = btn.dataset.itemName || rewardText;
        const itemEs = getItemTextEs(rawItemName);
        const itemName = itemEs.es || rawItemName;
        const itemTooltip = itemEs.desc ? ` title="${itemEs.desc.replace(/"/g, "&quot;")}"` : "";
        const isDoubled = btn.dataset.doubled === "1";
        const isGula = btn.dataset.isGula === "1";
        const orderNotes = btn.dataset.orderNotes || "";
        const sprite = btn.dataset.sprite || "";
        const category = btn.dataset.category || "";
        const unownFound = btn.dataset.unownFound || "";

        const slot = btn.closest(".farming-reward-slot");
        if (!slot) return;

        let content = "";
        if (isSuccess) {
          if (category === "money") {
            content = `<span class="farming-revealed-val success money">💰 ${rewardText}</span>`;
          } else if (isDoubled) {
            const imgA = sprite ? `<img src="${sprite}" alt="" class="farming-reward-icon farming-double-icon-a" onerror="this.style.display='none'" />` : "";
            const imgB = sprite ? `<img src="${sprite}" alt="" class="farming-reward-icon farming-double-icon-b" onerror="this.style.display='none'" />` : "";
            content = `
              <div class="farming-gula-double-card"${itemTooltip}>
                <div class="farming-gula-double-top">
                  <span class="farming-gula-double-sprites">${imgA}${imgB}</span>
                  <span class="farming-revealed-val success item">${itemName}</span>
                </div>
                <span class="farming-gula-x2-badge">🍔 ¡DOBLE RACIÓN x2!</span>
              </div>
            `;
          } else {
            const imgTag = sprite ? `<img src="${sprite}" alt="" class="farming-reward-icon" onerror="this.style.display='none'" /> ` : "";
            const gulaX1Tag = isGula ? `<span class="farming-gula-x1-badge">x1 (Sin duplicar)</span>` : "";
            content = `
              <div class="farming-reward-single-wrap"${itemTooltip}>
                <span class="farming-revealed-val success item">${imgTag}${itemName}</span>
                ${gulaX1Tag}
              </div>
            `;
          }
          if (orderNotes && !isDoubled) {
            content += `<div class="farming-order-note-caption">${orderNotes}</div>`;
          }
        } else {
          content = `<span class="farming-revealed-val failure">❌ Sin recompensa</span>`;
        }

        if (unownFound) {
          content += `<div class="farming-unown-found-badge">✦ Unown-${unownFound} hallado</div>`;
        }

        slot.innerHTML = content;
        slot.classList.add("is-revealed");
        if (isDoubled) {
          slot.classList.add("is-gula-doubled");
        }
      };

      revealButtons.forEach((btn) => {
        btn.addEventListener("click", () => revealButton(btn));
      });

      const revealAllBtn = document.getElementById("btn-reveal-all-rewards");
      if (revealAllBtn) {
        revealAllBtn.addEventListener("click", () => {
          document.querySelectorAll(".btn-reveal-reward").forEach((btn, index) => {
            setTimeout(() => revealButton(btn), index * 80);
          });
        });
      }

      const advanceBtn = document.getElementById("btn-advance-farming");
      if (advanceBtn) {
        advanceBtn.addEventListener("click", () => {
          sessionClient.send({ action: "subasta_admin_advance_from_farming" });
        });
      }

      const skipBtn = document.getElementById("btn-skip-farming");
      if (skipBtn) {
        skipBtn.addEventListener("click", () => {
          if (confirm("¿Estás seguro de que deseas saltar esta fase de farmeo?")) {
            sessionClient.send({ action: "subasta_admin_skip_farming" });
          }
        });
      }
      return;
    }

    // --- SUBFASE DE PLANIFICACIÓN (ASIGNACIÓN) ---
    const isConfirmed = Boolean(farming.is_confirmed);
    const myAssignments = JSON.parse(JSON.stringify(farming.my_assignments || {}));

    const confirmBtn = document.getElementById("btn-confirm-farming");
    if (confirmBtn) {
      confirmBtn.addEventListener("click", () => {
        sessionClient.send({ action: "subasta_confirm_farming" });
      });
    }

    const forceResolveBtn = document.getElementById("btn-force-resolve-farming");
    if (forceResolveBtn) {
      forceResolveBtn.addEventListener("click", () => {
        if (confirm("¿Forzar la resolución de la fase de farmeo con las asignaciones actuales?")) {
          sessionClient.send({ action: "subasta_admin_force_resolve_farming" });
        }
      });
    }

    const skipBtn = document.getElementById("btn-skip-farming");
    if (skipBtn) {
      skipBtn.addEventListener("click", () => {
        if (confirm("¿Estás seguro de que deseas saltar esta fase de farmeo?")) {
          sessionClient.send({ action: "subasta_admin_skip_farming" });
        }
      });
    }

    if (isConfirmed) return;

    const saveAssignments = () => {
      sessionClient.send({
        action: "subasta_set_farming_assignment",
        assignments: myAssignments,
      });
      // Actualización optimista inmediata para respuesta visual instantánea
      if (!state.farming_phase) state.farming_phase = {};
      state.farming_phase.my_assignments = myAssignments;
      this.renderCurrentStageView(state, sessionClient, isHost);
    };

    // Botones para quitar Pokémon de un slot asignado
    document.querySelectorAll(".btn-remove-farming-slot").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const zoneKey = btn.dataset.zoneKey;
        const pokeIdx = Number(btn.dataset.pokeIdx);
        if (myAssignments[zoneKey]) {
          myAssignments[zoneKey] = myAssignments[zoneKey].filter((i) => i !== pokeIdx);
          saveAssignments();
        }
      });
    });

    const assignPokeToZone = (pokeIdx, zoneKey) => {
      pokeIdx = Number(pokeIdx);
      if (isNaN(pokeIdx)) return;

      Object.keys(myAssignments).forEach((zk) => {
        myAssignments[zk] = (myAssignments[zk] || []).filter((i) => i !== pokeIdx);
      });

      if (!myAssignments[zoneKey]) myAssignments[zoneKey] = [];
      if (myAssignments[zoneKey].length < 3) {
        myAssignments[zoneKey].push(pokeIdx);
      } else {
        alert("Esta zona ya tiene el límite de 3 Pokémon.");
        return;
      }

      saveAssignments();
    };

    // Limpiar cualquier drag/fantasma previo antes de adjuntar listeners nuevos
    this._cleanupFarmingDrag?.();

    // Selección por clic (compatible con táctil / mouse)
    let selectedPokeIdx = null;
    let suppressClickUntil = 0;
    const pokeItems = document.querySelectorAll(".farming-poke-item");
    pokeItems.forEach((item) => {
      item.setAttribute("draggable", "false");
      item.querySelectorAll("img").forEach((img) => img.setAttribute("draggable", "false"));
      item.addEventListener("dragstart", (e) => e.preventDefault());

      item.addEventListener("click", (e) => {
        if (Date.now() < suppressClickUntil) {
          e.preventDefault();
          e.stopPropagation();
          return;
        }
        const pokeIdx = Number(item.dataset.pokeIdx);
        if (selectedPokeIdx === pokeIdx) {
          selectedPokeIdx = null;
          item.classList.remove("is-selected");
        } else {
          pokeItems.forEach((el) => el.classList.remove("is-selected"));
          selectedPokeIdx = pokeIdx;
          item.classList.add("is-selected");
        }
      });
    });

    document.querySelectorAll(".farming-zone-slot, .farming-zone-card").forEach((target) => {
      target.addEventListener("click", (e) => {
        if (Date.now() < suppressClickUntil) {
          e.preventDefault();
          e.stopPropagation();
          return;
        }
        if (selectedPokeIdx === null) return;
        const zoneKey = target.dataset.zoneKey || target.closest(".farming-zone-card")?.dataset.zoneKey;
        if (zoneKey) {
          assignPokeToZone(selectedPokeIdx, zoneKey);
          selectedPokeIdx = null;
        }
      });
    });

    // Drag & Drop centralizado con listeners en window (evita fantasmas huérfanos y clicks sintéticos)
    let activeDrag = null;
    let autoScrollRaf = null;
    let autoScrollSpeed = 0;
    let touchHoldTimer = null;

    const clearTouchHold = () => {
      if (touchHoldTimer) {
        clearTimeout(touchHoldTimer);
        touchHoldTimer = null;
      }
    };

    const startAutoScroll = () => {
      if (autoScrollRaf) return;
      const step = () => {
        if (!activeDrag || !activeDrag.dragStarted) {
          autoScrollRaf = null;
          autoScrollSpeed = 0;
          return;
        }
        if (autoScrollSpeed !== 0) {
          window.scrollBy(0, autoScrollSpeed);
        }
        autoScrollRaf = requestAnimationFrame(step);
      };
      autoScrollRaf = requestAnimationFrame(step);
    };

    const stopAutoScroll = () => {
      if (autoScrollRaf) {
        cancelAnimationFrame(autoScrollRaf);
        autoScrollRaf = null;
      }
      autoScrollSpeed = 0;
    };

    const clearDropTargets = () => {
      document.querySelectorAll(".farming-zone-card, .farming-zone-slot")
        .forEach((t) => t.classList.remove("farming-drop-target"));
    };

    const removeAllGhosts = () => {
      document.querySelectorAll(".farming-drag-ghost").forEach((el) => el.remove());
    };

    const flushPendingRender = () => {
      const pending = this._pendingFarmingRender;
      this._pendingFarmingRender = null;
      if (pending) {
        this.renderCurrentStageView(pending.state, pending.sessionClient, pending.isHost);
      }
    };

    const teardownActiveDrag = () => {
      clearTouchHold();
      stopAutoScroll();
      window.removeEventListener("pointermove", onWindowPointerMove);
      window.removeEventListener("pointerup", onWindowPointerUp);
      window.removeEventListener("pointercancel", onWindowPointerCancel);
      window.removeEventListener("blur", onWindowBlur);
      if (activeDrag?.item) {
        activeDrag.item.classList.remove("is-dragging");
      }
      if (activeDrag?.dragGhost) {
        activeDrag.dragGhost.remove();
      }
      removeAllGhosts();
      clearDropTargets();
      activeDrag = null;
      this._isFarmingDragging = false;
    };

    this._cleanupFarmingDrag = () => {
      teardownActiveDrag();
      this._pendingFarmingRender = null;
    };

    const startDrag = () => {
      if (!activeDrag || activeDrag.dragStarted) return;
      if (!activeDrag.item.isConnected) {
        teardownActiveDrag();
        return;
      }
      activeDrag.dragStarted = true;
      this._isFarmingDragging = true;
      clearTouchHold();
      removeAllGhosts();
      activeDrag.item.classList.add("is-dragging");
      const ghost = activeDrag.item.cloneNode(true);
      ghost.classList.remove("is-dragging", "is-selected");
      ghost.classList.add("farming-drag-ghost");
      ghost.style.pointerEvents = "none";
      ghost.style.transform = `translate3d(${activeDrag.lastX}px, ${activeDrag.lastY}px, 0) translate(-50%, -50%) scale(1.06)`;
      document.body.appendChild(ghost);
      activeDrag.dragGhost = ghost;
      if (activeDrag.pointerType !== "mouse") {
        navigator.vibrate?.(18);
      }
    };

    const onWindowPointerMove = (e) => {
      if (!activeDrag || e.pointerId !== activeDrag.pointerId) return;
      activeDrag.lastX = e.clientX;
      activeDrag.lastY = e.clientY;
      const dist = Math.hypot(e.clientX - activeDrag.startX, e.clientY - activeDrag.startY);

      if (!activeDrag.dragStarted) {
        if (activeDrag.pointerType === "mouse") {
          if (dist > 6) startDrag();
        } else if (dist > 10) {
          // En móvil, deslizar antes de 220ms scrollea la lista normalmente
          teardownActiveDrag();
          return;
        }
      }

      if (activeDrag && activeDrag.dragStarted && activeDrag.dragGhost) {
        if (e.cancelable) e.preventDefault();
        activeDrag.dragGhost.style.transform = `translate3d(${e.clientX}px, ${e.clientY}px, 0) translate(-50%, -50%) scale(1.06)`;
        clearDropTargets();
        const under = document.elementFromPoint(e.clientX, e.clientY);
        const zoneTarget = under?.closest("[data-zone-key]");
        if (zoneTarget) {
          zoneTarget.closest(".farming-zone-card")?.classList.add("farming-drop-target");
        }

        const edgeThreshold = 100;
        const vh = window.innerHeight;
        const y = e.clientY;
        if (y < edgeThreshold) {
          const intensity = Math.min(1, Math.max(0, (edgeThreshold - y) / edgeThreshold));
          autoScrollSpeed = -Math.round(6 + intensity * 18);
          startAutoScroll();
        } else if (y > vh - edgeThreshold) {
          const intensity = Math.min(1, Math.max(0, (y - (vh - edgeThreshold)) / edgeThreshold));
          autoScrollSpeed = Math.round(6 + intensity * 18);
          startAutoScroll();
        } else {
          autoScrollSpeed = 0;
        }
      }
    };

    const onWindowPointerUp = (e) => {
      if (!activeDrag || e.pointerId !== activeDrag.pointerId) return;
      const wasDragging = activeDrag.dragStarted;
      const pokeIdx = Number(activeDrag.item.dataset.pokeIdx);
      const clientX = e.clientX;
      const clientY = e.clientY;

      teardownActiveDrag();

      if (wasDragging) {
        suppressClickUntil = Date.now() + 350;
        selectedPokeIdx = null;
        pokeItems.forEach((el) => el.classList.remove("is-selected"));
        const under = document.elementFromPoint(clientX, clientY);
        const zoneTarget = under?.closest("[data-zone-key]");
        const zoneKey = zoneTarget?.dataset?.zoneKey || zoneTarget?.closest(".farming-zone-card")?.dataset?.zoneKey;
        if (zoneKey && !Number.isNaN(pokeIdx)) {
          this._pendingFarmingRender = null;
          assignPokeToZone(pokeIdx, zoneKey);
          return;
        }
      }
      flushPendingRender();
    };

    const onWindowPointerCancel = (e) => {
      if (!activeDrag || (e && e.pointerId !== activeDrag.pointerId)) return;
      if (activeDrag.dragStarted) {
        suppressClickUntil = Date.now() + 350;
      }
      teardownActiveDrag();
      flushPendingRender();
    };

    const onWindowBlur = () => {
      if (!activeDrag) return;
      teardownActiveDrag();
      flushPendingRender();
    };

    pokeItems.forEach((item) => {
      item.addEventListener("pointerdown", (e) => {
        if (e.pointerType === "mouse" && e.button !== 0) return;
        teardownActiveDrag();
        activeDrag = {
          item,
          pointerId: e.pointerId,
          pointerType: e.pointerType || "mouse",
          startX: e.clientX,
          startY: e.clientY,
          lastX: e.clientX,
          lastY: e.clientY,
          dragStarted: false,
          dragGhost: null,
        };
        window.addEventListener("pointermove", onWindowPointerMove, { passive: false });
        window.addEventListener("pointerup", onWindowPointerUp);
        window.addEventListener("pointercancel", onWindowPointerCancel);
        window.addEventListener("blur", onWindowBlur);

        if (activeDrag.pointerType !== "mouse") {
          touchHoldTimer = setTimeout(() => {
            if (activeDrag && !activeDrag.dragStarted) {
              startDrag();
            }
          }, 220);
        }
      });

      item.addEventListener("touchmove", (e) => {
        if (activeDrag?.dragStarted && e.cancelable) {
          e.preventDefault();
        }
      }, { passive: false });
    });
  }

  attachRecyclerEventListeners(state, sessionClient) {
    const recyclerModal = document.querySelector('.inventory-modal-overlay[data-modal="recycler-menu"]');
    if (!recyclerModal) return;

    const STONES = new Set([
      "Fire Stone", "Water Stone", "Thunder Stone", "Leaf Stone", "Moon Stone",
      "Sun Stone", "Shiny Stone", "Dusk Stone", "Dawn Stone", "Ice Stone",
    ]);
    const PLATES = [
      "Fist Plate", "Sky Plate", "Flame Plate", "Splash Plate", "Zap Plate",
      "Meadow Plate", "Icicle Plate", "Toxic Plate", "Earth Plate", "Mind Plate",
      "Insect Plate", "Stone Plate", "Spooky Plate", "Draco Plate", "Dread Plate",
      "Iron Plate", "Pixie Plate",
    ];
    const SPECIALS = new Set([
      "DNA Splicers", "Capsula Habilidad", "Cambia Formas", "Cable Link", "OmniPiedra",
    ]);
    const MINTS = Object.keys(NATURE_EFFECTS).map((n) => `${n} Mint`);

    const classifyFamily = (name) => {
      const s = String(name || "").trim();
      if (s.endsWith(" Mint")) return "mint";
      if (s.startsWith("MT ")) return "tm";
      if (STONES.has(s)) return "stone";
      if (s.endsWith(" Plate") || PLATES.includes(s)) return "plate";
      if (s.endsWith(" Berry")) return "berry";
      if (SPECIALS.has(s)) return "special";
      return "held_item";
    };

    const detectRecipe = (items) => {
      if (items.length !== 3) return null;
      const fams = items.map(classifyFamily);
      if (new Set(fams).size !== 1) return { isExact: false, label: `🎲 Mezcla Libre (Año ${state.current_year || 1})` };
      const fam = fams[0];
      if (fam === "mint") return { isExact: true, choiceKind: "mint", label: "✨ Receta Exacta: 3× Mentas → Eliges la Menta exacta" };
      if (fam === "plate") return { isExact: true, choiceKind: "plate", label: "✨ Receta Exacta: 3× Tablas → Eliges la Tabla exacta" };
      if (fam === "tm") return { isExact: true, label: "✨ Receta Exacta: 3× MTs → 1× MT OP aleatoria" };
      if (fam === "stone") return { isExact: true, label: "✨ Receta Exacta: 3× Piedras → 1× OmniPiedra" };
      if (fam === "berry") return { isExact: true, label: "✨ Receta Exacta: 3× Bayas → 1× Sitrus Berry" };
      if (fam === "held_item") return { isExact: true, label: "✨ Receta Exacta: 3× Objetos de Combate → 1× Objeto Tier S aleatorio" };
      return { isExact: false, label: `🎲 Mezcla Libre (Año ${state.current_year || 1})` };
    };

    const selected = [];
    const slotBtns = recyclerModal.querySelectorAll(".recycler-slot");
    const bannerEl = recyclerModal.querySelector("#recycler-recipe-banner");
    const choiceWrap = recyclerModal.querySelector("#recycler-choice-wrap");
    const choiceLabel = recyclerModal.querySelector("#recycler-choice-label");
    const choiceSelect = recyclerModal.querySelector("#recycler-choice-select");
    const btnDoRecycle = recyclerModal.querySelector("#btn-do-recycle");
    const btnClear = recyclerModal.querySelector("#btn-clear-recycle");
    const resultBox = recyclerModal.querySelector("#recycler-result-box");

    if (resultBox && this._lastRecycleResult) {
      const r = this._lastRecycleResult;
      const rewardEs = getItemTextEs(r.reward_item).es || r.reward_item;
      resultBox.innerHTML = `<strong>${r.is_exact ? "✨" : "🎲"} ${r.tier_label || "Reciclaje"}:</strong> obtuviste <strong>1× ${rewardEs}</strong>.`;
      resultBox.classList.remove("hidden");
    }

    const syncUi = () => {
      const countsUsed = {};
      selected.forEach((n) => { countsUsed[n] = (countsUsed[n] || 0) + 1; });

      slotBtns.forEach((btn, idx) => {
        const name = selected[idx];
        if (name) {
          btn.textContent = `${getItemTextEs(name).es || name} ✕`;
          btn.classList.add("btn-primary");
          btn.classList.remove("btn-secondary");
        } else {
          btn.textContent = `Slot ${idx + 1}`;
          btn.classList.remove("btn-primary");
          btn.classList.add("btn-secondary");
        }
      });

      recyclerModal.querySelectorAll(".btn-recycler-add").forEach((addBtn) => {
        const name = addBtn.dataset.itemName;
        const maxQty = Number(addBtn.dataset.maxQty || 0);
        const remaining = maxQty - (countsUsed[name] || 0);
        addBtn.disabled = selected.length >= 3 || remaining <= 0;
        const qtySpan = recyclerModal.querySelector(`.recycler-avail-qty[data-item-name="${CSS.escape(name)}"]`);
        if (qtySpan) qtySpan.textContent = `(x${Math.max(0, remaining)})`;
      });

      const recipe = detectRecipe(selected);
      if (!recipe) {
        if (bannerEl) bannerEl.textContent = `Selecciona ${3 - selected.length} objeto(s) más de tu mochila.`;
        choiceWrap?.classList.add("hidden");
        if (btnDoRecycle) btnDoRecycle.disabled = true;
      } else {
        if (bannerEl) bannerEl.innerHTML = `<strong>${recipe.label}</strong>`;
        if (recipe.choiceKind && choiceWrap && choiceSelect) {
          const opts = recipe.choiceKind === "mint" ? MINTS : PLATES;
          if (choiceLabel) {
            choiceLabel.textContent = recipe.choiceKind === "mint" ? "Elige la Menta deseada:" : "Elige la Tabla elemental deseada:";
          }
          choiceSelect.innerHTML = opts.map((o) => `<option value="${o}">${getItemTextEs(o).es || o}</option>`).join("");
          choiceWrap.classList.remove("hidden");
        } else {
          choiceWrap?.classList.add("hidden");
        }
        if (btnDoRecycle) btnDoRecycle.disabled = false;
      }
    };

    recyclerModal.querySelectorAll(".btn-recycler-add").forEach((addBtn) => {
      addBtn.addEventListener("click", () => {
        if (selected.length >= 3) return;
        const name = addBtn.dataset.itemName;
        const maxQty = Number(addBtn.dataset.maxQty || 0);
        const used = selected.filter((x) => x === name).length;
        if (used >= maxQty) return;
        selected.push(name);
        syncUi();
      });
    });

    slotBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.slotIdx);
        if (idx >= 0 && idx < selected.length) {
          selected.splice(idx, 1);
          syncUi();
        }
      });
    });

    if (btnClear) {
      btnClear.addEventListener("click", () => {
        selected.length = 0;
        syncUi();
      });
    }

    if (btnDoRecycle) {
      btnDoRecycle.addEventListener("click", () => {
        if (selected.length !== 3) return;
        const recipe = detectRecipe(selected);
        const payload = { action: "subasta_recycle_items", items: [...selected] };
        if (recipe?.choiceKind && choiceSelect?.value) {
          payload.choice_item = choiceSelect.value;
        }
        btnDoRecycle.disabled = true;
        sessionClient.send(payload);
      });
    }

    syncUi();
  }

  resetState() {
    this._cleanupFarmingDrag?.();
    this._lastRecycleResult = null;
    this.latestState = null;
    this._lastFusionResult = null;
    this._lastFusionFailureMessage = null;
    this._selectedPvpIndices = null;
    this._pvpOverlay?.close();
  }
}
