/**
 * frontend/modes/subasta_pokemon/subasta_pve_team_builder.js
 * Modal mejorado de selección y preparación de los 6 elegidos para combate (PVE y PVP).
 * Incluye:
 * - Mini-caja 2x3 con Drag & Drop (Pointer + HTML5), botón de Líder rápido y badges de EVs/Ítem/Movs.
 * - Panel Inspector del Pokémon elegido con pestañas:
 *     1. EVs y Stats en tiempo real (presupuesto por año: Año 1 = 100, Año 2 = 300, Año 3 = 510) + presets rápidos.
 *     2. Movimientos (selección rápida de hasta 4 movimientos desbloqueados).
 *     3. Objeto equipado (equipar/quitar desde la mochila sin salir del modal).
 * - Buscador y pestañas de Cajas de origen.
 */

import { getMoveTextEs, getAbilityTextEs, getItemTextEs } from "../../js/showdown_text_es.js";

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[char]);
}

const TYPE_COLORS = {
  normal: "#94a3b8", fire: "#f97316", water: "#38bdf8", electric: "#facc15",
  grass: "#4ade80", ice: "#67e8f9", fighting: "#e11d48", poison: "#a855f7",
  ground: "#d97706", flying: "#818cf8", psychic: "#f43f5e", bug: "#84cc16",
  rock: "#b45309", ghost: "#7e22ce", dragon: "#6366f1", steel: "#64748b",
  fairy: "#f472b6", dark: "#334155",
};

const EV_STATS = [
  { key: "hp", label: "PS", color: "#22c55e" },
  { key: "atk", label: "Ataque", color: "#f97316" },
  { key: "def", label: "Defensa", color: "#eab308" },
  { key: "spa", label: "At. Esp", color: "#38bdf8" },
  { key: "spd", label: "Def. Esp", color: "#a855f7" },
  { key: "spe", label: "Veloc.", color: "#ec4899" },
];

const MAX_EV_PER_STAT = 252;

const NATURES_INFO = {
  hardy: { es: "Fuerte (Neutra)", up: null, down: null },
  docile: { es: "Dócil (Neutra)", up: null, down: null },
  serious: { es: "Seria (Neutra)", up: null, down: null },
  bashful: { es: "Tímida (Neutra)", up: null, down: null },
  quirky: { es: "Rara (Neutra)", up: null, down: null },
  lonely: { es: "Huraña (+Atk / -Def)", up: "atk", down: "def" },
  brave: { es: "Audaz (+Atk / -Spe)", up: "atk", down: "spe" },
  adamant: { es: "Firme (+Atk / -SpA)", up: "atk", down: "spa" },
  naughty: { es: "Pícara (+Atk / -SpD)", up: "atk", down: "spd" },
  bold: { es: "Osada (+Def / -Atk)", up: "def", down: "atk" },
  relaxed: { es: "Plácida (+Def / -Spe)", up: "def", down: "spe" },
  impish: { es: "Agitada (+Def / -SpA)", up: "def", down: "spa" },
  lax: { es: "Floja (+Def / -SpD)", up: "def", down: "spd" },
  timid: { es: "Miedosa (+Spe / -Atk)", up: "spe", down: "atk" },
  hasty: { es: "Activa (+Spe / -Def)", up: "spe", down: "def" },
  jolly: { es: "Alegre (+Spe / -SpA)", up: "spe", down: "spa" },
  naive: { es: "Ingenua (+Spe / -SpD)", up: "spe", down: "spd" },
  modest: { es: "Modesta (+SpA / -Atk)", up: "spa", down: "atk" },
  mild: { es: "Afable (+SpA / -Def)", up: "spa", down: "def" },
  quiet: { es: "Mansa (+SpA / -Spe)", up: "spa", down: "spe" },
  rash: { es: "Alocada (+SpA / -SpD)", up: "spa", down: "spd" },
  calm: { es: "Serena (+SpD / -Atk)", up: "spd", down: "atk" },
  gentle: { es: "Amable (+SpD / -Def)", up: "spd", down: "def" },
  sassy: { es: "Grosera (+SpD / -Spe)", up: "spd", down: "spe" },
  careful: { es: "Cauta (+SpD / -SpA)", up: "spd", down: "spa" },
};

function getEvCapForYear(year) {
  const y = Number(year || 1);
  if (y <= 1) return 100;
  if (y === 2) return 300;
  return 510;
}

function getLevelCapForYear(year) {
  const y = Number(year || 1);
  if (y <= 1) return 20;
  if (y === 2) return 40;
  return 100;
}

function getNormalizedEvs(poke, evCap = 510) {
  const raw = (poke && typeof poke.evs === "object" && poke.evs) ? poke.evs : {};
  const evs = {
    hp: Math.max(0, Math.min(MAX_EV_PER_STAT, parseInt(raw.hp || 0, 10) || 0)),
    atk: Math.max(0, Math.min(MAX_EV_PER_STAT, parseInt(raw.atk || raw.attack || 0, 10) || 0)),
    def: Math.max(0, Math.min(MAX_EV_PER_STAT, parseInt(raw.def || raw.defense || 0, 10) || 0)),
    spa: Math.max(0, Math.min(MAX_EV_PER_STAT, parseInt(raw.spa || raw["special-attack"] || 0, 10) || 0)),
    spd: Math.max(0, Math.min(MAX_EV_PER_STAT, parseInt(raw.spd || raw["special-defense"] || 0, 10) || 0)),
    spe: Math.max(0, Math.min(MAX_EV_PER_STAT, parseInt(raw.spe || raw.speed || 0, 10) || 0)),
  };
  let total = Object.values(evs).reduce((a, b) => a + b, 0);
  if (total > evCap) {
    const scale = evCap / total;
    for (const s of EV_STATS) {
      evs[s.key] = Math.min(MAX_EV_PER_STAT, Math.floor(evs[s.key] * scale));
    }
  }
  return evs;
}

function sumEvs(evs) {
  return EV_STATS.reduce((acc, s) => acc + (parseInt(evs?.[s.key] || 0, 10) || 0), 0);
}

function getBaseStats(poke) {
  const raw = poke?.base_stats || poke?.stats || {};
  return {
    hp: Number(raw.hp ?? 80),
    atk: Number(raw.attack ?? raw.atk ?? 80),
    def: Number(raw.defense ?? raw.def ?? raw.def_ ?? 80),
    spa: Number(raw["special-attack"] ?? raw.spa ?? 80),
    spd: Number(raw["special-defense"] ?? raw.spd ?? 80),
    spe: Number(raw.speed ?? raw.spe ?? 80),
  };
}

function calculateRealStats(poke, evs, levelOverride = null) {
  const base = getBaseStats(poke);
  const lvl = Math.max(1, Math.min(100, Number(levelOverride || poke?.level || 50)));
  const natKey = String(poke?.nature || "hardy").trim().toLowerCase();
  const nat = NATURES_INFO[natKey] || NATURES_INFO.hardy;
  const species = String(poke?.species || poke?.name || "").toLowerCase();

  const calcHp = species.includes("shedinja")
    ? 1
    : Math.floor(((2 * base.hp + Math.floor((evs.hp || 0) / 4)) * lvl) / 100) + lvl + 10;

  const calcOther = (key) => {
    const raw = Math.floor(((2 * base[key] + Math.floor((evs[key] || 0) / 4)) * lvl) / 100) + 5;
    const mult = nat.up === key ? 1.1 : (nat.down === key ? 0.9 : 1.0);
    return Math.floor(raw * mult);
  };

  return {
    hp: calcHp,
    atk: calcOther("atk"),
    def: calcOther("def"),
    spa: calcOther("spa"),
    spd: calcOther("spd"),
    spe: calcOther("spe"),
  };
}

function buildPresetEvSpread(presetType, evCap) {
  const zero = { hp: 0, atk: 0, def: 0, spa: 0, spd: 0, spe: 0 };
  if (presetType === "reset") return zero;

  // Distribuir en múltiplos de 4 respetando 252 por stat y el tope del año
  const splitTwo = (statA, statB, thirdStat = "hp") => {
    const out = { ...zero };
    const half = Math.min(MAX_EV_PER_STAT, Math.floor((evCap / 2) / 4) * 4);
    out[statA] = half;
    const remAfterA = evCap - out[statA];
    out[statB] = Math.min(MAX_EV_PER_STAT, Math.floor(remAfterA / 4) * 4);
    const rem = evCap - out[statA] - out[statB];
    if (rem >= 4 && thirdStat && thirdStat !== statA && thirdStat !== statB) {
      out[thirdStat] = Math.min(MAX_EV_PER_STAT, Math.floor(rem / 4) * 4);
    }
    return out;
  };

  if (presetType === "phys_sweeper") return splitTwo("atk", "spe", "hp");
  if (presetType === "spec_sweeper") return splitTwo("spa", "spe", "hp");
  if (presetType === "phys_wall") return splitTwo("hp", "def", "spd");
  if (presetType === "spec_wall") return splitTwo("hp", "spd", "def");
  if (presetType === "balanced") {
    const out = { ...zero };
    const perStat = Math.floor((evCap / 6) / 4) * 4;
    for (const s of EV_STATS) out[s.key] = Math.min(MAX_EV_PER_STAT, perStat);
    let rem = evCap - sumEvs(out);
    for (const key of ["hp", "spe", "atk", "spa"]) {
      if (rem >= 4 && out[key] + 4 <= MAX_EV_PER_STAT) {
        out[key] += 4;
        rem -= 4;
      }
    }
    return out;
  }
  return zero;
}

function getPokemonCleanName(poke) {
  if (!poke) return "";
  const name = poke.species || poke.name || "";
  return String(name).toLowerCase().replace("mega ", "").replace("-mega", "").replace(" ", "-").trim();
}

function getShowdownSpriteUrl(poke) {
  if (!poke) return "";
  const clean = getPokemonCleanName(poke);
  return `https://play.pokemonshowdown.com/sprites/gen5/${clean}.png`;
}

function isMegaPokemon(poke) {
  if (!poke) return false;
  if (poke.is_mega) return true;
  const name = String(poke.name || poke.species || "").toLowerCase();
  return name.includes("-mega") || name.startsWith("mega ") || name.includes("-primal");
}

/**
 * Abre el modal con la mini-caja 2x3 y configurador de EVs/Movs/Ítems para combate PVE.
 * @param {Object} state Estado de la subasta/draft
 * @param {string} initialPresetId ID del rival predeterminado (ej: 'brock-rock')
 * @param {Object|null} sessionClient Cliente WebSocket de la sesión para guardar EVs/Movs/Ítems
 */
export function openPveTeamBuilderModal(state, initialPresetId = "brock-rock", sessionClient = null) {
  return _openTeamBuilderModal({ state, mode: "pve", initialPresetId, sessionClient });
}

/**
 * Abre el modal con la mini-caja 2x3 y configurador de EVs/Movs/Ítems para la alineación PvP del torneo.
 * @param {Object} options
 */
export function openPvpTeamBuilderModal({ state, initialIndices = null, onConfirm = null, sessionClient = null }) {
  return _openTeamBuilderModal({ state, mode: "pvp", initialIndices, onConfirm, sessionClient });
}

function _openTeamBuilderModal({
  state,
  mode = "pve",
  initialPresetId = "brock-rock",
  initialIndices = null,
  onConfirm = null,
  sessionClient = null,
}) {
  const isPvp = mode === "pvp";
  const existingOverlay = document.getElementById("pve-team-builder-overlay");
  if (existingOverlay) existingOverlay.remove();

  const myData = state?.my_data || {};
  const allPokemon = myData.pokemon || [];
  if (!allPokemon || allPokemon.length === 0) {
    alert("No tienes Pokémon en tus cajas para combatir.");
    return;
  }

  const currentYear = Number(
    state.current_year || (state.current_stage <= 4 ? 1 : (state.current_stage <= 8 ? 2 : 3))
  );
  const evCap = getEvCapForYear(currentYear);
  const yearLevelCap = getLevelCapForYear(currentYear);
  const boxes = myData.pokemon_boxes || [{ id: "box-1", name: "Caja 1" }];
  let activeBoxId = boxes[0]?.id || "box-1";
  let sourceSearchQuery = "";

  const storageKey = isPvp ? "pvp_team_saved_order" : "pve_team_saved_order";
  let savedIndices = Array.isArray(initialIndices) && initialIndices.length > 0 ? initialIndices : [];
  if (savedIndices.length === 0) {
    try {
      const rawSaved = localStorage.getItem(storageKey);
      if (rawSaved) savedIndices = JSON.parse(rawSaved);
    } catch (e) {
      console.warn(`No se pudo leer ${storageKey}:`, e);
    }
  }

  const currentTeamSlots = [null, null, null, null, null, null];
  if (Array.isArray(savedIndices) && savedIndices.length > 0) {
    savedIndices.slice(0, 6).forEach((idx, slotIdx) => {
      if (typeof idx === "number" && allPokemon[idx]) {
        currentTeamSlots[slotIdx] = idx;
      }
    });
  }
  if (currentTeamSlots.every((s) => s === null)) {
    for (let i = 0; i < Math.min(6, allPokemon.length); i++) {
      currentTeamSlots[i] = i;
    }
  }

  let selectedPreset = initialPresetId;
  let inspectedSlotIdx = currentTeamSlots.findIndex((s) => s !== null);
  if (inspectedSlotIdx === -1) inspectedSlotIdx = 0;
  let inspectorTab = "evs"; // "evs" | "moves" | "item"

  // Estado temporal de EVs editados para el Pokémon actualmente inspeccionado
  let draftEvs = null;
  let draftEvsPokeIdx = null;
  let evDirty = false;
  let saveFeedbackMsg = "";

  // Inventario local sincronizable (para reflejar equipar/quitar al instante)
  const localItems = (myData.items && typeof myData.items === "object" && !Array.isArray(myData.items))
    ? { ...myData.items }
    : {};

  const persistDraftEvsIfDirty = (showToast = false) => {
    if (!evDirty || draftEvsPokeIdx === null || !draftEvs || !allPokemon[draftEvsPokeIdx]) return;
    const clean = getNormalizedEvs({ evs: draftEvs }, evCap);
    allPokemon[draftEvsPokeIdx].evs = { ...clean };
    if (sessionClient && typeof sessionClient.send === "function") {
      sessionClient.send({
        action: "subasta_set_pokemon_evs",
        poke_index: draftEvsPokeIdx,
        evs: clean,
      });
    }
    evDirty = false;
    if (showToast) {
      saveFeedbackMsg = "✅ EVs guardados";
      setTimeout(() => {
        saveFeedbackMsg = "";
        const fb = overlay.querySelector("#ev-save-feedback");
        if (fb) fb.textContent = "";
      }, 2200);
    }
  };

  const ensureDraftForInspected = () => {
    const pokeIdx = currentTeamSlots[inspectedSlotIdx];
    if (pokeIdx === null || !allPokemon[pokeIdx]) {
      draftEvs = null;
      draftEvsPokeIdx = null;
      evDirty = false;
      return;
    }
    if (draftEvsPokeIdx !== pokeIdx) {
      draftEvsPokeIdx = pokeIdx;
      draftEvs = getNormalizedEvs(allPokemon[pokeIdx], evCap);
      evDirty = false;
    }
  };

  const overlay = document.createElement("div");
  overlay.id = "pve-team-builder-overlay";
  overlay.className = "pve-builder-overlay";

  const titleText = isPvp ? "⚔️ Preparar los 6 Elegidos (Torneo PvP)" : "⚔️ Preparar los 6 Elegidos (Combate PvE)";
  const subtitleText = isPvp
    ? `Año ${currentYear} · Nivel ${yearLevelCap} · Tope de <strong>${evCap} EVs</strong> por Pokémon. Configura tu alineación, EVs, movimientos y objetos antes de confirmar.`
    : `Año ${currentYear} · Nivel ${yearLevelCap} · Tope de <strong>${evCap} EVs</strong> por Pokémon (la IA también cumple este límite). El <strong>Slot #1</strong> será tu Líder.`;
  const launchText = isPvp ? "💾 Guardar Alineación" : "⚔️ ¡Entrar al Combate!";

  overlay.innerHTML = `
    <div class="pve-builder-modal pve-builder-modal-wide" role="dialog" aria-modal="true" aria-labelledby="pve-builder-title">
      <div class="pve-builder-header">
        <div>
          <h3 id="pve-builder-title">${titleText}</h3>
          <p class="pve-builder-subtitle">${subtitleText}</p>
        </div>
        <div class="pve-header-right">
          <span class="pve-year-ev-pill">Año ${currentYear} · Máx. ${evCap} EVs</span>
          <button type="button" class="btn-close-builder" aria-label="Cerrar modal">✕</button>
        </div>
      </div>

      <div class="pve-builder-body pve-builder-two-col">
        <!-- COLUMNA IZQUIERDA: EQUIPO 2x3 + RIVAL + CAJAS -->
        <div class="pve-builder-col-left">
          <section class="pve-team-section">
            <div class="pve-team-section-header">
              <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
                <span class="pve-section-title">🥊 Mini-Caja del Equipo (2×3)</span>
                <span id="pve-team-count-badge" class="pve-team-count-badge">0 / 6 Listos</span>
              </div>
              <div class="pve-quick-actions">
                <button type="button" id="btn-team-autofill" class="btn btn-small btn-secondary" title="Llena los slots vacíos con los primeros Pokémon disponibles">⚡ Autollenar</button>
                <button type="button" id="btn-team-clear" class="btn btn-small btn-secondary" title="Vaciar todos los slots">🧹 Vaciar</button>
              </div>
            </div>

            <div class="pve-team-box-grid" id="pve-team-box-grid"></div>
            <div class="pve-team-tip">💡 Toca un Pokémon del equipo para distribuir sus <strong>EVs</strong>, movimientos u objeto en el panel derecho.</div>
          </section>

          ${isPvp ? "" : `
          <section class="pve-preset-section">
            <label for="select-modal-preset" class="pve-preset-label">🎯 Entrenador Rival:</label>
            <select id="select-modal-preset" class="pve-preset-select">
              <option value="brock-rock" ${selectedPreset === "brock-rock" ? "selected" : ""}>Líder Brock (Roca · Fácil · ${evCap} EVs)</option>
              <option value="cynthia-sinnoh" ${selectedPreset === "cynthia-sinnoh" ? "selected" : ""}>Campeona Cynthia (Balanceado · Difícil · ${evCap} EVs)</option>
              <option value="red-kanto" ${selectedPreset === "red-kanto" ? "selected" : ""}>Entrenador Red (Kanto · Difícil · ${evCap} EVs)</option>
            </select>
          </section>
          `}

          <section class="pve-boxes-section">
            <div class="pve-boxes-section-header">
              <span class="pve-section-title">📦 Tus Pokémon en Cajas</span>
              <input type="search" id="pve-source-search" class="pve-source-search" placeholder="Buscar Pokémon..." aria-label="Buscar Pokémon en cajas" />
            </div>

            ${boxes.length > 1 ? `
              <div class="pve-box-tabs" role="tablist">
                ${boxes.map((b, idx) => `
                  <button type="button" class="pve-box-tab ${b.id === activeBoxId ? "is-active" : ""}" data-box-id="${escapeHtml(b.id)}">
                    ${escapeHtml(b.name || `Caja ${idx + 1}`)}
                  </button>
                `).join("")}
              </div>
            ` : ""}

            <div class="pve-source-grid" id="pve-source-grid"></div>
          </section>
        </div>

        <!-- COLUMNA DERECHA: INSPECTOR Y CONFIGURADOR DEL POKÉMON ELEGIDO -->
        <aside class="pve-builder-col-right" id="pve-slot-inspector"></aside>
      </div>

      <div class="pve-builder-footer">
        <div class="pve-footer-summary" id="pve-footer-summary"></div>
        <div class="pve-footer-actions">
          <button type="button" id="btn-builder-cancel" class="btn btn-secondary">Cancelar</button>
          <button type="button" id="btn-builder-launch" class="btn btn-warning btn-start-battle">${launchText}</button>
        </div>
      </div>
    </div>
  `;

  document.body.appendChild(overlay);

  const selectInspectedSlot = (slotIdx) => {
    if (slotIdx === inspectedSlotIdx) return;
    persistDraftEvsIfDirty(false);
    inspectedSlotIdx = slotIdx;
    ensureDraftForInspected();
    renderTeamGrid();
    renderInspector();
  };

  const renderFooterSummary = () => {
    const el = overlay.querySelector("#pve-footer-summary");
    if (!el) return;
    const filledIndices = currentTeamSlots.filter((idx) => idx !== null && allPokemon[idx]);
    const trainedCount = filledIndices.filter((idx) => sumEvs(getNormalizedEvs(allPokemon[idx], evCap)) > 0).length;
    el.innerHTML = `
      <span>⚡ <strong>${trainedCount}/${filledIndices.length}</strong> con EVs asignados</span>
      <span class="pve-footer-dot">·</span>
      <span>Tope Año ${currentYear}: <strong>${evCap} EVs</strong></span>
    `;
  };

  const renderTeamGrid = () => {
    const gridEl = overlay.querySelector("#pve-team-box-grid");
    if (!gridEl) return;

    gridEl.innerHTML = currentTeamSlots.map((pokeIdx, slotIdx) => {
      const isLeader = slotIdx === 0;
      const isInspected = slotIdx === inspectedSlotIdx;
      const slotLabel = isLeader ? "👑 Líder" : `Slot ${slotIdx + 1}`;
      const poke = pokeIdx !== null ? allPokemon[pokeIdx] : null;

      if (!poke) {
        return `
          <div class="pve-team-slot is-empty ${isInspected ? "is-inspecting" : ""}" data-team-slot="${slotIdx}" tabindex="0" role="button" aria-label="${slotLabel} vacío">
            <div class="pve-slot-header">
              <span class="pve-slot-num">${slotLabel}</span>
            </div>
            <div class="pve-slot-empty-content">
              <span class="pve-empty-plus">+</span>
              <span class="pve-empty-text">Vacío</span>
            </div>
          </div>
        `;
      }

      const showdownSprite = getShowdownSpriteUrl(poke);
      const fallbackSprite = poke.image_url || `https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/${poke.id || 1}.png`;
      const pokeTypes = poke.types || [];
      const currentEvs = (draftEvsPokeIdx === pokeIdx && draftEvs) ? draftEvs : getNormalizedEvs(poke, evCap);
      const evTotal = sumEvs(currentEvs);
      const evStateCls = evTotal >= evCap - 2 ? "is-full" : (evTotal > 0 ? "is-partial" : "is-zero");
      const heldItem = poke.item || poke.held_item || "";
      const itemLabel = heldItem ? getItemTextEs(heldItem).es : "";

      return `
        <div class="pve-team-slot is-filled ${isLeader ? "is-team-leader" : ""} ${isInspected ? "is-inspecting" : ""}"
             data-team-slot="${slotIdx}" data-poke-idx="${pokeIdx}" draggable="true" role="button" tabindex="0">
          <div class="pve-slot-header">
            <span class="pve-slot-num">${slotLabel}</span>
            <div class="pve-slot-header-btns">
              ${!isLeader ? `<button type="button" class="btn-promote-slot" data-promote-slot="${slotIdx}" title="Mover al Slot 1 (Líder)">👑</button>` : ""}
              <button type="button" class="btn-remove-slot" data-remove-slot="${slotIdx}" title="Quitar Pokémon del equipo">✕</button>
            </div>
          </div>
          <div class="pve-slot-content">
            <img class="pve-slot-sprite" src="${showdownSprite}" alt="${escapeHtml(poke.name || poke.species)}"
              onerror="if (!this.dataset.fallback) { this.dataset.fallback = '1'; this.src = '${escapeHtml(fallbackSprite)}'; } else { this.style.visibility = 'hidden'; }" />
            <div class="pve-slot-info">
              <span class="pve-slot-name">${escapeHtml(poke.name || poke.species || "Pokémon")}</span>
              <div class="pve-slot-types">
                ${pokeTypes.map((t) => {
                  const bg = TYPE_COLORS[t.toLowerCase()] || "#64748b";
                  return `<span class="pve-type-mini" style="background-color: ${bg};">${escapeHtml(t.slice(0, 3))}</span>`;
                }).join("")}
              </div>
            </div>
          </div>
          <div class="pve-slot-meta-bar">
            <span class="pve-ev-chip ${evStateCls}" title="EVs asignados">EV ${evTotal}/${evCap}</span>
            ${itemLabel ? `<span class="pve-item-chip" title="${escapeHtml(itemLabel)}">🎒 ${escapeHtml(itemLabel)}</span>` : ""}
          </div>
        </div>
      `;
    }).join("");

    const activeCount = currentTeamSlots.filter((s) => s !== null).length;
    const badgeEl = overlay.querySelector("#pve-team-count-badge");
    if (badgeEl) {
      badgeEl.textContent = `${activeCount} / 6 Listos`;
      badgeEl.className = `pve-team-count-badge ${activeCount > 0 ? "has-pokemon" : ""}`;
    }

    renderFooterSummary();
    attachTeamSlotEvents();
  };

  const renderSourceBoxes = () => {
    const sourceGridEl = overlay.querySelector("#pve-source-grid");
    if (!sourceGridEl) return;

    const query = sourceSearchQuery.trim().toLowerCase();
    const boxPokemonEntries = allPokemon
      .map((poke, index) => ({ poke, index }))
      .filter(({ poke }) => {
        if (query) {
          const name = String(poke.name || poke.species || "").toLowerCase();
          return name.includes(query);
        }
        return (poke.box_id || boxes[0]?.id || "box-1") === activeBoxId;
      });

    if (boxPokemonEntries.length === 0) {
      sourceGridEl.innerHTML = `<div class="pve-empty-box-msg">${query ? "No se encontraron Pokémon." : "No hay Pokémon en esta caja."}</div>`;
      return;
    }

    sourceGridEl.innerHTML = boxPokemonEntries.map(({ poke, index }) => {
      const isAssigned = currentTeamSlots.includes(index);
      const assignedSlotIdx = isAssigned ? currentTeamSlots.indexOf(index) : -1;
      const showdownSprite = getShowdownSpriteUrl(poke);
      const fallbackSprite = poke.image_url || `https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/${poke.id || 1}.png`;
      const evTotal = sumEvs(getNormalizedEvs(poke, evCap));

      return `
        <div class="pve-source-poke ${isAssigned ? "is-assigned" : ""}" data-poke-idx="${index}" draggable="true" tabindex="0" role="button"
          title="${escapeHtml(poke.name)} — Clic para asignar o arrastra a la mini-caja">
          ${isAssigned ? `<span class="pve-assigned-badge">#${assignedSlotIdx + 1}</span>` : ""}
          ${evTotal > 0 ? `<span class="pve-source-ev-dot" title="${evTotal}/${evCap} EVs">${evTotal}</span>` : ""}
          <img class="pve-source-sprite" src="${showdownSprite}" alt="${escapeHtml(poke.name)}" loading="lazy"
            onerror="if (!this.dataset.fallback) { this.dataset.fallback = '1'; this.src = '${escapeHtml(fallbackSprite)}'; } else { this.style.visibility = 'hidden'; }" />
          <div class="pve-source-details">
            <span class="pve-source-name">${escapeHtml(poke.name || poke.species)}</span>
            <span class="pve-source-lvl">Lv. ${poke.level || yearLevelCap}</span>
          </div>
        </div>
      `;
    }).join("");

    attachSourcePokeEvents();
  };

  const renderInspector = () => {
    const container = overlay.querySelector("#pve-slot-inspector");
    if (!container) return;

    ensureDraftForInspected();
    const pokeIdx = currentTeamSlots[inspectedSlotIdx];
    const poke = pokeIdx !== null ? allPokemon[pokeIdx] : null;

    if (!poke) {
      container.innerHTML = `
        <div class="pve-inspector-empty">
          <div class="pve-inspector-empty-icon">⚡</div>
          <h4>Selecciona un Pokémon del equipo</h4>
          <p>Elige un Pokémon en tu mini-caja 2×3 para distribuir sus <strong>EVs</strong> (hasta ${evCap} en Año ${currentYear}), ajustar sus movimientos y equipar objetos.</p>
        </div>
      `;
      return;
    }

    const spriteUrl = getShowdownSpriteUrl(poke);
    const fallbackSprite = poke.image_url || `https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/${poke.id || 1}.png`;
    const typesHtml = (poke.types || []).map((t) => {
      const bg = TYPE_COLORS[t.toLowerCase()] || "#64748b";
      return `<span class="pve-type-mini" style="background-color:${bg};">${escapeHtml(t)}</span>`;
    }).join("");

    const natKey = String(poke.nature || "Hardy").trim().toLowerCase();
    const natInfo = NATURES_INFO[natKey] || { es: poke.nature || "Neutra", up: null, down: null };
    const abilityName = poke.ability || "—";
    const abilityEs = getAbilityTextEs(abilityName)?.es || abilityName;
    const heldItem = poke.item || poke.held_item || "";
    const heldItemEs = heldItem ? getItemTextEs(heldItem).es : "Sin objeto";
    const pokeLevel = Number(poke.level || yearLevelCap);

    let tabBodyHtml = "";

    if (inspectorTab === "evs") {
      const base = getBaseStats(poke);
      const real = calculateRealStats(poke, draftEvs, pokeLevel);
      const totalUsed = sumEvs(draftEvs);
      const remaining = Math.max(0, evCap - totalUsed);
      const pctUsed = Math.min(100, Math.round((totalUsed / Math.max(1, evCap)) * 100));
      const sliderMax = Math.min(MAX_EV_PER_STAT, evCap);

      const rowsHtml = EV_STATS.map((s) => {
        const val = draftEvs[s.key] || 0;
        const natCls = natInfo.up === s.key ? "nat-up" : (natInfo.down === s.key ? "nat-down" : "");
        const natMark = natInfo.up === s.key ? "▲" : (natInfo.down === s.key ? "▼" : "");
        return `
          <div class="pve-ev-row" data-ev-stat="${s.key}">
            <div class="pve-ev-stat-head">
              <span class="pve-ev-stat-name ${natCls}">${s.label}${natMark ? ` <em>${natMark}</em>` : ""}</span>
              <span class="pve-ev-stat-vals">
                <span class="pve-ev-base" title="Stat base">Base ${base[s.key]}</span>
                <span class="pve-ev-real" data-real-stat="${s.key}" title="Stat real en Lv. ${pokeLevel}">${real[s.key]}</span>
              </span>
            </div>
            <div class="pve-ev-controls">
              <button type="button" class="pve-ev-step-btn" data-ev-step="-4" data-stat="${s.key}" aria-label="Restar 4 EVs a ${s.label}">-4</button>
              <input type="range" class="pve-ev-slider" data-ev-slider="${s.key}"
                     min="0" max="${sliderMax}" step="4" value="${val}"
                     style="--ev-accent: ${s.color};" />
              <button type="button" class="pve-ev-step-btn" data-ev-step="4" data-stat="${s.key}" aria-label="Sumar 4 EVs a ${s.label}">+4</button>
              <input type="number" class="pve-ev-num-input" data-ev-input="${s.key}"
                     min="0" max="${sliderMax}" step="4" value="${val}" />
            </div>
          </div>
        `;
      }).join("");

      tabBodyHtml = `
        <div class="pve-ev-budget-box">
          <div class="pve-ev-budget-top">
            <span>⚡ Presupuesto EVs (Año ${currentYear})</span>
            <span id="pve-ev-budget-text"><strong>${totalUsed}</strong> / ${evCap} <small>(Restan ${remaining})</small></span>
          </div>
          <div class="pve-ev-budget-bar">
            <div class="pve-ev-budget-fill ${totalUsed >= evCap ? "is-max" : ""}" id="pve-ev-budget-fill" style="width:${pctUsed}%;"></div>
          </div>
        </div>

        <div class="pve-ev-presets">
          <button type="button" class="pve-ev-preset-btn" data-ev-preset="phys_sweeper">⚔️ Físico + Vel</button>
          <button type="button" class="pve-ev-preset-btn" data-ev-preset="spec_sweeper">✨ Esp. + Vel</button>
          <button type="button" class="pve-ev-preset-btn" data-ev-preset="phys_wall">🛡️ Tanque Fís.</button>
          <button type="button" class="pve-ev-preset-btn" data-ev-preset="spec_wall">🔮 Tanque Esp.</button>
          <button type="button" class="pve-ev-preset-btn" data-ev-preset="balanced">⚖️ Equilibrado</button>
          <button type="button" class="pve-ev-preset-btn is-reset" data-ev-preset="reset">🔄 0 EVs</button>
        </div>

        <div class="pve-ev-list">${rowsHtml}</div>

        <div class="pve-ev-save-bar">
          <span id="ev-save-feedback" class="pve-ev-save-feedback">${escapeHtml(saveFeedbackMsg)}</span>
          <button type="button" id="btn-save-pokemon-evs" class="btn btn-small ${evDirty ? "btn-primary" : "btn-secondary"}">
            ${evDirty ? "💾 Guardar EVs" : "✓ EVs al día"}
          </button>
        </div>
      `;
    } else if (inspectorTab === "moves") {
      const allowedMoves = (poke.level_up_moves || [])
        .filter((m) => Number(m.level || 0) <= yearLevelCap)
        .map((m) => m.name);
      const uniqueAllowed = Array.from(new Set(allowedMoves));
      const selectedMoves = Array.isArray(poke.selected_moves) ? poke.selected_moves.slice(0, 4) : [];

      tabBodyHtml = `
        <div class="pve-moves-header-info">
          <span>Movimientos equipados: <strong>${selectedMoves.length} / 4</strong></span>
          <span class="pve-moves-sub">Toca para activar o quitar (máx. 4)</span>
        </div>
        <div class="pve-moves-selected-pills">
          ${selectedMoves.length
            ? selectedMoves.map((mv) => {
                const info = getMoveTextEs(mv);
                return `<span class="pve-move-chip is-equipped" title="${escapeHtml(info.desc || mv)}">${escapeHtml(info.es)}${info.statsLabel ? ` <small>${escapeHtml(info.statsLabel)}</small>` : ""}</span>`;
              }).join("")
            : `<span class="pve-muted-msg">Usará movimientos por defecto de su tipo</span>`}
        </div>
        <div class="pve-moves-pool">
          ${uniqueAllowed.length
            ? uniqueAllowed.map((mv) => {
                const isSel = selectedMoves.includes(mv);
                const info = getMoveTextEs(mv);
                return `
                  <button type="button" class="pve-move-option ${isSel ? "is-selected" : ""}" data-toggle-move="${escapeHtml(mv)}" title="${escapeHtml(info.desc || mv)}">
                    <span class="pve-move-opt-name">${escapeHtml(info.es)}</span>
                    ${info.statsLabel ? `<span class="pve-move-opt-meta">${escapeHtml(info.statsLabel)}</span>` : ""}
                  </button>
                `;
              }).join("")
            : `<div class="pve-muted-msg">Este Pokémon no tiene movimientos de nivel cargados para editar.</div>`}
        </div>
      `;
    } else if (inspectorTab === "item") {
      const megaLocked = isMegaPokemon(poke);
      const availableItems = Object.entries(localItems).filter(([, qty]) => Number(qty || 0) > 0);
      tabBodyHtml = `
        <div class="pve-item-current-card">
          <div>
            <span class="pve-item-label">Objeto actual</span>
            <strong class="pve-item-name">${megaLocked ? "💎 Forma Mega (bloqueado)" : escapeHtml(heldItemEs)}</strong>
          </div>
          ${(!megaLocked && heldItem)
            ? `<button type="button" id="btn-inspector-remove-item" class="btn btn-small btn-secondary">Quitar</button>`
            : ""}
        </div>
        ${megaLocked
          ? `<div class="pve-muted-msg">Los Pokémon Mega ya llevan su Mega Piedra y no pueden equipar otro objeto.</div>`
          : `
            <div class="pve-item-bag-title">🎒 Mochila disponible</div>
            <div class="pve-item-bag-list">
              ${availableItems.length
                ? availableItems.map(([itemName, qty]) => {
                    const info = getItemTextEs(itemName);
                    return `
                      <button type="button" class="pve-bag-item-btn" data-equip-item="${escapeHtml(itemName)}" title="${escapeHtml(info.desc || itemName)}">
                        <span>${escapeHtml(info.es)}</span>
                        <span class="pve-bag-qty">x${qty}</span>
                      </button>
                    `;
                  }).join("")
                : `<div class="pve-muted-msg">No tienes objetos disponibles en tu mochila.</div>`}
            </div>
          `}
      `;
    }

    container.innerHTML = `
      <div class="pve-inspector-card">
        <div class="pve-inspector-head">
          <img class="pve-inspector-sprite" src="${spriteUrl}" alt="${escapeHtml(poke.name || poke.species)}"
            onerror="if (!this.dataset.fallback) { this.dataset.fallback = '1'; this.src = '${escapeHtml(fallbackSprite)}'; } else { this.style.visibility = 'hidden'; }" />
          <div class="pve-inspector-title-wrap">
            <div class="pve-inspector-name-row">
              <h4>${escapeHtml(poke.name || poke.species)}</h4>
              <span class="pve-inspector-slot-tag">${inspectedSlotIdx === 0 ? "👑 Slot 1" : `Slot ${inspectedSlotIdx + 1}`} · Lv. ${pokeLevel}</span>
            </div>
            <div class="pve-inspector-types">${typesHtml}</div>
            <div class="pve-inspector-meta">
              <span>🌿 ${escapeHtml(natInfo.es)}</span>
              <span>✨ ${escapeHtml(abilityEs)}</span>
            </div>
          </div>
        </div>

        <div class="pve-inspector-tabs" role="tablist">
          <button type="button" class="pve-insp-tab ${inspectorTab === "evs" ? "is-active" : ""}" data-insp-tab="evs">📊 EVs y Stats</button>
          <button type="button" class="pve-insp-tab ${inspectorTab === "moves" ? "is-active" : ""}" data-insp-tab="moves">⚔️ Movs (${(poke.selected_moves || []).length}/4)</button>
          <button type="button" class="pve-insp-tab ${inspectorTab === "item" ? "is-active" : ""}" data-insp-tab="item">🎒 Objeto</button>
        </div>

        <div class="pve-inspector-tab-body">
          ${tabBodyHtml}
        </div>
      </div>
    `;

    attachInspectorEvents(pokeIdx, poke);
  };

  const applyEvValue = (statKey, requestedVal, poke) => {
    if (!draftEvs) return;
    let val = Math.max(0, Math.min(MAX_EV_PER_STAT, parseInt(requestedVal || 0, 10) || 0));
    const otherTotal = sumEvs(draftEvs) - (draftEvs[statKey] || 0);
    const maxAllowed = Math.max(0, Math.min(MAX_EV_PER_STAT, evCap - otherTotal));
    if (val > maxAllowed) val = maxAllowed;
    if (draftEvs[statKey] === val) return;

    draftEvs[statKey] = val;
    evDirty = true;

    // Actualizar DOM en vivo sin reconstruir el panel entero (mantiene el arrastre del slider fluido)
    const slider = overlay.querySelector(`[data-ev-slider="${statKey}"]`);
    const numInput = overlay.querySelector(`[data-ev-input="${statKey}"]`);
    if (slider) slider.value = String(val);
    if (numInput) numInput.value = String(val);

    const pokeLevel = Number(poke.level || yearLevelCap);
    const real = calculateRealStats(poke, draftEvs, pokeLevel);
    const realEl = overlay.querySelector(`[data-real-stat="${statKey}"]`);
    if (realEl) realEl.textContent = String(real[statKey]);

    const totalUsed = sumEvs(draftEvs);
    const remaining = Math.max(0, evCap - totalUsed);
    const pctUsed = Math.min(100, Math.round((totalUsed / Math.max(1, evCap)) * 100));
    const budgetText = overlay.querySelector("#pve-ev-budget-text");
    const budgetFill = overlay.querySelector("#pve-ev-budget-fill");
    if (budgetText) budgetText.innerHTML = `<strong>${totalUsed}</strong> / ${evCap} <small>(Restan ${remaining})</small>`;
    if (budgetFill) {
      budgetFill.style.width = `${pctUsed}%`;
      budgetFill.classList.toggle("is-max", totalUsed >= evCap);
    }

    const saveBtn = overlay.querySelector("#btn-save-pokemon-evs");
    if (saveBtn) {
      saveBtn.textContent = "💾 Guardar EVs";
      saveBtn.className = "btn btn-small btn-primary";
    }

    // Actualizar el chip del slot en la mini-caja
    const slotChip = overlay.querySelector(`.pve-team-slot[data-team-slot="${inspectedSlotIdx}"] .pve-ev-chip`);
    if (slotChip) {
      slotChip.textContent = `EV ${totalUsed}/${evCap}`;
      slotChip.className = `pve-ev-chip ${totalUsed >= evCap - 2 ? "is-full" : (totalUsed > 0 ? "is-partial" : "is-zero")}`;
    }
    renderFooterSummary();
  };

  const attachInspectorEvents = (pokeIdx, poke) => {
    overlay.querySelectorAll(".pve-insp-tab").forEach((tabBtn) => {
      tabBtn.addEventListener("click", () => {
        persistDraftEvsIfDirty(false);
        inspectorTab = tabBtn.dataset.inspTab || "evs";
        renderInspector();
      });
    });

    if (inspectorTab === "evs") {
      overlay.querySelectorAll(".pve-ev-slider").forEach((slider) => {
        const statKey = slider.dataset.evSlider;
        slider.addEventListener("input", () => applyEvValue(statKey, slider.value, poke));
      });

      overlay.querySelectorAll(".pve-ev-num-input").forEach((inp) => {
        const statKey = inp.dataset.evInput;
        inp.addEventListener("change", () => applyEvValue(statKey, inp.value, poke));
      });

      overlay.querySelectorAll(".pve-ev-step-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          const statKey = btn.dataset.stat;
          const delta = parseInt(btn.dataset.evStep || "0", 10);
          applyEvValue(statKey, (draftEvs?.[statKey] || 0) + delta, poke);
        });
      });

      overlay.querySelectorAll(".pve-ev-preset-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          const preset = btn.dataset.evPreset;
          draftEvs = buildPresetEvSpread(preset, evCap);
          evDirty = true;
          renderTeamGrid();
          renderInspector();
        });
      });

      const saveBtn = overlay.querySelector("#btn-save-pokemon-evs");
      if (saveBtn) {
        saveBtn.addEventListener("click", () => {
          evDirty = true;
          persistDraftEvsIfDirty(true);
          renderTeamGrid();
          renderSourceBoxes();
          renderInspector();
        });
      }
    } else if (inspectorTab === "moves") {
      overlay.querySelectorAll("[data-toggle-move]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const mvName = btn.dataset.toggleMove;
          if (!mvName) return;
          const current = Array.isArray(poke.selected_moves) ? [...poke.selected_moves] : [];
          const idx = current.indexOf(mvName);
          if (idx !== -1) {
            if (current.length <= 1) return; // Mantener al menos 1 movimiento
            current.splice(idx, 1);
          } else {
            if (current.length >= 4) {
              current.shift();
            }
            current.push(mvName);
          }
          poke.selected_moves = current;
          if (sessionClient && typeof sessionClient.send === "function") {
            sessionClient.send({
              action: "subasta_select_moves",
              poke_index: pokeIdx,
              selected_moves: current,
            });
          }
          renderInspector();
        });
      });
    } else if (inspectorTab === "item") {
      const btnRem = overlay.querySelector("#btn-inspector-remove-item");
      if (btnRem) {
        btnRem.addEventListener("click", () => {
          const prevItem = poke.item || poke.held_item;
          if (!prevItem) return;
          poke.item = null;
          poke.held_item = null;
          localItems[prevItem] = (Number(localItems[prevItem] || 0)) + 1;
          if (sessionClient && typeof sessionClient.send === "function") {
            sessionClient.send({ action: "subasta_item_remove", poke_index: pokeIdx });
          }
          renderTeamGrid();
          renderInspector();
        });
      }

      overlay.querySelectorAll("[data-equip-item]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const itemName = btn.dataset.equipItem;
          if (!itemName || Number(localItems[itemName] || 0) <= 0) return;
          const prevItem = poke.item || poke.held_item;
          if (prevItem) {
            localItems[prevItem] = (Number(localItems[prevItem] || 0)) + 1;
          }
          localItems[itemName] = Math.max(0, Number(localItems[itemName] || 0) - 1);
          poke.item = itemName;
          poke.held_item = itemName;
          if (sessionClient && typeof sessionClient.send === "function") {
            sessionClient.send({ action: "subasta_item_assign", poke_index: pokeIdx, item_name: itemName });
          }
          renderTeamGrid();
          renderInspector();
        });
      });
    }
  };

  const assignToSlot = (sourcePokeIdx, targetSlotIdx) => {
    if (typeof sourcePokeIdx !== "number" || targetSlotIdx < 0 || targetSlotIdx > 5) return;
    persistDraftEvsIfDirty(false);

    const existingSlot = currentTeamSlots.indexOf(sourcePokeIdx);
    const prevInTarget = currentTeamSlots[targetSlotIdx];

    if (existingSlot !== -1) {
      currentTeamSlots[existingSlot] = prevInTarget;
    }
    currentTeamSlots[targetSlotIdx] = sourcePokeIdx;
    inspectedSlotIdx = targetSlotIdx;

    renderTeamGrid();
    renderSourceBoxes();
    renderInspector();
  };

  const toggleFromSource = (pokeIdx) => {
    persistDraftEvsIfDirty(false);
    const existingSlot = currentTeamSlots.indexOf(pokeIdx);
    if (existingSlot !== -1) {
      currentTeamSlots[existingSlot] = null;
      if (inspectedSlotIdx === existingSlot) {
        const nextFilled = currentTeamSlots.findIndex((s) => s !== null);
        inspectedSlotIdx = nextFilled !== -1 ? nextFilled : 0;
      }
    } else {
      const firstFreeSlot = currentTeamSlots.findIndex((s) => s === null);
      const targetSlot = firstFreeSlot !== -1 ? firstFreeSlot : 5;
      currentTeamSlots[targetSlot] = pokeIdx;
      inspectedSlotIdx = targetSlot;
    }
    renderTeamGrid();
    renderSourceBoxes();
    renderInspector();
  };

  let draggingPokeIdx = null;
  let draggingFromSlot = null;
  let dragGhost = null;

  const clearDragHighlights = () => {
    overlay.querySelectorAll(".pve-team-slot.drop-hover").forEach((el) => el.classList.remove("drop-hover"));
  };

  const attachTeamSlotEvents = () => {
    overlay.querySelectorAll(".btn-remove-slot").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        persistDraftEvsIfDirty(false);
        const slotIdx = Number(btn.dataset.removeSlot);
        if (!isNaN(slotIdx) && slotIdx >= 0 && slotIdx <= 5) {
          currentTeamSlots[slotIdx] = null;
          if (inspectedSlotIdx === slotIdx) {
            const nextFilled = currentTeamSlots.findIndex((s) => s !== null);
            inspectedSlotIdx = nextFilled !== -1 ? nextFilled : 0;
          }
          renderTeamGrid();
          renderSourceBoxes();
          renderInspector();
        }
      });
    });

    overlay.querySelectorAll(".btn-promote-slot").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const slotIdx = Number(btn.dataset.promoteSlot);
        if (!isNaN(slotIdx) && slotIdx > 0 && slotIdx <= 5 && currentTeamSlots[slotIdx] !== null) {
          assignToSlot(currentTeamSlots[slotIdx], 0);
        }
      });
    });

    overlay.querySelectorAll(".pve-team-slot").forEach((slotEl) => {
      const slotIdx = Number(slotEl.dataset.teamSlot);

      slotEl.addEventListener("click", (e) => {
        if (e.target.closest(".btn-remove-slot") || e.target.closest(".btn-promote-slot")) return;
        selectInspectedSlot(slotIdx);
      });

      slotEl.addEventListener("dragstart", (e) => {
        const pokeIdx = Number(slotEl.dataset.pokeIdx);
        if (!isNaN(pokeIdx)) {
          draggingPokeIdx = pokeIdx;
          draggingFromSlot = slotIdx;
          e.dataTransfer.setData("text/plain", String(pokeIdx));
          e.dataTransfer.effectAllowed = "move";
        }
      });

      slotEl.addEventListener("dragover", (e) => {
        e.preventDefault();
        e.dataTransfer.dropEffect = "move";
        slotEl.classList.add("drop-hover");
      });

      slotEl.addEventListener("dragleave", () => {
        slotEl.classList.remove("drop-hover");
      });

      slotEl.addEventListener("drop", (e) => {
        e.preventDefault();
        slotEl.classList.remove("drop-hover");
        const idx = draggingPokeIdx !== null ? draggingPokeIdx : Number(e.dataTransfer.getData("text/plain"));
        if (!isNaN(idx) && allPokemon[idx]) {
          assignToSlot(idx, slotIdx);
        }
        draggingPokeIdx = null;
        draggingFromSlot = null;
      });

      let pointerStartX = 0;
      let pointerStartY = 0;
      let isDraggingPointer = false;

      slotEl.addEventListener("pointerdown", (e) => {
        if (e.target.closest(".btn-remove-slot") || e.target.closest(".btn-promote-slot")) return;
        const pokeIdx = Number(slotEl.dataset.pokeIdx);
        if (isNaN(pokeIdx)) return;

        pointerStartX = e.clientX;
        pointerStartY = e.clientY;
        isDraggingPointer = false;
        draggingPokeIdx = pokeIdx;
        draggingFromSlot = slotIdx;

        const onPointerMove = (ev) => {
          const dist = Math.hypot(ev.clientX - pointerStartX, ev.clientY - pointerStartY);
          if (dist > 10 && !isDraggingPointer) {
            isDraggingPointer = true;
            dragGhost = slotEl.cloneNode(true);
            dragGhost.className = "pve-drag-ghost";
            dragGhost.style.left = `${ev.clientX}px`;
            dragGhost.style.top = `${ev.clientY}px`;
            document.body.appendChild(dragGhost);
          }
          if (isDraggingPointer && dragGhost) {
            dragGhost.style.left = `${ev.clientX}px`;
            dragGhost.style.top = `${ev.clientY}px`;
            clearDragHighlights();
            const target = document.elementFromPoint(ev.clientX, ev.clientY)?.closest(".pve-team-slot");
            if (target) target.classList.add("drop-hover");
          }
        };

        const onPointerUp = (ev) => {
          window.removeEventListener("pointermove", onPointerMove);
          window.removeEventListener("pointerup", onPointerUp);
          window.removeEventListener("pointercancel", onPointerUp);
          if (dragGhost) {
            dragGhost.remove();
            dragGhost = null;
          }
          clearDragHighlights();

          if (isDraggingPointer) {
            const target = document.elementFromPoint(ev.clientX, ev.clientY)?.closest(".pve-team-slot");
            if (target) {
              const targetSlot = Number(target.dataset.teamSlot);
              if (!isNaN(targetSlot)) {
                assignToSlot(draggingPokeIdx, targetSlot);
              }
            }
          }
          draggingPokeIdx = null;
          draggingFromSlot = null;
        };

        window.addEventListener("pointermove", onPointerMove);
        window.addEventListener("pointerup", onPointerUp);
        window.addEventListener("pointercancel", onPointerUp);
      });
    });
  };

  const attachSourcePokeEvents = () => {
    overlay.querySelectorAll(".pve-source-poke").forEach((pokeEl) => {
      const pokeIdx = Number(pokeEl.dataset.pokeIdx);

      pokeEl.addEventListener("click", () => {
        toggleFromSource(pokeIdx);
      });

      pokeEl.addEventListener("dragstart", (e) => {
        draggingPokeIdx = pokeIdx;
        draggingFromSlot = null;
        e.dataTransfer.setData("text/plain", String(pokeIdx));
        e.dataTransfer.effectAllowed = "copyMove";
      });

      let pointerStartX = 0;
      let pointerStartY = 0;
      let isDraggingPointer = false;

      pokeEl.addEventListener("pointerdown", (e) => {
        pointerStartX = e.clientX;
        pointerStartY = e.clientY;
        isDraggingPointer = false;
        draggingPokeIdx = pokeIdx;
        draggingFromSlot = null;

        const onPointerMove = (ev) => {
          const dist = Math.hypot(ev.clientX - pointerStartX, ev.clientY - pointerStartY);
          if (dist > 10 && !isDraggingPointer) {
            isDraggingPointer = true;
            dragGhost = pokeEl.cloneNode(true);
            dragGhost.className = "pve-drag-ghost";
            dragGhost.style.left = `${ev.clientX}px`;
            dragGhost.style.top = `${ev.clientY}px`;
            document.body.appendChild(dragGhost);
          }
          if (isDraggingPointer && dragGhost) {
            dragGhost.style.left = `${ev.clientX}px`;
            dragGhost.style.top = `${ev.clientY}px`;
            clearDragHighlights();
            const target = document.elementFromPoint(ev.clientX, ev.clientY)?.closest(".pve-team-slot");
            if (target) target.classList.add("drop-hover");
          }
        };

        const onPointerUp = (ev) => {
          window.removeEventListener("pointermove", onPointerMove);
          window.removeEventListener("pointerup", onPointerUp);
          window.removeEventListener("pointercancel", onPointerUp);
          if (dragGhost) {
            dragGhost.remove();
            dragGhost = null;
          }
          clearDragHighlights();

          if (isDraggingPointer) {
            const target = document.elementFromPoint(ev.clientX, ev.clientY)?.closest(".pve-team-slot");
            if (target) {
              const targetSlot = Number(target.dataset.teamSlot);
              if (!isNaN(targetSlot)) {
                assignToSlot(draggingPokeIdx, targetSlot);
              }
            }
          }
          draggingPokeIdx = null;
        };

        window.addEventListener("pointermove", onPointerMove);
        window.addEventListener("pointerup", onPointerUp);
        window.addEventListener("pointercancel", onPointerUp);
      });
    });
  };

  // Botones rápidos de autollenar y vaciar
  overlay.querySelector("#btn-team-autofill")?.addEventListener("click", () => {
    persistDraftEvsIfDirty(false);
    const assigned = new Set(currentTeamSlots.filter((s) => s !== null));
    for (let s = 0; s < 6; s++) {
      if (currentTeamSlots[s] === null) {
        const nextFreePoke = allPokemon.findIndex((_, idx) => !assigned.has(idx));
        if (nextFreePoke !== -1) {
          currentTeamSlots[s] = nextFreePoke;
          assigned.add(nextFreePoke);
        }
      }
    }
    if (currentTeamSlots[inspectedSlotIdx] === null) {
      inspectedSlotIdx = 0;
    }
    renderTeamGrid();
    renderSourceBoxes();
    renderInspector();
  });

  overlay.querySelector("#btn-team-clear")?.addEventListener("click", () => {
    persistDraftEvsIfDirty(false);
    for (let s = 0; s < 6; s++) {
      currentTeamSlots[s] = null;
    }
    inspectedSlotIdx = 0;
    renderTeamGrid();
    renderSourceBoxes();
    renderInspector();
  });

  // Buscador de cajas
  overlay.querySelector("#pve-source-search")?.addEventListener("input", (e) => {
    sourceSearchQuery = e.target.value || "";
    renderSourceBoxes();
  });

  // Cambio de pestaña de cajas de origen
  overlay.querySelectorAll(".pve-box-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      const boxId = tab.dataset.boxId;
      if (boxId && boxId !== activeBoxId) {
        activeBoxId = boxId;
        overlay.querySelectorAll(".pve-box-tab").forEach((t) => t.classList.toggle("is-active", t.dataset.boxId === boxId));
        renderSourceBoxes();
      }
    });
  });

  // Selector de Preset Rival
  const selectPresetEl = overlay.querySelector("#select-modal-preset");
  if (selectPresetEl) {
    selectPresetEl.addEventListener("change", () => {
      selectedPreset = selectPresetEl.value;
    });
  }

  // Cierre del modal
  const closeModal = () => {
    persistDraftEvsIfDirty(false);
    overlay.classList.add("closing");
    setTimeout(() => overlay.remove(), 200);
  };

  overlay.querySelector(".btn-close-builder")?.addEventListener("click", closeModal);
  overlay.querySelector("#btn-builder-cancel")?.addEventListener("click", closeModal);
  overlay.addEventListener("click", (e) => {
    if (e.target === overlay) closeModal();
  });

  // Botón Lanzar Batalla / Guardar Alineación PvP
  overlay.querySelector("#btn-builder-launch")?.addEventListener("click", () => {
    persistDraftEvsIfDirty(false);

    const selectedIndices = currentTeamSlots.filter((idx) => idx !== null);
    const requiredCount = isPvp ? Math.min(6, allPokemon.length) : 1;
    if (selectedIndices.length < requiredCount) {
      alert(
        isPvp
          ? `Debes seleccionar ${requiredCount} Pokémon en tu alineación para el torneo.`
          : "Debes seleccionar al menos 1 Pokémon en la mini-caja para combatir."
      );
      return;
    }

    try {
      localStorage.setItem(storageKey, JSON.stringify(currentTeamSlots));
    } catch (e) {
      console.warn(`Error guardando ${storageKey}:`, e);
    }

    if (isPvp) {
      if (typeof onConfirm === "function") {
        onConfirm(selectedIndices);
      }
      closeModal();
      return;
    }

    const finalTeam = selectedIndices.map((idx) => {
      const p = allPokemon[idx];
      return {
        ...p,
        evs: getNormalizedEvs(p, evCap),
      };
    });
    const setup = {
      preset_id: selectedPreset || "brock-rock",
      year: currentYear,
      player_team: finalTeam,
      return_url: window.location.href,
    };

    try {
      sessionStorage.setItem("pve_setup", JSON.stringify(setup));
    } catch (e) {
      console.warn("Error guardando pve_setup:", e);
    }

    window.location.href = "pve_battle.html";
  });

  // Render inicial
  ensureDraftForInspected();
  renderTeamGrid();
  renderSourceBoxes();
  renderInspector();
}
