/**
 * frontend/modes/subasta_pokemon/subasta_pvp_battle_overlay.js
 * Overlay Full-Screen de Combate PvP en vivo:
 * - Team Preview abierto (6 especies visibles, elección secreta de Líder)
 * - Combate 6v6 simultáneo con espera de rival y botón de cambiar jugada
 * - Modo Espectador sin spoilers (sin movesets, stats ocultos ni banca sin revelar)
 */

import { getMoveTextEs, getAbilityTextEs, getItemTextEs } from "../../js/showdown_text_es.js";
import {
  getMoveEffectivenessInfo,
  resolveBattleSpriteUrl,
  resolveBattleSpriteFallbackUrl,
} from "../../js/battle_helpers.js";

const TYPE_COLORS = {
  Normal: "#94a3b8", Fire: "#ea580c", Water: "#0284c7", Grass: "#16a34a",
  Electric: "#ca8a04", Ice: "#0891b2", Fighting: "#b91c1c", Poison: "#9333ea",
  Ground: "#d97706", Flying: "#7c3aed", Psychic: "#db2777", Bug: "#65a30d",
  Rock: "#78716c", Ghost: "#6b21a8", Dragon: "#4f46e5", Steel: "#64748b",
  Dark: "#334155", Fairy: "#e11d48"
};

const TYPE_LABELS_ES = {
  Normal: "Normal", Fire: "Fuego", Water: "Agua", Grass: "Planta",
  Electric: "Eléctrico", Ice: "Hielo", Fighting: "Lucha", Poison: "Veneno",
  Ground: "Tierra", Flying: "Volador", Psychic: "Psíquico", Bug: "Bicho",
  Rock: "Roca", Ghost: "Fantasma", Dragon: "Dragón", Steel: "Acero",
  Dark: "Siniestro", Fairy: "Hada", Stellar: "Astral"
};

const NATURE_INFO_ES = {
  hardy: { es: "Fuerte", up: null, down: null },
  docile: { es: "Dócil", up: null, down: null },
  serious: { es: "Seria", up: null, down: null },
  bashful: { es: "Tímida", up: null, down: null },
  quirky: { es: "Rara", up: null, down: null },
  lonely: { es: "Huraña", up: "atk", down: "def" },
  brave: { es: "Audaz", up: "atk", down: "spe" },
  adamant: { es: "Firme", up: "atk", down: "spa" },
  naughty: { es: "Pícara", up: "atk", down: "spd" },
  bold: { es: "Osada", up: "def", down: "atk" },
  relaxed: { es: "Plácida", up: "def", down: "spe" },
  impish: { es: "Agitada", up: "def", down: "spa" },
  lax: { es: "Floja", up: "def", down: "spd" },
  timid: { es: "Miedosa", up: "spe", down: "atk" },
  hasty: { es: "Activa", up: "spe", down: "def" },
  jolly: { es: "Alegre", up: "spe", down: "spa" },
  naive: { es: "Ingenua", up: "spe", down: "spd" },
  modest: { es: "Modesta", up: "spa", down: "atk" },
  mild: { es: "Afable", up: "spa", down: "def" },
  quiet: { es: "Mansa", up: "spa", down: "spe" },
  rash: { es: "Alocada", up: "spa", down: "spd" },
  calm: { es: "Serena", up: "spd", down: "atk" },
  gentle: { es: "Amable", up: "spd", down: "def" },
  sassy: { es: "Grosera", up: "spd", down: "spe" },
  careful: { es: "Cauta", up: "spd", down: "spa" },
};

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[char]);
}

function getBoostMult(stage) {
  const s = Math.max(-6, Math.min(6, Number(stage || 0)));
  return s >= 0 ? (2 + s) / 2 : 2 / (2 - s);
}

export class PvpBattleOverlayController {
  constructor() {
    this.sessionClient = null;
    this.overlay = null;
    this.matchId = null;
    this.viewerRole = null;
    this.phaseStatus = null;
    this.state = null;
    this.lastPayload = null;
    this.selectedLeadSlot = 0;
    this.wantsMega = false;
    this.isAnimating = false;
    this._updateQueue = Promise.resolve();
    this._arenaInitializedForMatch = null;
    this.dom = {};
  }

  isOpen() {
    return Boolean(this.overlay && document.body.contains(this.overlay));
  }

  setSessionClient(sessionClient) {
    this.sessionClient = sessionClient;
  }

  _ensureOverlayMounted() {
    if (this.overlay && document.body.contains(this.overlay)) return;
    document.getElementById("pvp-battle-overlay")?.remove();

    const el = document.createElement("div");
    el.id = "pvp-battle-overlay";
    el.className = "pvp-battle-overlay";
    el.setAttribute("role", "dialog");
    el.setAttribute("aria-modal", "true");
    document.body.appendChild(el);
    document.body.style.overflow = "hidden";
    this.overlay = el;
    this._arenaInitializedForMatch = null;
  }

  close() {
    if (this.viewerRole === "spectator" && this.matchId && this.sessionClient) {
      this.sessionClient.send({
        action: "subasta_pvp_close_spectate",
        match_id: this.matchId,
      });
    }
    if (this.overlay) {
      this.overlay.remove();
      this.overlay = null;
    }
    document.body.style.overflow = "";
    this.matchId = null;
    this.viewerRole = null;
    this.phaseStatus = null;
    this.state = null;
    this.lastPayload = null;
    this.wantsMega = false;
    this.isAnimating = false;
    this._arenaInitializedForMatch = null;
    this.dom = {};
  }

  handleServerUpdate(payload, sessionClient) {
    if (sessionClient) this.sessionClient = sessionClient;
    if (!payload || !payload.match_id) return;

    this._ensureOverlayMounted();

    if (this.matchId !== payload.match_id) {
      this.matchId = payload.match_id;
      this.selectedLeadSlot = 0;
      this.wantsMega = false;
      this.state = null;
      this._arenaInitializedForMatch = null;
    }

    this.viewerRole = payload.viewer_role;
    this.phaseStatus = payload.phase_status;
    this.lastPayload = payload;

    this._updateQueue = this._updateQueue
      .then(() => this._applyPayload(payload))
      .catch((err) => console.error("Error procesando actualización PvP:", err));
  }

  async _applyPayload(payload) {
    if (!this.isOpen() || this.matchId !== payload.match_id) return;

    if (payload.phase_status === "team_preview") {
      this._arenaInitializedForMatch = null;
      this._renderTeamPreview(payload);
      return;
    }

    // Batalla activa o completada
    if (this._arenaInitializedForMatch !== payload.match_id) {
      this._mountBattleArenaDom(payload);
      this._arenaInitializedForMatch = payload.match_id;
    }

    const events = Array.isArray(payload.events) ? payload.events : [];
    if (events.length > 0 && this.state) {
      this.isAnimating = true;
      this._syncControlsState(payload);
      await this.playEvents(events);
      this.isAnimating = false;
    }

    this.state = payload.state;
    this.wantsMega = false;
    if (this.dom.btnToggleMega) {
      this.dom.btnToggleMega.classList.remove("active");
      this.dom.btnToggleMega.textContent = "⚡ Mega";
    }

    this._renderBattleState(payload);

    if (events.length === 0 && payload.state?.turn === 1 && payload.battle_status === "in_progress") {
      const vsText = this.viewerRole === "spectator"
        ? `¡Comienza el duelo entre ${payload.p1_name} y ${payload.p2_name}!`
        : `¡El combate contra ${payload.state?.top_label || "el rival"} ha comenzado!`;
      this.setDialog(vsText);
    }

    if (payload.battle_status === "waiting_my_switch" && !payload.my_action_submitted) {
      this.setDialog("Tu Pokémon cayó. ¡Debes enviar un reemplazo!");
      this.openBenchSheet(true);
    }

    if (payload.phase_status === "completed" || ["won", "lost", "completed"].includes(payload.battle_status)) {
      this._showEndModal(payload);
    }
  }

  _getSpriteUrl(poke) {
    return resolveBattleSpriteUrl(poke);
  }

  _renderTeamPreview(payload) {
    const tp = payload.team_preview || {};
    const isSpec = payload.viewer_role === "spectator";
    const ownTeam = tp.own_team || [];
    const oppTeam = tp.opponent_team || [];
    const myReady = Boolean(payload.my_ready);

    if (this.selectedLeadSlot >= ownTeam.length) {
      this.selectedLeadSlot = 0;
    }

    const renderPublicCard = (p) => `
      <div class="pvp-tp-card is-public">
        <img src="${escapeHtml(this._getSpriteUrl(p))}" alt="${escapeHtml(p.species)}"
          onerror="this.src='https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/poke-ball.png'" />
        <span class="pvp-tp-name">${escapeHtml(p.species)}</span>
        <span class="pvp-tp-lvl">Nv.${p.level || 50}</span>
      </div>
    `;

    const renderOwnSelectableCard = (p, idx) => {
      const isSelected = idx === this.selectedLeadSlot;
      const typesHtml = (p.types || []).map((t) =>
        `<span class="type-badge" style="background:${TYPE_COLORS[t] || "#64748b"};">${escapeHtml(TYPE_LABELS_ES[t] || t)}</span>`
      ).join("");
      return `
        <button type="button" class="pvp-tp-card is-selectable ${isSelected ? "is-selected" : ""}" data-lead-slot="${idx}" ${myReady ? "disabled" : ""}>
          ${isSelected ? `<span class="pvp-tp-leader-badge">👑 Líder</span>` : ""}
          <img src="${escapeHtml(this._getSpriteUrl(p))}" alt="${escapeHtml(p.species)}"
            onerror="this.src='https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/poke-ball.png'" />
          <span class="pvp-tp-name">${escapeHtml(p.species)}</span>
          <span class="pvp-tp-lvl">Nv.${p.level || 50}</span>
          <div class="type-tags" style="justify-content:center; margin-top:2px;">${typesHtml}</div>
        </button>
      `;
    };

    this.overlay.innerHTML = `
      <header class="pvp-overlay-header">
        <button type="button" id="btn-pvp-exit" class="pvp-btn-back">← Torneo</button>
        <div class="pvp-battle-title">
          ${isSpec ? `<span class="pvp-spec-pill">👁️ ESPECTADOR</span>` : `<span>⚔️ Team Preview</span>`}
          <span>${escapeHtml(payload.p1_name)} vs ${escapeHtml(payload.p2_name)}</span>
        </div>
      </header>

      <main class="pvp-tp-container">
        <section class="pvp-tp-panel">
          <div class="pvp-tp-section-title">
            <span>${escapeHtml(tp.top_label || "Rival")}</span>
            <span class="badge ${(payload.viewer_role === "p1" ? payload.p2_ready : payload.p1_ready) ? "badge-success" : "badge-muted"}">
              ${(payload.viewer_role === "p1" ? payload.p2_ready : payload.p1_ready) ? "✅ Listo" : "⏳ Eligiendo..."}
            </span>
          </div>
          <div class="pvp-tp-grid">
            ${oppTeam.map(renderPublicCard).join("")}
          </div>
        </section>

        <section class="pvp-tp-panel">
          <div class="pvp-tp-section-title">
            <span>${isSpec ? escapeHtml(tp.bottom_label || payload.p1_name) : "👑 Elige tu líder"}</span>
            ${isSpec ? `
              <span class="badge ${payload.p1_ready ? "badge-success" : "badge-muted"}">
                ${payload.p1_ready ? "✅ Listo" : "⏳ Eligiendo..."}
              </span>
            ` : myReady ? `
              <span class="badge badge-success">✅ Confirmado</span>
            ` : ""}
          </div>
          <div class="pvp-tp-grid">
            ${isSpec
              ? ownTeam.map(renderPublicCard).join("")
              : ownTeam.map((p, i) => renderOwnSelectableCard(p, i)).join("")}
          </div>
        </section>

        <div class="pvp-tp-footer">
          ${isSpec ? `
            <p class="pvp-tp-wait-msg">👁️ Eligiendo líderes...</p>
          ` : myReady ? `
            <p class="pvp-tp-wait-msg">⏳ Líder: <strong>${escapeHtml(ownTeam[this.selectedLeadSlot]?.species || "tu líder")}</strong> · Esperando rival...</p>
          ` : `
            <button type="button" id="btn-pvp-confirm-lead" class="btn btn-primary btn-large">
              Confirmar: ${escapeHtml(ownTeam[this.selectedLeadSlot]?.species || "este Pokémon")}
            </button>
          `}
        </div>
      </main>
    `;

    this.overlay.querySelector("#btn-pvp-exit")?.addEventListener("click", () => this.close());
    this.overlay.querySelectorAll("[data-lead-slot]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (myReady) return;
        this.selectedLeadSlot = Number(btn.dataset.leadSlot);
        this._renderTeamPreview(payload);
      });
    });
    this.overlay.querySelector("#btn-pvp-confirm-lead")?.addEventListener("click", () => {
      if (!this.sessionClient || myReady) return;
      this.sessionClient.send({
        action: "subasta_pvp_select_lead",
        match_id: this.matchId,
        slot_index: this.selectedLeadSlot,
      });
    });
  }

  _mountBattleArenaDom(payload) {
    const isSpec = payload.viewer_role === "spectator";
    const bottomLabel = payload.state?.bottom_label || payload.p1_name;
    const topLabel = payload.state?.top_label || payload.p2_name;

    this.overlay.innerHTML = `
      <header class="pvp-overlay-header">
        <button type="button" id="pvp-btn-exit" class="pvp-btn-back">← Torneo</button>
        <div class="pvp-battle-title">
          ${isSpec ? `<span class="pvp-spec-pill">👁️ ESPECTADOR</span>` : `<span>⚔️</span>`}
          <span id="pvp-txt-trainer-name">${isSpec ? `${escapeHtml(payload.p1_name)} vs ${escapeHtml(payload.p2_name)}` : escapeHtml(topLabel)}</span>
        </div>
        <div id="pvp-txt-turn" class="pvp-turn-badge">Turno 1</div>
      </header>

      <main class="pvp-battle-container">
        <section class="pvp-battle-arena">
          <div id="pvp-box-field-badges" class="field-badges-bar"></div>

          <div class="side-zone ai-side">
            <div id="pvp-wrap-ai-sprite" class="sprite-container" title="Mantén presionado para inspeccionar">
              <img id="pvp-img-ai-sprite" class="poke-sprite" src="" alt="Rival" draggable="false" />
            </div>
            <div class="poke-info-card">
              ${isSpec ? `<div class="poke-trainer-tag">${escapeHtml(topLabel)}</div>` : ""}
              <div class="poke-header">
                <span id="pvp-txt-ai-name" class="poke-name">---</span>
                <span id="pvp-txt-ai-lvl" class="poke-level">Lv. 50</span>
              </div>
              <div id="pvp-box-ai-types" class="type-tags"></div>
              <div class="hp-bar-outer"><div id="pvp-bar-ai-hp" class="hp-bar-inner"></div></div>
              <div class="hp-text">
                <span id="pvp-txt-ai-hp">100%</span>
                <span id="pvp-badge-ai-status"></span>
              </div>
              <div id="pvp-box-ai-meta" class="poke-meta-row"></div>
              <div id="pvp-box-ai-modifiers" class="modifiers-row"></div>
            </div>
          </div>

          <div class="side-zone player-side">
            <div id="pvp-wrap-player-sprite" class="sprite-container" title="Mantén presionado para ver stats">
              <img id="pvp-img-player-sprite" class="poke-sprite" src="" alt="Jugador" draggable="false" />
            </div>
            <div class="poke-info-card">
              ${isSpec ? `<div class="poke-trainer-tag">${escapeHtml(bottomLabel)}</div>` : ""}
              <div class="poke-header">
                <span id="pvp-txt-player-name" class="poke-name">---</span>
                <span id="pvp-txt-player-lvl" class="poke-level">Lv. 50</span>
              </div>
              <div id="pvp-box-player-types" class="type-tags"></div>
              <div class="hp-bar-outer"><div id="pvp-bar-player-hp" class="hp-bar-inner"></div></div>
              <div class="hp-text">
                <span id="pvp-txt-player-hp">---</span>
                <span id="pvp-badge-player-status"></span>
              </div>
              <div id="pvp-box-player-meta" class="poke-meta-row"></div>
              <div id="pvp-box-player-modifiers" class="modifiers-row"></div>
            </div>
          </div>
        </section>

        <div id="pvp-box-dialog" class="dialog-box">Preparando arena de combate...</div>

        <div id="pvp-waiting-banner" class="pvp-waiting-banner hidden"></div>

        <section class="controls-panel" id="pvp-controls-panel">
          ${isSpec ? `
            <div id="pvp-spectator-bar" class="pvp-spectator-bar"></div>
          ` : `
            <div id="pvp-moves-grid" class="moves-grid"></div>
            <div class="action-bar">
              <button type="button" id="pvp-btn-toggle-mega" class="btn-action btn-mega" style="display: none;">⚡ Mega</button>
              <button type="button" id="pvp-btn-open-switch" class="btn-action">🔄 Cambiar</button>
              <button type="button" id="pvp-btn-surrender" class="btn-action" style="max-width: 96px; color: #f87171;">Rendirse</button>
            </div>
          `}

          <div class="teams-overview-bar">
            <div class="team-minis-side player-team-minis">
              <span class="team-minis-label">${escapeHtml(bottomLabel)}</span>
              <div id="pvp-team-icons-player" class="team-minis-row"></div>
            </div>
            <div class="team-minis-divider">VS</div>
            <div class="team-minis-side ai-team-minis">
              <span class="team-minis-label">${escapeHtml(topLabel)}</span>
              <div id="pvp-team-icons-ai" class="team-minis-row"></div>
            </div>
          </div>

          <details class="battle-log-details" id="pvp-details-battle-log">
            <summary class="battle-log-summary">📋 Registro</summary>
            <div id="pvp-box-battle-log" class="battle-log-panel"></div>
          </details>
        </section>
      </main>

      <div id="pvp-sheet-switch" class="bottom-sheet">
        <div class="sheet-content">
          <div class="sheet-header">
            <span class="sheet-title">Cambiar Pokémon</span>
            <button type="button" id="pvp-btn-close-sheet" class="btn-close-sheet">&times;</button>
          </div>
          <div id="pvp-box-bench-list" class="bench-list"></div>
        </div>
      </div>

      <div id="pvp-stats-inspector" class="stats-inspector-overlay" aria-hidden="true">
        <div id="pvp-stats-inspector-card" class="stats-inspector-card"></div>
      </div>

      <div id="pvp-modal-end" class="end-modal">
        <div class="end-card">
          <h2 id="pvp-end-title" class="end-title">¡FIN DEL COMBATE!</h2>
          <p id="pvp-end-msg"></p>
          <button type="button" id="pvp-btn-modal-return" class="btn-return">Volver al Torneo</button>
        </div>
      </div>
    `;

    const q = (id) => this.overlay.querySelector(`#${id}`);
    this.dom = {
      txtTrainerName: q("pvp-txt-trainer-name"),
      txtTurn: q("pvp-txt-turn"),
      btnExit: q("pvp-btn-exit"),
      boxDialog: q("pvp-box-dialog"),
      waitingBanner: q("pvp-waiting-banner"),
      spectatorBar: q("pvp-spectator-bar"),
      boxFieldBadges: q("pvp-box-field-badges"),
      txtAiName: q("pvp-txt-ai-name"),
      txtAiLvl: q("pvp-txt-ai-lvl"),
      boxAiTypes: q("pvp-box-ai-types"),
      barAiHp: q("pvp-bar-ai-hp"),
      txtAiHp: q("pvp-txt-ai-hp"),
      badgeAiStatus: q("pvp-badge-ai-status"),
      boxAiMeta: q("pvp-box-ai-meta"),
      boxAiModifiers: q("pvp-box-ai-modifiers"),
      wrapAiSprite: q("pvp-wrap-ai-sprite"),
      imgAiSprite: q("pvp-img-ai-sprite"),
      txtPlayerName: q("pvp-txt-player-name"),
      txtPlayerLvl: q("pvp-txt-player-lvl"),
      boxPlayerTypes: q("pvp-box-player-types"),
      barPlayerHp: q("pvp-bar-player-hp"),
      txtPlayerHp: q("pvp-txt-player-hp"),
      badgePlayerStatus: q("pvp-badge-player-status"),
      boxPlayerMeta: q("pvp-box-player-meta"),
      boxPlayerModifiers: q("pvp-box-player-modifiers"),
      wrapPlayerSprite: q("pvp-wrap-player-sprite"),
      imgPlayerSprite: q("pvp-img-player-sprite"),
      statsInspector: q("pvp-stats-inspector"),
      statsInspectorCard: q("pvp-stats-inspector-card"),
      teamIconsPlayer: q("pvp-team-icons-player"),
      teamIconsAi: q("pvp-team-icons-ai"),
      movesGrid: q("pvp-moves-grid"),
      btnToggleMega: q("pvp-btn-toggle-mega"),
      btnOpenSwitch: q("pvp-btn-open-switch"),
      btnSurrender: q("pvp-btn-surrender"),
      boxBattleLog: q("pvp-box-battle-log"),
      sheetSwitch: q("pvp-sheet-switch"),
      btnCloseSheet: q("pvp-btn-close-sheet"),
      boxBenchList: q("pvp-box-bench-list"),
      modalEnd: q("pvp-modal-end"),
      endTitle: q("pvp-end-title"),
      endMsg: q("pvp-end-msg"),
      btnModalReturn: q("pvp-btn-modal-return"),
    };

    this.dom.btnExit?.addEventListener("click", () => this.close());
    this.dom.btnModalReturn?.addEventListener("click", () => this.close());
    this.dom.btnCloseSheet?.addEventListener("click", () => this.closeBenchSheet());

    if (!isSpec) {
      this.dom.btnOpenSwitch?.addEventListener("click", () => this.openBenchSheet(false));
      this.dom.btnSurrender?.addEventListener("click", () => {
        if (!this.sessionClient || !this.matchId) return;
        if (!confirm("¿Seguro que quieres rendirte en este combate? Tu rival recibirá los 3 puntos.")) return;
        this.sessionClient.send({ action: "subasta_pvp_surrender", match_id: this.matchId });
      });
      this.dom.btnToggleMega?.addEventListener("click", () => {
        this.wantsMega = !this.wantsMega;
        this.dom.btnToggleMega.classList.toggle("active", this.wantsMega);
        this.dom.btnToggleMega.textContent = this.wantsMega ? "⚡ Mega ✓" : "⚡ Mega";
      });
    }

    this._bindSpriteInspector(this.dom.wrapPlayerSprite, "player");
    this._bindSpriteInspector(this.dom.wrapAiSprite, "ai");
  }

  _bindSpriteInspector(wrapEl, side) {
    if (!wrapEl) return;
    let holdTimer = null;
    const open = (ev) => {
      if (ev.button !== undefined && ev.button !== 0) return;
      ev.preventDefault();
      clearTimeout(holdTimer);
      holdTimer = setTimeout(() => {
        wrapEl.classList.add("inspecting");
        this._showStatsInspector(side);
      }, 150);
    };
    const close = () => {
      clearTimeout(holdTimer);
      holdTimer = null;
      this._hideStatsInspector();
    };
    wrapEl.addEventListener("pointerdown", open);
    wrapEl.addEventListener("pointerup", close);
    wrapEl.addEventListener("pointercancel", close);
    wrapEl.addEventListener("pointerleave", close);
    wrapEl.addEventListener("contextmenu", (ev) => ev.preventDefault());
  }

  _formatPossibleAbilitiesHtml(poke) {
    const list = Array.isArray(poke?.possible_abilities) ? poke.possible_abilities : [];
    if (!list.length) return "🔒 Oculta";
    return list.map((entry, idx) => {
      const rawName = typeof entry === "string" ? entry : (entry?.name || "");
      const abInfo = getAbilityTextEs(rawName);
      const abNameEs = (typeof entry === "object" && entry?.name_es) ? entry.name_es : (abInfo?.es || rawName);
      const slot = typeof entry === "object" ? Number(entry?.slot || (idx + 1)) : (idx + 1);
      const isHidden = typeof entry === "object" && (entry?.is_hidden || slot === 3);
      return `<span class="si-ab-chip ${isHidden ? "is-hidden-ab" : ""}">${escapeHtml(abNameEs)}${isHidden ? " <em>(Oculta)</em>" : ""}</span>`;
    }).join(" ");
  }

  _showStatsInspector(side) {
    if (!this.state || !this.dom.statsInspector || !this.dom.statsInspectorCard) return;
    const poke = side === "ai" ? this.state.ai_active : this.state.player_active;
    if (!poke) return;

    const isSanitized = Boolean(poke.is_sanitized || !poke.stats?.hp || this.viewerRole === "spectator");
    const hpPct = Math.max(0, Math.min(100, Math.round((poke.current_hp / Math.max(1, poke.max_hp)) * 100)));
    const typesHtml = (poke.types || []).map((t) =>
      `<span class="type-badge" style="background:${TYPE_COLORS[t] || "#475569"};">${TYPE_LABELS_ES[t] || t}</span>`
    ).join("");

    const hasRevealedAbility = Boolean(poke.ability);
    const abEs = hasRevealedAbility ? (poke.ability_es || getAbilityTextEs(poke.ability).es || poke.ability) : "";
    const abilityBoxLabel = hasRevealedAbility ? "Habilidad" : "Posibles habilidades";
    const abilityBoxValHtml = hasRevealedAbility
      ? escapeHtml(abEs)
      : (isSanitized ? this._formatPossibleAbilitiesHtml(poke) : "Ninguna");

    const itEs = poke.item ? (poke.item_es || getItemTextEs(poke.item).es || poke.item) : (isSanitized ? "🔒 Oculto" : "Sin objeto");
    const natKey = String(poke.nature || "hardy").toLowerCase();
    const natInfo = NATURE_INFO_ES[natKey] || { es: poke.nature || "Neutral", up: null, down: null };

    const base = poke.base_stats || {};
    const hasBaseStats = Boolean(base && (base.hp || base.atk || base.def || base.def_ || base.spa || base.spd || base.spe));
    const boosts = poke.boosts || {};

    let statsSectionHtml = "";
    if (isSanitized) {
      if (hasBaseStats) {
        const baseRows = [
          { key: "hp", label: "PS", base: Number(base.hp || 0), color: "#22c55e" },
          { key: "atk", label: "Ataque", base: Number(base.atk || 0), color: "#f97316" },
          { key: "def", label: "Defensa", base: Number(base.def ?? base.def_ ?? 0), color: "#eab308" },
          { key: "spa", label: "At. Esp", base: Number(base.spa || 0), color: "#38bdf8" },
          { key: "spd", label: "Def. Esp", base: Number(base.spd || 0), color: "#a855f7" },
          { key: "spe", label: "Veloc.", base: Number(base.spe || 0), color: "#ec4899" },
        ];
        const maxBaseRef = Math.max(180, ...baseRows.map((r) => r.base));
        statsSectionHtml = `<div class="si-stats-list">${baseRows.map((r) => {
          const stage = r.key === "hp" ? 0 : Number(boosts[r.key] || 0);
          const pct = Math.min(100, Math.round((r.base / maxBaseRef) * 100));
          const stageHtml = stage !== 0
            ? `<span class="si-stat-stage ${stage > 0 ? "up" : "down"}">${stage > 0 ? `+${stage}` : stage}</span>`
            : "";
          return `
            <div class="si-stat-row">
              <div class="si-stat-label">${r.label}</div>
              <div class="si-stat-bar-bg"><div class="si-stat-bar-fill" style="width:${pct}%; background:${r.color};"></div></div>
              <div class="si-stat-nums">${r.base}${stageHtml}</div>
            </div>
          `;
        }).join("")}</div>`;
      } else {
        statsSectionHtml = `
          <div class="mi-desc-box" style="text-align:center;">
            🔒 Naturaleza, stats reales y moveset ocultos (Fog of War).
          </div>
        `;
      }
    } else {
      const stats = poke.stats || {};
      const eff = {
        atk: Math.max(1, Math.round((stats.atk || 0) * getBoostMult(boosts.atk) * (poke.status === "BRN" && String(poke.ability || "").toLowerCase() !== "guts" ? 0.5 : 1))),
        def: Math.max(1, Math.round((stats.def || 0) * getBoostMult(boosts.def ?? boosts.def_))),
        spa: Math.max(1, Math.round((stats.spa || 0) * getBoostMult(boosts.spa))),
        spd: Math.max(1, Math.round((stats.spd || 0) * getBoostMult(boosts.spd))),
        spe: Math.max(1, Math.round((stats.spe || 0) * getBoostMult(boosts.spe) * (poke.status === "PAR" ? 0.5 : 1))),
      };
      const rows = [
        { key: "hp", label: "PS", base: Number(base.hp || stats.hp || poke.max_hp || 0), raw: Number(poke.max_hp || stats.hp || 0), eff: Number(poke.max_hp || stats.hp || 0), color: "#22c55e" },
        { key: "atk", label: "Ataque", base: Number(base.atk || stats.atk || 0), raw: Number(stats.atk || 0), eff: eff.atk, color: "#f97316" },
        { key: "def", label: "Defensa", base: Number(base.def ?? base.def_ ?? stats.def ?? 0), raw: Number(stats.def || 0), eff: eff.def, color: "#eab308" },
        { key: "spa", label: "At. Esp", base: Number(base.spa || stats.spa || 0), raw: Number(stats.spa || 0), eff: eff.spa, color: "#38bdf8" },
        { key: "spd", label: "Def. Esp", base: Number(base.spd || stats.spd || 0), raw: Number(stats.spd || 0), eff: eff.spd, color: "#a855f7" },
        { key: "spe", label: "Veloc.", base: Number(base.spe || stats.spe || 0), raw: Number(stats.spe || 0), eff: eff.spe, color: "#ec4899" },
      ];
      const maxBarRef = Math.max(180, ...rows.map((r) => r.base));
      statsSectionHtml = `<div class="si-stats-list">${rows.map((r) => {
        const stage = r.key === "hp" ? 0 : Number(boosts[r.key] || 0);
        const natCls = natInfo.up === r.key ? "nat-up" : (natInfo.down === r.key ? "nat-down" : "");
        const natMark = natInfo.up === r.key ? "▲" : (natInfo.down === r.key ? "▼" : "");
        const pct = Math.min(100, Math.round((r.base / maxBarRef) * 100));
        const effHtml = (r.key !== "hp" && r.eff !== r.raw) ? `<span class="si-stat-eff">→${r.eff}</span>` : "";
        const stageHtml = stage !== 0
          ? `<span class="si-stat-stage ${stage > 0 ? "up" : "down"}">${stage > 0 ? `+${stage}` : stage}</span>`
          : "";
        return `
          <div class="si-stat-row">
            <div class="si-stat-label ${natCls}">${r.label}${natMark ? ` <span>${natMark}</span>` : ""}</div>
            <div class="si-stat-bar-bg"><div class="si-stat-bar-fill" style="width:${pct}%; background:${r.color};"></div></div>
            <div class="si-stat-nums">${r.base}<span class="si-real-stat" title="Stat real en combate">(${r.raw}${effHtml})</span>${stageHtml}</div>
          </div>
        `;
      }).join("")}</div>`;
    }

    const sideBadgeText = this.viewerRole === "spectator"
      ? escapeHtml(side === "player" ? this.state.bottom_label : this.state.top_label)
      : (side === "player" ? "Tu Pokémon" : escapeHtml(this.state.top_label || "Rival"));

    const footerLeft = isSanitized
      ? "Stats base de especie"
      : "Base (Real en combate)";

    const revealedMovesSectionHtml = isSanitized ? (() => {
      const revMoves = Array.isArray(poke.revealed_moves) ? poke.revealed_moves : [];
      const chipsHtml = revMoves.length
        ? revMoves.map((mvName) => {
            const mv = getMoveTextEs(mvName);
            const typeBadge = mv.typeEs
              ? `<span class="move-type-badge" style="background:${mv.typeColor};">${escapeHtml(mv.typeEs)}</span>`
              : "";
            const catBadge = mv.categoryEs
              ? `<span class="move-cat-badge" style="background:${mv.categoryColor};">${escapeHtml(mv.categoryEs)}</span>`
              : "";
            return `<span class="si-ab-chip" style="display:inline-flex;align-items:center;gap:4px;">${typeBadge}${catBadge}<span>${escapeHtml(mv.es)}</span></span>`;
          }).join(" ")
        : '<span style="color:#94a3b8;font-size:0.75rem;">Ningún ataque revelado aún.</span>';
      return `
        <div class="si-meta-box" style="grid-column: 1 / -1; margin-top: 6px;">
          <span class="si-meta-label">Ataques revelados (${revMoves.length}/4)</span>
          <div class="si-meta-val" style="display:flex;flex-wrap:wrap;gap:5px;margin-top:4px;">${chipsHtml}</div>
        </div>
      `;
    })() : "";

    this.dom.statsInspectorCard.innerHTML = `
      <div class="si-header">
        <img class="si-sprite" src="${escapeHtml(this._getSpriteUrl(poke))}" alt="${escapeHtml(poke.species)}">
        <div class="si-title-block">
          <div class="si-name-row">
            <span class="si-name">${escapeHtml(poke.species)} <span style="font-size:0.78rem; color:#94a3b8;">Lv. ${poke.level}</span></span>
            <span class="si-side-badge ${side}">${sideBadgeText}</span>
          </div>
          <div class="type-tags" style="margin-top:4px;">${typesHtml}</div>
          <div class="si-sub-row">
            <span>❤️ <strong>${isSanitized ? `${hpPct}%` : `${poke.current_hp} / ${poke.max_hp} (${hpPct}%)`}</strong></span>
          </div>
        </div>
      </div>
      <div class="si-meta-grid">
        ${isSanitized ? "" : `
          <div class="si-meta-box"><span class="si-meta-label">Naturaleza</span><span class="si-meta-val">${escapeHtml(natInfo.es)}</span></div>
        `}
        <div class="si-meta-box" ${isSanitized ? 'style="grid-column: 1 / -1;"' : ""}><span class="si-meta-label">${abilityBoxLabel}</span><div class="si-meta-val">${abilityBoxValHtml}</div></div>
        <div class="si-meta-box" style="grid-column: 1 / -1;"><span class="si-meta-label">Objeto</span><span class="si-meta-val">${escapeHtml(itEs)}</span></div>
        ${revealedMovesSectionHtml}
      </div>
      ${statsSectionHtml}
      <div class="si-footer-notes"><span>${footerLeft}</span><span>Suelta para cerrar</span></div>
    `;

    this.dom.statsInspector.classList.add("open");
    this.dom.statsInspector.setAttribute("aria-hidden", "false");
  }

  _hideStatsInspector() {
    if (!this.dom.statsInspector) return;
    this.dom.statsInspector.classList.remove("open");
    this.dom.statsInspector.setAttribute("aria-hidden", "true");
    this.dom.wrapPlayerSprite?.classList.remove("inspecting");
    this.dom.wrapAiSprite?.classList.remove("inspecting");
    this.dom.movesGrid?.querySelectorAll(".btn-move.inspecting").forEach((el) => el.classList.remove("inspecting"));
  }

  _renderBattleState(payload) {
    if (!this.state) return;
    const isSpec = payload.viewer_role === "spectator";
    if (this.dom.txtTurn) this.dom.txtTurn.textContent = `Turno ${this.state.turn || 1}`;

    this._renderFieldBadges();
    if (this.state.ai_active) this._renderActivePokemon("ai", this.state.ai_active, true);
    if (this.state.player_active) this._renderActivePokemon("player", this.state.player_active, isSpec);

    this._renderTeamsOverview();
    if (!isSpec) {
      this._renderMoves(payload);
    } else if (this.dom.spectatorBar) {
      this.dom.spectatorBar.innerHTML = `
        <div class="pvp-spec-status-row">
          <span class="pvp-spec-pill-user ${payload.p1_submitted ? "is-ready" : ""}">
            ${escapeHtml(payload.p1_name)}: ${payload.p1_submitted ? "✅ Listo" : "🤔 Eligiendo..."}
          </span>
          <span class="pvp-spec-pill-user ${payload.p2_submitted ? "is-ready" : ""}">
            ${escapeHtml(payload.p2_name)}: ${payload.p2_submitted ? "✅ Listo" : "🤔 Eligiendo..."}
          </span>
        </div>
      `;
    }

    this._syncControlsState(payload);
  }

  _syncControlsState(payload) {
    const isSpec = payload.viewer_role === "spectator";
    if (isSpec) return;

    const mySubmitted = Boolean(payload.my_action_submitted);
    const bStatus = payload.battle_status || "in_progress";
    const isEnded = payload.phase_status === "completed" || ["won", "lost", "completed"].includes(bStatus);
    const isWaitingMySwitch = bStatus === "waiting_my_switch";
    const isWaitingOppSwitch = bStatus === "waiting_opp_switch";

    const disableMoves = this.isAnimating || mySubmitted || isEnded || isWaitingMySwitch || isWaitingOppSwitch;
    const disableSwitch = this.isAnimating || mySubmitted || isEnded || isWaitingOppSwitch;

    if (this.dom.movesGrid) {
      this.dom.movesGrid.querySelectorAll("button").forEach((b) => { b.disabled = disableMoves; });
    }
    if (this.dom.btnOpenSwitch) this.dom.btnOpenSwitch.disabled = disableSwitch;
    if (this.dom.btnSurrender) this.dom.btnSurrender.disabled = this.isAnimating || isEnded;

    const player = this.state?.player_active;
    const canMega = Boolean(player?.can_mega && !this.state?.player_mega_used && !player?.is_mega && !disableMoves);
    if (this.dom.btnToggleMega) {
      this.dom.btnToggleMega.style.display = (player?.can_mega && !this.state?.player_mega_used && !player?.is_mega) ? "flex" : "none";
      this.dom.btnToggleMega.disabled = !canMega;
    }

    if (this.dom.waitingBanner) {
      if (!isEnded && mySubmitted) {
        this.dom.waitingBanner.classList.remove("hidden");
        this.dom.waitingBanner.innerHTML = `
          <span>⏳ Esperando a <strong>${escapeHtml(this.state?.top_label || "tu rival")}</strong>...</span>
          <button type="button" id="pvp-btn-cancel-action" class="btn btn-small btn-secondary">↩️ Cambiar</button>
        `;
        this.dom.waitingBanner.querySelector("#pvp-btn-cancel-action")?.addEventListener("click", () => {
          this.sessionClient?.send({ action: "subasta_pvp_cancel_action", match_id: this.matchId });
        });
      } else if (!isEnded && isWaitingOppSwitch) {
        this.dom.waitingBanner.classList.remove("hidden");
        this.dom.waitingBanner.innerHTML = `<span>⏳ <strong>${escapeHtml(this.state?.top_label || "El rival")}</strong> está eligiendo cambio...</span>`;
      } else {
        this.dom.waitingBanner.classList.add("hidden");
        this.dom.waitingBanner.innerHTML = "";
      }
    }
  }

  _renderActivePokemon(side, poke, isPercentOnly) {
    const isAi = side === "ai";
    const nameEl = isAi ? this.dom.txtAiName : this.dom.txtPlayerName;
    const lvlEl = isAi ? this.dom.txtAiLvl : this.dom.txtPlayerLvl;
    const typesEl = isAi ? this.dom.boxAiTypes : this.dom.boxPlayerTypes;
    const barEl = isAi ? this.dom.barAiHp : this.dom.barPlayerHp;
    const hpTextEl = isAi ? this.dom.txtAiHp : this.dom.txtPlayerHp;
    const statusEl = isAi ? this.dom.badgeAiStatus : this.dom.badgePlayerStatus;
    const metaEl = isAi ? this.dom.boxAiMeta : this.dom.boxPlayerMeta;
    const modEl = isAi ? this.dom.boxAiModifiers : this.dom.boxPlayerModifiers;
    const imgEl = isAi ? this.dom.imgAiSprite : this.dom.imgPlayerSprite;
    const sideCond = isAi ? this.state?.ai_side : this.state?.player_side;

    if (nameEl) nameEl.textContent = poke.species;
    if (lvlEl) lvlEl.textContent = `Lv. ${poke.level || 50}`;
    if (typesEl) {
      typesEl.innerHTML = (poke.types || []).map((t) =>
        `<span class="type-badge" style="background-color:${TYPE_COLORS[t] || "#64748b"};">${TYPE_LABELS_ES[t] || t}</span>`
      ).join("");
    }
    this._updateHpBar(barEl, hpTextEl, poke.current_hp, poke.max_hp, isPercentOnly);
    if (statusEl) {
      statusEl.textContent = poke.status || "";
      statusEl.className = poke.status ? `status-badge status-${poke.status}` : "";
    }
    if (metaEl) {
      const tags = [];
      if (poke.ability) {
        const abInfo = getAbilityTextEs(poke.ability);
        tags.push(`<span class="meta-tag">🧬 ${escapeHtml(poke.ability_es || abInfo.es || poke.ability)}</span>`);
      }
      if (poke.item) {
        const itInfo = getItemTextEs(poke.item);
        tags.push(`<span class="meta-tag">🎒 ${escapeHtml(poke.item_es || itInfo.es || poke.item)}</span>`);
      }
      if (!isPercentOnly && poke.stats?.spe) {
        tags.push(`<span class="meta-tag">⚡ Vel ${poke.stats.spe}</span>`);
      }
      metaEl.innerHTML = tags.join("");
    }
    this._renderSideModifiers(modEl, poke, sideCond);
    if (imgEl) {
      imgEl.src = this._getSpriteUrl(poke);
      imgEl.onerror = () => {
        imgEl.onerror = null;
        imgEl.src = resolveBattleSpriteFallbackUrl(poke);
      };
    }
  }

  _updateHpBar(barEl, textEl, currentHp, maxHp, isPercentOnly) {
    if (!barEl || !textEl) return;
    const pct = Math.max(0, Math.min(100, Math.round((currentHp / Math.max(1, maxHp)) * 100)));
    barEl.style.width = `${pct}%`;
    barEl.style.backgroundColor = pct > 50 ? "var(--hp-green)" : (pct > 20 ? "var(--hp-yellow)" : "var(--hp-red)");
    textEl.textContent = isPercentOnly ? `${pct}%` : `${currentHp} / ${maxHp} HP`;
  }

  _renderFieldBadges() {
    if (!this.dom.boxFieldBadges || !this.state) return;
    const pills = [];
    const weatherMap = { Sun: "☀️ Sol", Rain: "🌧️ Lluvia", Sandstorm: "🏜️ Tormenta Arena", Snow: "❄️ Nieve" };
    const terrainMap = { Electric: "⚡ Campo Eléctrico", Grassy: "🌿 Campo Hierba", Psychic: "🔮 Campo Psíquico", Misty: "🌫️ Campo Niebla" };

    if (this.state.weather) {
      pills.push(`<span class="field-pill">${weatherMap[this.state.weather] || this.state.weather}${this.state.weather_turns ? ` (${this.state.weather_turns}t)` : ""}</span>`);
    }
    if (this.state.terrain) {
      pills.push(`<span class="field-pill">${terrainMap[this.state.terrain] || this.state.terrain}${this.state.terrain_turns ? ` (${this.state.terrain_turns}t)` : ""}</span>`);
    }
    if (this.state.trick_room_turns > 0) {
      pills.push(`<span class="field-pill">🌀 Espacio Raro (${this.state.trick_room_turns}t)</span>`);
    }
    this.dom.boxFieldBadges.innerHTML = pills.join("");
    this.dom.boxFieldBadges.style.display = pills.length ? "" : "none";
  }

  _renderSideModifiers(container, poke, sideCond) {
    if (!container) return;
    const pills = [];
    const boosts = poke?.boosts || {};
    const statLabels = [
      { keys: ["atk"], label: "Ata" }, { keys: ["def", "def_"], label: "Def" },
      { keys: ["spa"], label: "At.Esp" }, { keys: ["spd"], label: "Def.Esp" },
      { keys: ["spe"], label: "Vel" }, { keys: ["accuracy"], label: "Prec" }, { keys: ["evasion"], label: "Eva" }
    ];
    statLabels.forEach(({ keys, label }) => {
      let stage = 0;
      for (const k of keys) {
        if (boosts[k] !== undefined && Number(boosts[k]) !== 0) { stage = Number(boosts[k]); break; }
      }
      if (stage > 0) pills.push(`<span class="mod-pill boost-up">▲ +${stage} ${label}</span>`);
      else if (stage < 0) pills.push(`<span class="mod-pill boost-down">▼ ${stage} ${label}</span>`);
    });
    const vols = poke?.volatiles || {};
    if (poke?.substitute_hp > 0 || vols.substitute) pills.push(`<span class="mod-pill volatile">🛡️ Sustituto</span>`);
    if (vols.leech_seed) pills.push(`<span class="mod-pill volatile">🌱 Drenadoras</span>`);
    if (vols.curse) pills.push(`<span class="mod-pill volatile">👻 Maldición</span>`);
    if (vols.taunt) pills.push(`<span class="mod-pill volatile">💢 Mofa (${vols.taunt})</span>`);
    if (vols.confusion) pills.push(`<span class="mod-pill volatile">💫 Confuso</span>`);
    if (vols.partially_trapped) pills.push(`<span class="mod-pill volatile">🔥 Atrapado</span>`);

    if (sideCond) {
      if (sideCond.stealth_rock) pills.push(`<span class="mod-pill hazard">🪨 Trampa Rocas</span>`);
      if (sideCond.spikes > 0) pills.push(`<span class="mod-pill hazard">📌 Púas x${sideCond.spikes}</span>`);
      if (sideCond.toxic_spikes > 0) pills.push(`<span class="mod-pill hazard">☠️ P. Tóxicas x${sideCond.toxic_spikes}</span>`);
      if (sideCond.sticky_web) pills.push(`<span class="mod-pill hazard">🕸️ Red Viscosa</span>`);
      if (sideCond.reflect_turns > 0) pills.push(`<span class="mod-pill screen">🛡️ Reflejo (${sideCond.reflect_turns})</span>`);
      if (sideCond.light_screen_turns > 0) pills.push(`<span class="mod-pill screen">✨ P. Luz (${sideCond.light_screen_turns})</span>`);
      if (sideCond.aurora_veil_turns > 0) pills.push(`<span class="mod-pill screen">❄️ Velo Aurora (${sideCond.aurora_veil_turns})</span>`);
      if (sideCond.tailwind_turns > 0) pills.push(`<span class="mod-pill screen">🍃 Viento Afín (${sideCond.tailwind_turns})</span>`);
    }
    container.innerHTML = pills.join("");
  }

  _renderTeamsOverview() {
    if (!this.state) return;
    const pokeballUrl = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/poke-ball.png";

    const renderRow = (container, active, bench, hideUnrevealed) => {
      if (!container) return;
      const team = [active, ...(bench || [])].filter(Boolean).sort((a, b) => (a.slot_index ?? 0) - (b.slot_index ?? 0));
      const activeId = active?.id;
      container.innerHTML = team.map((p) => {
        const isFainted = p.is_fainted || p.current_hp <= 0;
        const isActive = p.id === activeId && !isFainted;
        const isRevealed = Boolean(!hideUnrevealed || p.revealed || p.id === activeId || isFainted);
        if (!isRevealed) {
          return `<div class="team-mini-slot" title="Pokémon sin revelar"><img class="team-mini-img pokeball-unrevealed" src="${pokeballUrl}" alt="Sin revelar"></div>`;
        }
        return `
          <div class="team-mini-slot ${isActive ? "active-slot" : ""} ${isFainted ? "fainted" : ""}" title="${escapeHtml(p.species)}">
            <img class="team-mini-img" src="${escapeHtml(this._getSpriteUrl(p))}" alt="${escapeHtml(p.species)}" onerror="this.src='${pokeballUrl}'">
          </div>
        `;
      }).join("");
    };

    renderRow(this.dom.teamIconsPlayer, this.state.player_active, this.state.player_bench, false);
    renderRow(this.dom.teamIconsAi, this.state.ai_active, this.state.ai_bench, false);
  }

  _renderMoves(payload) {
    if (!this.dom.movesGrid) return;
    this.dom.movesGrid.innerHTML = "";
    const player = this.state?.player_active;
    if (!player || player.is_fainted) return;

    (player.moves || []).forEach((move) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn-move";
      btn.style.backgroundColor = TYPE_COLORS[move.type] || "#475569";

      const mvInfo = getMoveTextEs(move.name || move.id);
      const moveNameEs = mvInfo.es || move.name_es || move.name;
      const typeEs = TYPE_LABELS_ES[move.type] || move.type;
      const ppText = move.max_pp ? `PP ${move.pp ?? move.max_pp}/${move.max_pp}` : "";
      const catIcon = move.category === "physical" ? "💥 Fís" : (move.category === "special" ? "✨ Esp" : "🛡️ Est");
      const accText = move.never_miss ? "—%" : `${Math.round((move.accuracy ?? 1.0) * 100)}%`;

      btn.innerHTML = `
        <div class="move-header-row">
          <span class="move-name">${escapeHtml(moveNameEs)}</span>
          <span class="move-pp-badge">${ppText}</span>
        </div>
        <div class="move-meta">
          <span>${typeEs} · ${catIcon}</span>
          <span>${move.base_power > 0 ? `Pot ${move.base_power}` : "—"} · ${accText}</span>
        </div>
      `;

      // Mantener presionado (móvil o mouse) abre la descripción completa sin elegir el ataque
      let holdTimer = null;
      let didLongPress = false;
      let suppressClickUntil = 0;
      let startX = 0;
      let startY = 0;

      const cancelHold = (ev) => {
        if (holdTimer) {
          clearTimeout(holdTimer);
          holdTimer = null;
        }
        if (didLongPress) {
          suppressClickUntil = Date.now() + 600;
          btn.classList.remove("inspecting");
          this._hideStatsInspector();
          if (ev) {
            ev.preventDefault();
            ev.stopPropagation();
          }
        }
      };

      btn.addEventListener("pointerdown", (ev) => {
        if (ev.button !== undefined && ev.button !== 0) return;
        didLongPress = false;
        suppressClickUntil = 0;
        startX = ev.clientX;
        startY = ev.clientY;
        clearTimeout(holdTimer);
        holdTimer = setTimeout(() => {
          holdTimer = null;
          didLongPress = true;
          suppressClickUntil = Date.now() + 600;
          btn.classList.add("inspecting");
          this._showMoveInspector(move);
        }, 260);
      });

      btn.addEventListener("pointermove", (ev) => {
        if (!holdTimer) return;
        if (Math.hypot(ev.clientX - startX, ev.clientY - startY) > 12) {
          clearTimeout(holdTimer);
          holdTimer = null;
        }
      });

      btn.addEventListener("pointerup", cancelHold);
      btn.addEventListener("pointercancel", cancelHold);
      btn.addEventListener("pointerleave", cancelHold);
      btn.addEventListener("contextmenu", (ev) => ev.preventDefault());

      btn.addEventListener("click", (ev) => {
        if (didLongPress || Date.now() < suppressClickUntil) {
          ev.preventDefault();
          ev.stopPropagation();
          didLongPress = false;
          return;
        }
        if (this.isAnimating || payload.my_action_submitted) return;
        this.sendAction("MOVE", move.id, this.wantsMega);
      });

      this.dom.movesGrid.appendChild(btn);
    });
  }

  _describeMoveEffect(move) {
    const parts = [];
    if (move.priority && move.priority !== 0) parts.push(`Prio ${move.priority > 0 ? "+" + move.priority : move.priority}`);
    if (move.drain_percent > 0) parts.push(`Drena ${Math.round(move.drain_percent * 100)}%`);
    if (move.recoil_percent > 0) parts.push(`Retroceso ${Math.round(move.recoil_percent * 100)}%`);
    if (move.heal_fraction > 0) parts.push(`Cura ${Math.round(move.heal_fraction * 100)}%`);
    if (move.crit_ratio > 1) parts.push("Crítico alto");
    if (move.multi_hit) parts.push(`${move.multi_hit[0]}-${move.multi_hit[1]} golpes`);
    if (move.target_status) parts.push(`Causa ${move.target_status}`);
    if (move.volatile_status) {
      const vMap = { protect: "Protección", substitute: "Sustituto (25% HP)", leech_seed: "Drenadoras", taunt: "Mofa (3t)", confusion: "Confusión", partially_trapped: "Atrapa" };
      parts.push(vMap[move.volatile_status] || move.volatile_status);
    }
    if (move.side_condition) {
      const scMap = { stealth_rock: "Trampa Rocas", spikes: "Púas", toxic_spikes: "Púas Tóxicas", sticky_web: "Red Viscosa", reflect: "Reflejo", light_screen: "Pantalla Luz", aurora_veil: "Velo Aurora", tailwind: "Viento Afín" };
      parts.push(scMap[move.side_condition] || move.side_condition);
    }
    if (move.weather) parts.push(`Clima: ${move.weather}`);
    if (move.terrain) parts.push(`Campo: ${move.terrain}`);
    if (move.pseudo_weather === "trick_room") parts.push("Espacio Raro");
    if (move.hazard_clear) parts.push("Limpia Hazards");
    if (move.self_switch) parts.push("Cambia tras usar");
    if (move.force_switch) parts.push("Fuerza cambio rival");
    return parts.slice(0, 2).join(" · ");
  }

  _showMoveInspector(move) {
    if (!move || !this.dom.statsInspector || !this.dom.statsInspectorCard) return;

    const mvInfo = getMoveTextEs(move.name || move.id);
    const moveNameEs = mvInfo.es || move.name_es || move.name;
    const moveNameEn = mvInfo.en || move.name || "";
    const typeColor = TYPE_COLORS[move.type] || "#475569";
    const typeEs = TYPE_LABELS_ES[move.type] || move.type;
    const catMap = {
      physical: { label: "💥 Físico", bg: "rgba(249, 115, 22, 0.24)", color: "#fdba74", border: "rgba(249, 115, 22, 0.5)" },
      special: { label: "✨ Especial", bg: "rgba(56, 189, 248, 0.22)", color: "#7dd3fc", border: "rgba(56, 189, 248, 0.5)" },
      status: { label: "🛡️ Estado", bg: "rgba(148, 163, 184, 0.22)", color: "#cbd5e1", border: "rgba(148, 163, 184, 0.45)" },
    };
    const catInfo = catMap[move.category] || catMap.status;

    const bpVal = move.base_power > 0 ? String(move.base_power) : (move.category === "status" ? "—" : "Variable");
    const accVal = move.never_miss ? "Nunca falla" : `${Math.round((move.accuracy ?? 1.0) * 100)}%`;
    const ppVal = move.max_pp ? `${move.pp ?? move.max_pp} / ${move.max_pp}` : "—";
    const prioNum = Number(move.priority || 0);
    const prioVal = prioNum > 0 ? `+${prioNum}` : String(prioNum);

    const primaryDesc = mvInfo.desc || move.desc_es || "";
    const mechanicsDesc = this._describeMoveEffect(move);
    const fullDesc = primaryDesc || mechanicsDesc || "Sin efectos secundarios.";

    const tags = [];
    if (move.makes_contact) tags.push("🤝 Contacto");
    if (move.sound_based) tags.push("🔊 Sonido (atraviesa Sustituto)");
    if (move.bypasses_protect) tags.push("🛡️ Rompe Protección");
    if (move.crit_ratio >= 4) tags.push("🎯 Siempre crítico");
    else if (move.crit_ratio > 1) tags.push("🎯 Crítico alto");
    if (move.multi_hit) tags.push(`🔁 ${move.multi_hit[0] === move.multi_hit[1] ? `${move.multi_hit[0]} golpes` : `${move.multi_hit[0]}–${move.multi_hit[1]} golpes`}`);
    if (move.drain_percent > 0) tags.push(`💚 Drena ${Math.round(move.drain_percent * 100)}%`);
    if (move.recoil_percent > 0) tags.push(`💥 Retroceso ${Math.round(move.recoil_percent * 100)}%`);
    if (move.heal_fraction > 0) tags.push(`❤️ Cura ${Math.round(move.heal_fraction * 100)}%`);
    if (move.self_faint) tags.push("💀 Debilita al usuario");
    if (move.must_recharge) tags.push("⏳ Requiere recarga");
    if (move.two_turn) tags.push("⏱️ 2 turnos");
    if (move.rampage) tags.push("🔥 Bloqueo 2–3 turnos");
    if (move.self_switch) tags.push("🔄 Pivote (cambia al golpear)");
    if (move.force_switch) tags.push("💨 Fuerza cambio rival");
    if (move.ignore_defensive_boosts) tags.push("👁️ Ignora boosts defensivos");
    if (move.use_target_atk) tags.push("🃏 Usa Ataque del rival");
    if (move.override_offensive_stat === "def") tags.push("🛡️ Usa Defensa como Ataque");
    if (move.override_defensive_stat === "def") tags.push("🧱 Golpea Defensa física");

    const effInfo = getMoveEffectivenessInfo(move, this.state?.ai_active);

    this.dom.statsInspectorCard.innerHTML = `
      <div class="si-header">
        <div class="si-title-block">
          <div class="si-name-row">
            <span class="si-name">${escapeHtml(moveNameEs)}</span>
            <span class="si-side-badge" style="background:${catInfo.bg}; color:${catInfo.color}; border:1px solid ${catInfo.border};">${catInfo.label}</span>
          </div>
          <div class="si-sub-row">
            <span class="type-pill" style="background:${typeColor};">${escapeHtml(typeEs)}</span>
            ${moveNameEn && moveNameEn.toLowerCase() !== moveNameEs.toLowerCase() ? `<span style="color:#94a3b8;">${escapeHtml(moveNameEn)}</span>` : ""}
            ${effInfo ? `<span class="mi-eff-pill ${effInfo.cls}">${escapeHtml(effInfo.label)}</span>` : ""}
          </div>
        </div>
      </div>
      <div class="si-meta-grid">
        <div class="si-meta-box"><span class="si-meta-label">Poder</span><span class="si-meta-val">${bpVal}</span></div>
        <div class="si-meta-box"><span class="si-meta-label">Precisión</span><span class="si-meta-val">${accVal}</span></div>
        <div class="si-meta-box"><span class="si-meta-label">PP</span><span class="si-meta-val">${ppVal}</span></div>
        <div class="si-meta-box"><span class="si-meta-label">Prioridad</span><span class="si-meta-val">${prioVal}</span></div>
      </div>
      <div class="mi-desc-box">${escapeHtml(fullDesc)}</div>
      ${tags.length ? `<div class="mi-tags-row">${tags.map((t) => `<span class="mi-tag">${escapeHtml(t)}</span>`).join("")}</div>` : ""}
      <div class="si-footer-notes">
        <span>Suelta para cerrar</span>
      </div>
    `;

    this.dom.statsInspector.classList.add("open");
    this.dom.statsInspector.setAttribute("aria-hidden", "false");
  }

  sendAction(type, choice, isMega = false) {
    if (!this.sessionClient || !this.matchId || this.isAnimating) return;
    this.sessionClient.send({
      action: "subasta_pvp_submit_action",
      match_id: this.matchId,
      action_type: type,
      choice: choice,
      mega: Boolean(isMega),
    });
  }

  openBenchSheet(isForced = false) {
    if (!this.dom.boxBenchList || !this.dom.sheetSwitch) return;
    this.dom.boxBenchList.innerHTML = "";
    const bench = this.state?.player_bench || [];

    bench.forEach((poke) => {
      const isDead = poke.is_fainted || poke.current_hp <= 0;
      const card = document.createElement("div");
      card.className = `bench-card ${isDead ? "fainted" : ""}`;
      const abInfo = poke.ability ? getAbilityTextEs(poke.ability) : null;
      const abNameEs = poke.ability_es || abInfo?.es || poke.ability || "";
      const movesEs = (poke.moves || []).map((m) => m.name_es || getMoveTextEs(m.name || m.id).es).join(" · ");

      card.innerHTML = `
        <img class="bench-sprite" src="${escapeHtml(this._getSpriteUrl(poke))}" alt="${escapeHtml(poke.species)}">
        <div class="bench-details">
          <div style="font-weight: 800; color: white;">${escapeHtml(poke.species)} (Lv. ${poke.level})</div>
          <div style="font-size: 0.75rem; color: var(--text-muted);">${poke.current_hp} / ${poke.max_hp} HP</div>
          ${abNameEs ? `<div style="font-size: 0.7rem; color: #a1a1aa;">🧬 <strong>${escapeHtml(abNameEs)}</strong></div>` : ""}
          ${movesEs ? `<div style="font-size: 0.68rem; color: #cbd5e1;">⚔️ ${escapeHtml(movesEs)}</div>` : ""}
        </div>
      `;

      if (!isDead) {
        card.addEventListener("click", () => {
          this.closeBenchSheet();
          this.sendAction("SWITCH", poke.id, false);
        });
      }
      this.dom.boxBenchList.appendChild(card);
    });

    this.dom.sheetSwitch.classList.add("open");
  }

  closeBenchSheet() {
    this.dom.sheetSwitch?.classList.remove("open");
  }

  async playEvents(events) {
    if (this.dom.boxBattleLog && this.state?.turn) {
      const turnHeader = document.createElement("div");
      turnHeader.className = "log-turn-header";
      turnHeader.textContent = `=== Turno ${this.state.turn} ===`;
      this.dom.boxBattleLog.appendChild(turnHeader);
    }

    const isSpec = this.viewerRole === "spectator";

    for (const ev of events) {
      if (ev.text) {
        this.setDialog(ev.text);
        this.appendBattleLog(ev);
      }

      if (ev.type === "SWITCH") {
        const isAi = ev.side === "ai";
        const spriteEl = isAi ? this.dom.imgAiSprite : this.dom.imgPlayerSprite;
        const outClass = isAi ? "switch-out-ai" : "switch-out-player";
        const inClass = isAi ? "switch-in-ai" : "switch-in-player";

        spriteEl?.classList.remove(inClass, "shake");
        spriteEl?.classList.add(outClass);
        await this.sleep(360);

        if (this.state && ev.pokemon_state) {
          const benchKey = isAi ? "ai_bench" : "player_bench";
          const activeKey = isAi ? "ai_active" : "player_active";
          const prevActive = this.state[activeKey];
          const benchArr = this.state[benchKey] || [];
          const incoming = ev.pokemon_state;
          incoming.revealed = true;
          this.state[benchKey] = benchArr.filter(
            (b) => b.id !== incoming.id && b.slot_index !== incoming.slot_index
          );
          if (prevActive && prevActive.id !== incoming.id) {
            prevActive.boosts = { atk: 0, def: 0, spa: 0, spd: 0, spe: 0, accuracy: 0, evasion: 0 };
            prevActive.volatiles = {};
            this.state[benchKey].push(prevActive);
          }
          this.state[activeKey] = incoming;
          this._renderActivePokemon(ev.side, incoming, isAi || isSpec);
          this._renderTeamsOverview();
        }

        await this.sleep(180);
        spriteEl?.classList.remove(outClass);
        spriteEl?.classList.add(inClass);
        await this.sleep(420);
        spriteEl?.classList.remove(inClass);
        await this.sleep(900);
        continue;
      }

      if (["DAMAGE", "HAZARD_DAMAGE", "WEATHER_DAMAGE", "STATUS_DAMAGE"].includes(ev.type)) {
        const targetSprite = ev.side === "ai" ? this.dom.imgAiSprite : this.dom.imgPlayerSprite;
        targetSprite?.classList.add("shake");
        setTimeout(() => targetSprite?.classList.remove("shake"), 380);
        if (ev.remaining_hp !== undefined && ev.max_hp !== undefined) {
          const isAi = ev.side === "ai";
          if (isAi && this.state?.ai_active) this.state.ai_active.current_hp = ev.remaining_hp;
          if (!isAi && this.state?.player_active) this.state.player_active.current_hp = ev.remaining_hp;
          this._updateHpBar(
            isAi ? this.dom.barAiHp : this.dom.barPlayerHp,
            isAi ? this.dom.txtAiHp : this.dom.txtPlayerHp,
            ev.remaining_hp,
            ev.max_hp,
            isAi || isSpec
          );
        }
        await this.sleep(950);
        continue;
      }

      if (ev.type === "HEAL" && ev.remaining_hp !== undefined && ev.max_hp !== undefined) {
        const isAi = ev.side === "ai";
        if (isAi && this.state?.ai_active) this.state.ai_active.current_hp = ev.remaining_hp;
        if (!isAi && this.state?.player_active) this.state.player_active.current_hp = ev.remaining_hp;
        this._updateHpBar(
          isAi ? this.dom.barAiHp : this.dom.barPlayerHp,
          isAi ? this.dom.txtAiHp : this.dom.txtPlayerHp,
          ev.remaining_hp,
          ev.max_hp,
          isAi || isSpec
        );
        await this.sleep(900);
        continue;
      }

      if (ev.type === "BOOST" || ev.type === "UNBOOST") {
        const isAi = ev.side === "ai";
        const targetPoke = isAi ? this.state?.ai_active : this.state?.player_active;
        const targetBox = isAi ? this.dom.boxAiModifiers : this.dom.boxPlayerModifiers;
        const targetSideCond = isAi ? this.state?.ai_side : this.state?.player_side;
        const targetSprite = isAi ? this.dom.imgAiSprite : this.dom.imgPlayerSprite;
        if (targetPoke) {
          if (ev.boosts) targetPoke.boosts = ev.boosts;
          this._renderSideModifiers(targetBox, targetPoke, targetSideCond);
        }
        const glowClass = ev.type === "BOOST" ? "boost-glow" : "unboost-glow";
        targetSprite?.classList.remove("boost-glow", "unboost-glow");
        targetSprite?.classList.add(glowClass);
        setTimeout(() => targetSprite?.classList.remove(glowClass), 500);
        await this.sleep(950);
        continue;
      }

      if (ev.type === "CLEAR_BOOST") {
        if (ev.side === "both") {
          if (this.state?.player_active) {
            this.state.player_active.boosts = ev.player_boosts || {};
            this._renderSideModifiers(this.dom.boxPlayerModifiers, this.state.player_active, this.state?.player_side);
          }
          if (this.state?.ai_active) {
            this.state.ai_active.boosts = ev.ai_boosts || {};
            this._renderSideModifiers(this.dom.boxAiModifiers, this.state.ai_active, this.state?.ai_side);
          }
        } else {
          const isAi = ev.side === "ai";
          const targetPoke = isAi ? this.state?.ai_active : this.state?.player_active;
          const targetBox = isAi ? this.dom.boxAiModifiers : this.dom.boxPlayerModifiers;
          const targetSideCond = isAi ? this.state?.ai_side : this.state?.player_side;
          if (targetPoke) {
            targetPoke.boosts = ev.boosts || {};
            this._renderSideModifiers(targetBox, targetPoke, targetSideCond);
          }
        }
        await this.sleep(900);
        continue;
      }

      if (ev.type === "STATUS") {
        const isAi = ev.side === "ai";
        const badgeEl = isAi ? this.dom.badgeAiStatus : this.dom.badgePlayerStatus;
        if (badgeEl) {
          badgeEl.textContent = ev.status || "";
          badgeEl.className = ev.status ? `status-badge status-${ev.status}` : "";
        }
        await this.sleep(950);
        continue;
      }

      if (ev.type === "MEGA_EVOLVE") {
        const isAi = ev.side === "ai";
        const activeKey = isAi ? "ai_active" : "player_active";
        const spriteEl = isAi ? this.dom.imgAiSprite : this.dom.imgPlayerSprite;
        if (this.state && ev.pokemon_state) {
          this.state[activeKey] = ev.pokemon_state;
          this._renderActivePokemon(ev.side, ev.pokemon_state, isAi || isSpec);
          this._renderTeamsOverview();
        }
        if (spriteEl) {
          spriteEl.classList.remove("boost-glow");
          void spriteEl.offsetWidth;
          spriteEl.classList.add("boost-glow");
          setTimeout(() => spriteEl.classList.remove("boost-glow"), 550);
        }
        await this.sleep(1150);
        continue;
      }

      if (ev.type === "FAINT") {
        const isAi = ev.side === "ai";
        const targetPoke = isAi ? this.state?.ai_active : this.state?.player_active;
        if (targetPoke) {
          targetPoke.is_fainted = true;
          targetPoke.current_hp = 0;
        }
        this._renderTeamsOverview();
        await this.sleep(1100);
        continue;
      }

      const delay = ev.text ? Math.max(850, Math.min(1800, ev.text.length * 30)) : 700;
      await this.sleep(delay);
    }
  }

  _showEndModal(payload) {
    if (!this.dom.modalEnd || !this.dom.endTitle || !this.dom.endMsg) return;
    if (this.viewerRole === "spectator") {
      this.dom.endTitle.textContent = "COMBATE FINALIZADO";
      this.dom.endTitle.className = "end-title won";
      this.dom.endMsg.textContent = `🏆 ¡${payload.winner || "El ganador"} se lleva la victoria (+3 pts)!`;
    } else if (payload.battle_status === "won") {
      this.dom.endTitle.textContent = "¡VICTORIA!";
      this.dom.endTitle.className = "end-title won";
      this.dom.endMsg.textContent = `Derrotaste a ${this.state?.top_label || "tu rival"} (+3 pts).`;
    } else {
      this.dom.endTitle.textContent = "DERROTA";
      this.dom.endTitle.className = "end-title lost";
      this.dom.endMsg.textContent = `${payload.winner || this.state?.top_label || "Tu rival"} ganó el combate (+3 pts).`;
    }
    this.dom.modalEnd.classList.add("open");
  }

  setDialog(msg) {
    if (this.dom.boxDialog) this.dom.boxDialog.textContent = msg;
  }

  appendBattleLog(ev) {
    if (!this.dom.boxBattleLog || !ev?.text) return;
    const line = document.createElement("div");
    let cls = "log-entry";
    if (["DAMAGE", "HAZARD_DAMAGE", "WEATHER_DAMAGE", "STATUS_DAMAGE", "FAINT"].includes(ev.type)) cls += " dmg";
    else if (ev.type === "HEAL") cls += " heal";
    else if (["BOOST", "UNBOOST", "MEGA_EVOLVE"].includes(ev.type)) cls += " boost";
    else if (["WEATHER", "TERRAIN", "FIELD", "SIDE_CONDITION"].includes(ev.type)) cls += " field";
    line.className = cls;
    line.textContent = `• ${ev.text}`;
    this.dom.boxBattleLog.appendChild(line);
    this.dom.boxBattleLog.scrollTop = this.dom.boxBattleLog.scrollHeight;
  }

  sleep(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }
}
