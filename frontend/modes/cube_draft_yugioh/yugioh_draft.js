/**
 * modes/cube_draft_yugioh/yugioh_draft.js — UI del modo Cube Draft Yu-Gi-Oh
 */

import { BaseGameModeUI } from "../base_mode.js";
import { showScreen, logEvent } from "../../js/core/ui.js";

const YUGIOH_CARD_CATEGORIES = [
  {
    key: "monster",
    label: "Monstruos",
    alwaysShow: true,
    svg: `<svg viewBox="0 0 16 20" width="14" height="17" fill="none"><rect x="1" y="1" width="14" height="18" rx="2" fill="#d97736" stroke="#f6c28b" stroke-width="1.3"/><path d="M8 5.2l1.2 2.5 2.7.4-2 1.9.5 2.7L8 11.4l-2.4 1.3.5-2.7-2-1.9 2.7-.4L8 5.2z" fill="#fff5e6"/></svg>`,
  },
  {
    key: "spell",
    label: "Mágicas",
    alwaysShow: true,
    svg: `<svg viewBox="0 0 16 20" width="14" height="17" fill="none"><rect x="1" y="1" width="14" height="18" rx="2" fill="#1b8a6b" stroke="#7ef0cf" stroke-width="1.3"/><path d="M8 4.8L9.6 8.4 13.2 10 9.6 11.6 8 15.2 6.4 11.6 2.8 10 6.4 8.4 8 4.8z" fill="#e6fff7"/></svg>`,
  },
  {
    key: "trap",
    label: "Trampas",
    alwaysShow: true,
    svg: `<svg viewBox="0 0 16 20" width="14" height="17" fill="none"><rect x="1" y="1" width="14" height="18" rx="2" fill="#b33978" stroke="#f598c8" stroke-width="1.3"/><path d="M8 5.2l4.2 4.8L8 14.8 3.8 10 8 5.2z" stroke="#ffeaf4" stroke-width="1.5" fill="none"/><circle cx="8" cy="10" r="1.4" fill="#ffeaf4"/></svg>`,
  },
  {
    key: "fusion",
    label: "Fusión",
    alwaysShow: false,
    svg: `<svg viewBox="0 0 16 20" width="14" height="17" fill="none"><rect x="1" y="1" width="14" height="18" rx="2" fill="#7c42b8" stroke="#d4b3ff" stroke-width="1.3"/><circle cx="6.5" cy="10" r="2.7" stroke="#f5ecff" stroke-width="1.4"/><circle cx="9.5" cy="10" r="2.7" stroke="#f5ecff" stroke-width="1.4"/></svg>`,
  },
  {
    key: "synchro",
    label: "Synchro",
    alwaysShow: false,
    svg: `<svg viewBox="0 0 16 20" width="14" height="17" fill="none"><rect x="1" y="1" width="14" height="18" rx="2" fill="#e5e9f0" stroke="#ffffff" stroke-width="1.3"/><circle cx="8" cy="10" r="3.6" stroke="#334155" stroke-width="1.5"/><circle cx="8" cy="10" r="1.3" fill="#334155"/></svg>`,
  },
  {
    key: "xyz",
    label: "Xyz",
    alwaysShow: false,
    svg: `<svg viewBox="0 0 16 20" width="14" height="17" fill="none"><rect x="1" y="1" width="14" height="18" rx="2" fill="#18181f" stroke="#f5c542" stroke-width="1.3"/><path d="M8 5.2l1.2 3.1 3.1 1.2-3.1 1.2L8 13.8l-1.2-3.1-3.1-1.2 3.1-1.2L8 5.2z" fill="#f5c542"/></svg>`,
  },
  {
    key: "link",
    label: "Link",
    alwaysShow: false,
    svg: `<svg viewBox="0 0 16 20" width="14" height="17" fill="none"><rect x="1" y="1" width="14" height="18" rx="2" fill="#1557b0" stroke="#7cb6ff" stroke-width="1.3"/><polygon points="8,5.4 11.8,7.7 11.8,12.3 8,14.6 4.2,12.3 4.2,7.7" stroke="#e6f2ff" stroke-width="1.4" fill="none"/></svg>`,
  },
  {
    key: "ritual",
    label: "Ritual",
    alwaysShow: false,
    svg: `<svg viewBox="0 0 16 20" width="14" height="17" fill="none"><rect x="1" y="1" width="14" height="18" rx="2" fill="#4672c4" stroke="#a6c4ff" stroke-width="1.3"/><path d="M8 5.2c1.8 2.2 3 3.7 3 5.5a3 3 0 1 1-6 0c0-1.8 1.2-3.3 3-5.5z" fill="#ebf3ff"/></svg>`,
  },
  {
    key: "pendulum",
    label: "Péndulo",
    alwaysShow: false,
    svg: `<svg viewBox="0 0 16 20" width="14" height="17" fill="none"><rect x="1" y="1" width="14" height="9" rx="1.5" fill="#d97736"/><rect x="1" y="10" width="14" height="9" rx="1.5" fill="#1b8a6b"/><rect x="1" y="1" width="14" height="18" rx="2" stroke="#d1fae5" stroke-width="1.3"/><path d="M8 6l3 4-3 4-3-4 3-4z" fill="#ffffff"/></svg>`,
  },
  {
    key: "other",
    label: "Otras",
    alwaysShow: false,
    svg: `<svg viewBox="0 0 16 20" width="14" height="17" fill="none"><rect x="1" y="1" width="14" height="18" rx="2" fill="#4b5563" stroke="#9ca3af" stroke-width="1.3"/><circle cx="8" cy="10" r="2" fill="#e5e7eb"/></svg>`,
  },
];

export function classifyYugiohCard(card) {
  const frame = String(card?.frameType || "").toLowerCase();
  const type = String(card?.type || "").toLowerCase();
  const combined = `${frame} ${type}`;

  if (combined.includes("spell") || combined.includes("mágic") || combined.includes("magic")) return "spell";
  if (combined.includes("trap") || combined.includes("tramp")) return "trap";
  if (combined.includes("fusion") || combined.includes("fusión")) return "fusion";
  if (combined.includes("synchro") || combined.includes("sincro")) return "synchro";
  if (combined.includes("xyz")) return "xyz";
  if (combined.includes("link") || combined.includes("enlace")) return "link";
  if (combined.includes("ritual")) return "ritual";
  if (combined.includes("pendulum") || combined.includes("péndulo")) return "pendulum";
  if (
    combined.includes("monster") ||
    combined.includes("monstruo") ||
    frame === "normal" ||
    frame === "effect"
  ) {
    return "monster";
  }
  return "other";
}

export function buildCardTypeSummaryHtml(cards) {
  const counts = {};
  for (const cat of YUGIOH_CARD_CATEGORIES) counts[cat.key] = 0;

  for (const card of cards || []) {
    const key = classifyYugiohCard(card);
    counts[key] = (counts[key] || 0) + 1;
  }

  return YUGIOH_CARD_CATEGORIES
    .filter((cat) => cat.alwaysShow || counts[cat.key] > 0)
    .map((cat) => {
      const count = counts[cat.key] || 0;
      return `<span class="ygo-type-badge ygo-type-badge--${cat.key}" title="${cat.label}: ${count}" aria-label="${cat.label}: ${count}"><span class="ygo-type-icon" aria-hidden="true">${cat.svg}</span><span class="ygo-type-count">${count}</span></span>`;
    })
    .join("");
}

export class YugiohDraftModeUI extends BaseGameModeUI {
  constructor() {
    super("cube_draft_yugioh", "Cube Draft (Yugioh)");
    this.currentDraftCards = [];
    this.currentPickedCards = [];
    this.currentDraftPackId = null;
    this.currentDetailCard = null;
    this.lastCompletedCollection = [];
    this.sessionClient = null;
    this.markedCardKeys = new Set();
    this.availableCubes = [];
    this.thematicPackCatalog = [];
    this.thematicPacksRemaining = 0;
    this.cardsPerThematicPack = 5;
    this.isOpeningThematicPack = false;
    this.isShowingThematicReveal = false;
    this.pendingCompleteCollections = null;
    this.lastThematicProgress = null;
    this.openedDraftPackIds = new Set();
    this.activeCubeTitle = "Cube Draft";
  }

  resetState() {
    this.currentDraftCards = [];
    this.currentPickedCards = [];
    this.currentDraftPackId = null;
    this.currentDetailCard = null;
    this.lastCompletedCollection = [];
    this.sessionClient = null;
    this.markedCardKeys = new Set();
    this.availableCubes = [];
    this.thematicPackCatalog = [];
    this.thematicPacksRemaining = 0;
    this.cardsPerThematicPack = 5;
    this.isOpeningThematicPack = false;
    this.isShowingThematicReveal = false;
    this.pendingCompleteCollections = null;
    this.lastThematicProgress = null;
    this.openedDraftPackIds = new Set();
    this.activeCubeTitle = "Cube Draft";
  }

  renderConfigFields(containerEl, data, isHost) {
    const cubes = data.available_cubes || [];
    this.availableCubes = cubes;

    const cubeSelect = document.getElementById("cube-select");
    const packCount = document.getElementById("pack-count");
    const cardsPerPack = document.getElementById("cards-per-pack");
    const extraFields = document.getElementById("mode-config-fields");

    [cubeSelect, packCount, cardsPerPack].forEach((el) => {
      if (el) {
        el.disabled = !isHost;
        const label = document.querySelector(`label[for="${el.id}"]`);
        if (label) label.style.display = "";
        el.style.display = "";
      }
    });

    if (cubeSelect) {
      if (cubes.length === 0) {
        cubeSelect.innerHTML = `<option value="" disabled selected>No hay cubos disponibles</option>`;
      } else {
        cubeSelect.innerHTML = cubes
          .map((c) => {
            const countLabel = c.card_count ? ` (${c.card_count} cartas)` : "";
            return `<option value="${c.key}">${c.title}${countLabel}</option>`;
          })
          .join("");
      }

      const currentCubeKey = data.mode_config?.cube_key;
      if (currentCubeKey) {
        cubeSelect.value = currentCubeKey;
      }
    }

    if (packCount && data.mode_config?.pack_count) {
      packCount.value = String(data.mode_config.pack_count);
    }
    if (cardsPerPack && data.mode_config?.cards_per_pack) {
      cardsPerPack.value = String(data.mode_config.cards_per_pack);
    }

    if (extraFields) {
      extraFields.innerHTML = `
        <div class="thematic-config-group">
          <label for="thematic-packs-count">Sobres temáticos post-draft</label>
          <select id="thematic-packs-count">
            <option value="0">0 (Desactivado)</option>
            <option value="1">1 sobre</option>
            <option value="2">2 sobres</option>
            <option value="3">3 sobres</option>
            <option value="4">4 sobres</option>
            <option value="5">5 sobres</option>
            <option value="6">6 sobres</option>
            <option value="7">7 sobres</option>
            <option value="8">8 sobres</option>
            <option value="9">9 sobres</option>
            <option value="10">10 sobres</option>
          </select>

          <label for="cards-per-thematic-pack">Cartas por sobre temático</label>
          <select id="cards-per-thematic-pack">
            <option value="3">3</option>
            <option value="4">4</option>
            <option value="5" selected>5</option>
            <option value="6">6</option>
            <option value="7">7</option>
            <option value="8">8</option>
            <option value="9">9</option>
            <option value="10">10</option>
            <option value="11">11</option>
            <option value="12">12</option>
            <option value="13">13</option>
            <option value="14">14</option>
            <option value="15">15</option>
          </select>

          <p id="thematic-packs-hint" class="thematic-config-hint"></p>
        </div>
      `;

      const thematicCountEl = document.getElementById("thematic-packs-count");
      const thematicSizeEl = document.getElementById("cards-per-thematic-pack");
      const hintEl = document.getElementById("thematic-packs-hint");

      const syncCubeThematicAvailability = (applyDefaultIfUnset = false) => {
        const selectedKey = cubeSelect ? cubeSelect.value : "";
        const selectedCube = cubes.find((c) => c.key === selectedKey);
        const packPoolCount = selectedCube ? Number(selectedCube.thematic_pack_count || 0) : 0;
        const hasPacks = packPoolCount > 0;

        if (!hasPacks) {
          if (thematicCountEl) {
            thematicCountEl.value = "0";
            thematicCountEl.disabled = true;
          }
          if (thematicSizeEl) thematicSizeEl.disabled = true;
          if (hintEl) {
            hintEl.textContent = "Este cubo todavía no tiene colección de sobres temáticos.";
          }
        } else {
          if (thematicCountEl) {
            if (applyDefaultIfUnset && data.mode_config?.thematic_packs_count === undefined) {
              thematicCountEl.value = "2";
            }
            thematicCountEl.disabled = !isHost;
          }
          if (thematicSizeEl) {
            thematicSizeEl.disabled = !isHost || (thematicCountEl && thematicCountEl.value === "0");
          }
          if (hintEl) {
            hintEl.textContent = `Incluye ${packPoolCount} sobres temáticos para consolidar sinergias al finalizar el draft.`;
          }
        }
      };

      if (thematicCountEl && data.mode_config?.thematic_packs_count !== undefined) {
        thematicCountEl.value = String(data.mode_config.thematic_packs_count);
      }
      if (thematicSizeEl && data.mode_config?.cards_per_thematic_pack !== undefined) {
        thematicSizeEl.value = String(data.mode_config.cards_per_thematic_pack);
      }

      if (thematicCountEl) {
        thematicCountEl.addEventListener("change", () => {
          if (thematicSizeEl) {
            thematicSizeEl.disabled = !isHost || thematicCountEl.value === "0";
          }
        });
      }

      if (cubeSelect) {
        cubeSelect.onchange = () => syncCubeThematicAvailability(false);
      }

      syncCubeThematicAvailability(true);
    }
  }

  readConfigFields(containerEl) {
    const cubeSelect = document.getElementById("cube-select");
    const packCount = document.getElementById("pack-count");
    const cardsPerPack = document.getElementById("cards-per-pack");
    const thematicCount = document.getElementById("thematic-packs-count");
    const thematicSize = document.getElementById("cards-per-thematic-pack");

    return {
      cube_key: cubeSelect ? cubeSelect.value : "",
      pack_count: packCount ? parseInt(packCount.value, 10) : 3,
      cards_per_pack: cardsPerPack ? parseInt(cardsPerPack.value, 10) : 5,
      thematic_packs_count: thematicCount ? parseInt(thematicCount.value, 10) : 0,
      cards_per_thematic_pack: thematicSize ? parseInt(thematicSize.value, 10) : 5,
    };
  }

  handleEvent(event, data, context) {
    const { sessionClient, isHost } = context;
    this.sessionClient = sessionClient;

    switch (event) {
      case "session_state":
        if (data.mode_config?.cube_title) {
          this.activeCubeTitle = data.mode_config.cube_title;
        }
        if (data.draft_state) {
          const ds = data.draft_state;
          this.currentPickedCards = ds.collection || [];
          this.renderPickedDrawer(sessionClient);

          if (ds.finished) {
            showScreen("draft");
            document.getElementById("draft-subtitle").textContent = "Draft finalizado";
            document.getElementById("draft-state").textContent = "";
            this.renderDraftResults(ds.collections, sessionClient, isHost);
          } else if (ds.phase === "thematic_packs") {
            showScreen("draft");
            this.thematicPackCatalog = ds.thematic_pack_catalog || [];
            this.thematicPacksRemaining = ds.thematic_packs_remaining ?? 0;
            this.cardsPerThematicPack = ds.cards_per_thematic_pack || 5;
            this.isOpeningThematicPack = false;
            this.isShowingThematicReveal = false;
            this.lastThematicProgress = {
              completed_players: ds.completed_players ?? 0,
              total_players: ds.total_players ?? 1,
            };
            this.renderThematicPackPhase(sessionClient);
          } else {
            showScreen("draft");
            if (ds.has_picked_this_step) {
              document.getElementById("draft-subtitle").textContent = `Ronda ${ds.round} / ${ds.total_rounds} — Paso ${ds.step}`;
              document.getElementById("draft-state").textContent = "";
              document.getElementById("draft-grid").innerHTML = `
                <div class="card empty-pack-msg" style="grid-column: 1 / -1; text-align: center; padding: 2rem;">
                  <h3>Carta elegida ✓</h3>
                  <p>Esperando al resto... <strong>(${ds.picked_count}/${ds.total_players})</strong></p>
                </div>
              `;
            } else if (ds.current_pack) {
              this.currentDraftPackId = ds.current_pack.pack_id;
              this.currentDraftCards = ds.current_pack.cards || [];
              document.getElementById("draft-subtitle").textContent = `Ronda ${ds.round} / ${ds.total_rounds} — Paso ${ds.step}`;
              if (ds.step === 1 && !this.openedDraftPackIds.has(ds.current_pack.pack_id)) {
                this.renderSealedPackStage({
                  title: this.activeCubeTitle || "Cube Draft",
                  badge: `Ronda ${ds.round} / ${ds.total_rounds}`,
                  subtitle: `${this.currentDraftCards.length} cartas · Nuevo sobre`,
                  accentColor: "#f59e0b",
                  coverImageUrl: "",
                  variant: "draft",
                  onOpened: () => {
                    this.openedDraftPackIds.add(ds.current_pack.pack_id);
                    document.getElementById("draft-state").textContent = `Elige 1 carta (${this.currentDraftCards.length} restantes)`;
                    this.renderPackCards(this.currentDraftCards, sessionClient, true);
                  },
                });
              } else {
                document.getElementById("draft-state").textContent = `Elige 1 carta (${this.currentDraftCards.length} restantes)`;
                this.renderPackCards(this.currentDraftCards, sessionClient, false);
              }
            }
          }
        }
        return true;

      case "draft_started":
        if (data.mode_config?.cube_title) {
          this.activeCubeTitle = data.mode_config.cube_title;
        }
        this.openedDraftPackIds.clear();
        showScreen("draft");
        logEvent("🎲 ¡El draft ha comenzado!");
        document.getElementById("draft-subtitle").textContent = "Abriendo el primer sobre...";
        document.getElementById("draft-state").textContent = "Preparando cartas...";
        return true;

      case "draft_open_pack":
        this.currentDraftPackId = data.pack_id;
        this.currentDraftCards = data.cards || [];
        showScreen("draft");
        document.getElementById("draft-subtitle").textContent = `Ronda ${data.round} / ${data.total_rounds} — Paso ${data.step}`;
        this.renderPickedDrawer(sessionClient);
        if (data.step === 1 && !this.openedDraftPackIds.has(data.pack_id)) {
          this.renderSealedPackStage({
            title: this.activeCubeTitle || "Cube Draft",
            badge: `Ronda ${data.round} / ${data.total_rounds}`,
            subtitle: `${this.currentDraftCards.length} cartas · Nuevo sobre`,
            accentColor: "#f59e0b",
            coverImageUrl: "",
            variant: "draft",
            onOpened: () => {
              this.openedDraftPackIds.add(data.pack_id);
              document.getElementById("draft-state").textContent = `Elige 1 carta (${data.remaining} restantes)`;
              this.renderPackCards(this.currentDraftCards, sessionClient, true);
            },
          });
        } else {
          document.getElementById("draft-state").textContent = `Elige 1 carta (${data.remaining} restantes)`;
          this.renderPackCards(this.currentDraftCards, sessionClient, false);
        }
        return true;

      case "draft_pick_confirmed":
        logEvent(`Has elegido: ${data.card.name}`);
        this.currentPickedCards = data.collection || [];
        document.getElementById("draft-state").textContent = "";
        document.getElementById("draft-grid").innerHTML = `
          <div class="card empty-pack-msg" style="grid-column: 1 / -1; text-align: center; padding: 2rem;">
            <h3>Carta elegida ✓</h3>
            <p>Esperando al resto...</p>
          </div>
        `;
        this.renderPickedDrawer(sessionClient);
        return true;

      case "draft_step_progress":
        if (data.picker !== sessionClient.currentUsername) {
          logEvent(`${data.picker} ha realizado su selección (${data.picked_count}/${data.total_players})`);
        }
        {
          const waitMsg = document.querySelector(".empty-pack-msg p");
          if (waitMsg) {
            waitMsg.innerHTML = `Esperando al resto... <strong>(${data.picked_count}/${data.total_players})</strong>`;
          }
        }
        return true;

      case "draft_round_start":
        logEvent(`--- INICIO DE LA RONDA ${data.round} DE ${data.total_rounds} ---`);
        return true;

      case "draft_thematic_phase_start":
        logEvent("🎁 ¡Fase de Sobres Temáticos! Elegí tus sobres para consolidar tu mazo.");
        showScreen("draft");
        this.thematicPackCatalog = data.packs || [];
        this.cardsPerThematicPack = data.cards_per_thematic_pack || 5;
        this.thematicPacksRemaining =
          (data.remaining_by_player && data.remaining_by_player[sessionClient.currentUsername]) ??
          data.thematic_packs_count ??
          0;
        this.isOpeningThematicPack = false;
        this.isShowingThematicReveal = false;
        this.pendingCompleteCollections = null;
        this.lastThematicProgress = {
          completed_players: 0,
          total_players: data.total_players || 1,
        };
        this.renderPickedDrawer(sessionClient);
        this.renderThematicPackPhase(sessionClient);
        return true;

      case "draft_thematic_pack_opened":
        this.isOpeningThematicPack = false;
        this.isShowingThematicReveal = true;
        this.currentPickedCards = data.collection || [];
        this.thematicPacksRemaining = data.packs_remaining ?? 0;
        logEvent(`🎁 Abriste ${data.pack?.name || "Sobre temático"} (+${(data.cards || []).length} cartas)`);
        this.renderPickedDrawer(sessionClient);
        {
          const catalogEntry = this.thematicPackCatalog.find(
            (p) => p.id === data.pack?.id || p.slug === data.pack?.slug
          );
          const packInfo = {
            ...(catalogEntry || {}),
            ...(data.pack || {}),
          };
          const pulledCards = data.cards || [];
          const subtitleEl = document.getElementById("draft-subtitle");
          if (subtitleEl) subtitleEl.textContent = `Sobre Temático: ${packInfo.name || "Sobre"}`;

          this.renderSealedPackStage({
            title: packInfo.name || "Sobre Temático",
            badge: "SOBRE TEMÁTICO",
            subtitle: `${pulledCards.length} cartas · Hacé click para abrir`,
            accentColor: packInfo.accent_color || "#f59e0b",
            coverImageUrl: packInfo.cover_image_url || "",
            coverCardName: packInfo.cover_card || "",
            variant: "thematic",
            onOpened: () => {
              this.renderThematicPackReveal(packInfo, pulledCards, sessionClient, isHost, true);
            },
          });
        }
        return true;

      case "draft_thematic_progress":
        this.lastThematicProgress = {
          completed_players: data.completed_players ?? 0,
          total_players: data.total_players ?? 1,
        };
        if (data.username !== sessionClient.currentUsername) {
          logEvent(`${data.username} abrió el sobre ${data.pack_name}`);
        }
        {
          const waitProgress = document.querySelector(".thematic-wait-progress");
          if (waitProgress) {
            waitProgress.innerHTML = `Esperando al resto de jugadores... <strong>(${data.completed_players}/${data.total_players})</strong>`;
          }
        }
        return true;

      case "draft_complete":
        logEvent("🎉 ¡El draft ha finalizado!");
        if (this.isShowingThematicReveal) {
          this.pendingCompleteCollections = data.collections;
          const actionsWrap = document.querySelector(".thematic-reveal-actions");
          if (actionsWrap) {
            actionsWrap.innerHTML = `
              <button type="button" class="btn-primary thematic-finish-btn">Ver colección final →</button>
            `;
            const finishBtn = actionsWrap.querySelector(".thematic-finish-btn");
            if (finishBtn) {
              finishBtn.addEventListener("click", () => {
                this.isShowingThematicReveal = false;
                const finalCollections = this.pendingCompleteCollections;
                this.pendingCompleteCollections = null;
                document.getElementById("draft-subtitle").textContent = "Draft finalizado";
                document.getElementById("draft-state").textContent = "";
                this.renderDraftResults(finalCollections, sessionClient, isHost);
              });
            }
          }
          return true;
        }
        showScreen("draft");
        document.getElementById("draft-subtitle").textContent = "Draft finalizado";
        document.getElementById("draft-state").textContent = "";
        this.renderDraftResults(data.collections, sessionClient, isHost);
        return true;
    }

    return false;
  }

  /**
   * Muestra un sobre sellado interactivo que, al clickearlo, ejecuta la animación
   * de rasgado/apertura y luego despliega las cartas mediante `onOpened`.
   */
  renderSealedPackStage({
    title,
    badge,
    subtitle,
    accentColor = "#f59e0b",
    coverImageUrl = "",
    coverCardName = "",
    variant = "draft",
    onOpened,
  }) {
    const grid = document.getElementById("draft-grid");
    const stateEl = document.getElementById("draft-state");
    if (!grid) return;

    if (stateEl) {
      stateEl.textContent = "Hacé click en el sobre para abrirlo";
    }

    grid.innerHTML = "";
    const stage = document.createElement("section");
    stage.className = "pack-open-stage";
    stage.style.setProperty("--pack-accent", accentColor);

    const artHtml = coverImageUrl
      ? `<img src="${coverImageUrl}" alt="${coverCardName || title}" class="booster-pack-art-img" />`
      : `
        <div class="booster-pack-emblem" aria-hidden="true">
          <svg viewBox="0 0 80 80" width="64" height="64" fill="none">
            <polygon points="40,6 70,23 70,57 40,74 10,57 10,23" stroke="currentColor" stroke-width="2.2" fill="rgba(245, 158, 11, 0.08)"/>
            <polygon points="40,16 61,28 61,52 40,64 19,52 19,28" stroke="currentColor" stroke-width="1.4" fill="none" opacity="0.65"/>
            <path d="M40 24L45.5 34.5L56 40L45.5 45.5L40 56L34.5 45.5L24 40L34.5 34.5L40 24Z" fill="currentColor"/>
          </svg>
        </div>
      `;

    stage.innerHTML = `
      <button type="button" class="booster-pack booster-pack--${variant}" aria-label="Abrir sobre ${title}">
        <span class="booster-pack-top-flap" aria-hidden="true">
          <span class="booster-pack-crimp"></span>
          <span class="booster-pack-tear-line"></span>
        </span>
        <span class="booster-pack-body">
          <span class="booster-pack-foil-sheen" aria-hidden="true"></span>
          <span class="booster-pack-badge">${badge || "BOOSTER PACK"}</span>
          <span class="booster-pack-art-frame">
            ${artHtml}
          </span>
          <span class="booster-pack-title">${title}</span>
          <span class="booster-pack-meta">${subtitle || ""}</span>
        </span>
        <span class="booster-pack-bottom-crimp" aria-hidden="true"></span>
        <span class="booster-pack-burst" aria-hidden="true"></span>
      </button>
      <p class="pack-open-prompt">Click para rasgar y abrir el sobre</p>
    `;

    const packBtn = stage.querySelector(".booster-pack");
    const promptEl = stage.querySelector(".pack-open-prompt");
    let opened = false;

    packBtn.addEventListener("click", () => {
      if (opened) return;
      opened = true;
      packBtn.classList.add("is-opening");
      packBtn.disabled = true;
      if (promptEl) promptEl.classList.add("is-hidden");
      if (stateEl) stateEl.textContent = "Abriendo sobre...";

      window.setTimeout(() => {
        if (typeof onOpened === "function") {
          onOpened();
        }
      }, 620);
    });

    grid.appendChild(stage);
  }

  /**
   * Construye una carta con dorso clásico de Yu-Gi-Oh que se voltea en 3D al clickearla.
   * Una vez revelada, un segundo click ejecuta `onInspect()`.
   */
  createFlipRevealCardElement(card, { index = 0, startFaceDown = false, onInspect, onFlipped, extraClass = "" } = {}) {
    const cardEl = document.createElement("div");
    cardEl.className = `draft-card-only-img ${extraClass}`.trim();
    if (startFaceDown) {
      cardEl.classList.add("pack-card-deal-in", "ygo-flip-card");
      cardEl.style.setProperty("--card-index", String(index));
    }

    const frontHtml = card.image_url
      ? `<img src="${card.image_url}" alt="${card.name}" class="card-image-full" loading="lazy" />`
      : `<div class="card-image-fallback-full"><span>${card.name}</span></div>`;

    if (!startFaceDown) {
      cardEl.innerHTML = frontHtml;
      cardEl.addEventListener("click", () => {
        if (typeof onInspect === "function") onInspect();
      });
      return cardEl;
    }

    cardEl.dataset.flipped = "false";
    cardEl.innerHTML = `
      <div class="ygo-flip-inner">
        <div class="ygo-card-back" aria-label="Carta boca abajo, hacé click para revelar">
          <div class="ygo-card-back-frame">
            <div class="ygo-card-back-vortex"></div>
          </div>
        </div>
        <div class="ygo-card-front">
          ${frontHtml}
        </div>
      </div>
    `;

    cardEl.addEventListener("click", () => {
      if (cardEl.dataset.flipped !== "true") {
        cardEl.dataset.flipped = "true";
        cardEl.classList.add("is-flipped");
        if (typeof onFlipped === "function") onFlipped();
        return;
      }
      if (typeof onInspect === "function") onInspect();
    });

    return cardEl;
  }

  /**
   * Renderiza las cartas del sobre activo mostrando únicamente la imagen entera como marco clickeable.
   */
  renderPackCards(cards, sessionClient, animateEntrance = false) {
    const grid = document.getElementById("draft-grid");
    if (!grid) return;
    grid.innerHTML = "";

    let unflippedCount = animateEntrance ? cards.length : 0;
    let revealAllBar = null;
    const cardElements = [];

    const syncRevealAllBar = () => {
      if (!revealAllBar) return;
      if (unflippedCount <= 0) {
        revealAllBar.remove();
        revealAllBar = null;
      }
    };

    if (animateEntrance && cards.length > 0) {
      revealAllBar = document.createElement("div");
      revealAllBar.className = "pack-reveal-all-bar";
      revealAllBar.innerHTML = `
        <span class="pack-reveal-all-hint">Hacé click en cada carta para revelarla</span>
        <button type="button" class="btn-small pack-reveal-all-btn">Revelar todas</button>
      `;
      revealAllBar.querySelector(".pack-reveal-all-btn").addEventListener("click", () => {
        cardElements.forEach((el, idx) => {
          if (el.dataset.flipped !== "true") {
            window.setTimeout(() => {
              if (el.dataset.flipped !== "true") {
                el.dataset.flipped = "true";
                el.classList.add("is-flipped");
                unflippedCount = Math.max(0, unflippedCount - 1);
                syncRevealAllBar();
              }
            }, idx * 45);
          }
        });
      });
      grid.appendChild(revealAllBar);
    }

    cards.forEach((card, index) => {
      const cardEl = this.createFlipRevealCardElement(card, {
        index,
        startFaceDown: animateEntrance,
        onFlipped: () => {
          unflippedCount = Math.max(0, unflippedCount - 1);
          syncRevealAllBar();
        },
        onInspect: () => {
          this.openCardModal(card, sessionClient, true);
        },
      });
      const cardKey = card.draft_card_key;
      if (cardKey && this.markedCardKeys.has(cardKey)) cardEl.classList.add("is-marked");
      cardEl.dataset.draftCardKey = cardKey || "";

      cardElements.push(cardEl);
      grid.appendChild(cardEl);
    });
  }

  /**
   * Renderiza la fase post-draft de selección de sobres temáticos.
   */
  renderThematicPackPhase(sessionClient) {
    const grid = document.getElementById("draft-grid");
    const subtitle = document.getElementById("draft-subtitle");
    const stateEl = document.getElementById("draft-state");
    if (!grid) return;

    this.isShowingThematicReveal = false;

    if (subtitle) {
      subtitle.textContent = "Fase de Sobres Temáticos";
    }

    if (this.thematicPacksRemaining <= 0) {
      if (stateEl) stateEl.textContent = "Sobres completados ✓";
      const progress = this.lastThematicProgress || { completed_players: 1, total_players: 1 };
      grid.innerHTML = `
        <div class="card empty-pack-msg" style="grid-column: 1 / -1; text-align: center; padding: 2rem;">
          <h3>Todos tus sobres temáticos fueron abiertos ✓</h3>
          <p class="thematic-wait-progress">Esperando al resto de jugadores... <strong>(${progress.completed_players}/${progress.total_players})</strong></p>
        </div>
      `;
      return;
    }

    const plural = this.thematicPacksRemaining === 1 ? "sobre restante" : "sobres restantes";
    if (stateEl) {
      stateEl.textContent = `Elegí un sobre temático (${this.thematicPacksRemaining} ${plural} · ${this.cardsPerThematicPack} cartas c/u)`;
    }

    grid.innerHTML = "";
    const wrapper = document.createElement("section");
    wrapper.className = "thematic-packs-section";

    const packsGrid = document.createElement("div");
    packsGrid.className = "thematic-packs-grid";

    this.thematicPackCatalog.forEach((pack) => {
      const card = document.createElement("button");
      card.type = "button";
      card.className = "booster-pack booster-pack--thematic booster-pack--selector";
      card.style.setProperty("--pack-accent", pack.accent_color || "#f59e0b");
      card.disabled = this.isOpeningThematicPack;
      card.setAttribute("aria-label", `Ver contenido del sobre ${pack.name}`);

      const artHtml = pack.cover_image_url
        ? `<img src="${pack.cover_image_url}" alt="${pack.cover_card || pack.name}" class="booster-pack-art-img" loading="lazy" />`
        : `<div class="thematic-pack-cover-fallback">${pack.name}</div>`;

      card.innerHTML = `
        <span class="booster-pack-top-flap" aria-hidden="true">
          <span class="booster-pack-crimp"></span>
          <span class="booster-pack-tear-line"></span>
        </span>
        <span class="booster-pack-body">
          <span class="booster-pack-foil-sheen" aria-hidden="true"></span>
          <span class="booster-pack-badge">${pack.card_count} CARTAS</span>
          <span class="booster-pack-art-frame">
            ${artHtml}
          </span>
          <span class="booster-pack-title">${pack.name}</span>
          <span class="booster-pack-meta">Ver cartas y abrir</span>
        </span>
        <span class="booster-pack-bottom-crimp" aria-hidden="true"></span>
      `;

      card.addEventListener("click", () => {
        if (this.isOpeningThematicPack || this.thematicPacksRemaining <= 0) return;
        this.openThematicPackModal(pack, sessionClient);
      });

      packsGrid.appendChild(card);
    });

    wrapper.appendChild(packsGrid);
    grid.appendChild(wrapper);
  }

  /**
   * Abre un modal estilo detalle de carta mostrando el sobre temático y las cartas que puede contener.
   */
  openThematicPackModal(pack, sessionClient) {
    let modal = document.getElementById("thematic-pack-modal");
    if (!modal) {
      modal = document.createElement("div");
      modal.id = "thematic-pack-modal";
      modal.className = "modal-overlay hidden";
      modal.setAttribute("aria-hidden", "true");
      modal.innerHTML = `
        <div class="modal thematic-pack-modal">
          <button id="thematic-pack-modal-close" class="modal-close" type="button" aria-label="Cerrar detalles del sobre">×</button>
          <div class="modal-card thematic-pack-modal-card">
            <div class="modal-card-image thematic-pack-modal-visual" id="thematic-pack-modal-visual"></div>
            <div class="modal-card-info thematic-pack-modal-info">
              <h2 id="thematic-pack-modal-name"></h2>
              <p id="thematic-pack-modal-meta" class="card-meta"></p>
              <p id="thematic-pack-modal-desc" class="card-desc"></p>
              <div id="thematic-pack-modal-actions" class="modal-card-actions"></div>
              <div class="thematic-pack-pool-header">
                <span>Cartas que puede contener este sobre</span>
                <span id="thematic-pack-pool-count" class="thematic-pack-pool-count"></span>
              </div>
              <ul id="thematic-pack-modal-list" class="thematic-pack-card-list"></ul>
            </div>
          </div>
        </div>
      `;
      document.body.appendChild(modal);

      const closeBtn = modal.querySelector("#thematic-pack-modal-close");
      if (closeBtn) {
        closeBtn.addEventListener("click", () => this.closeThematicPackModal());
      }
      modal.addEventListener("click", (event) => {
        if (event.target === modal) {
          this.closeThematicPackModal();
        }
      });
    }

    const modalCard = modal.querySelector(".thematic-pack-modal");
    if (modalCard) {
      modalCard.style.setProperty("--pack-accent", pack.accent_color || "#f59e0b");
    }

    const visualEl = modal.querySelector("#thematic-pack-modal-visual");
    const nameEl = modal.querySelector("#thematic-pack-modal-name");
    const metaEl = modal.querySelector("#thematic-pack-modal-meta");
    const descEl = modal.querySelector("#thematic-pack-modal-desc");
    const actionsEl = modal.querySelector("#thematic-pack-modal-actions");
    const countEl = modal.querySelector("#thematic-pack-pool-count");
    const listEl = modal.querySelector("#thematic-pack-modal-list");

    const artHtml = pack.cover_image_url
      ? `<img src="${pack.cover_image_url}" alt="${pack.cover_card || pack.name}" class="booster-pack-art-img" />`
      : `<div class="thematic-pack-cover-fallback">${pack.name}</div>`;

    visualEl.innerHTML = `
      <div class="booster-pack booster-pack--thematic booster-pack--preview" style="--pack-accent: ${pack.accent_color || "#f59e0b"};">
        <span class="booster-pack-top-flap" aria-hidden="true">
          <span class="booster-pack-crimp"></span>
          <span class="booster-pack-tear-line"></span>
        </span>
        <span class="booster-pack-body">
          <span class="booster-pack-badge">SOBRE TEMÁTICO</span>
          <span class="booster-pack-art-frame">
            ${artHtml}
          </span>
          <span class="booster-pack-title">${pack.name}</span>
          <span class="booster-pack-meta">${pack.card_count} cartas en el pool</span>
        </span>
        <span class="booster-pack-bottom-crimp" aria-hidden="true"></span>
      </div>
    `;

    const poolCards = Array.isArray(pack.cards) ? pack.cards : [];
    nameEl.textContent = pack.name || "Sobre Temático";
    metaEl.textContent = `${pack.card_count || poolCards.length} cartas posibles · Obtenés ${this.cardsPerThematicPack} cartas al azar (todas van a tu colección)`;
    descEl.textContent = pack.description || "";
    if (countEl) countEl.textContent = `${poolCards.length}`;

    actionsEl.innerHTML = "";
    const openBtn = document.createElement("button");
    openBtn.type = "button";
    openBtn.className = "btn-primary";
    openBtn.style.width = "100%";
    openBtn.disabled = this.isOpeningThematicPack || this.thematicPacksRemaining <= 0;
    openBtn.textContent = `Abrir este sobre (+${this.cardsPerThematicPack} cartas) 🎁`;
    openBtn.addEventListener("click", () => {
      if (this.isOpeningThematicPack || this.thematicPacksRemaining <= 0) return;
      this.closeThematicPackModal();
      this.isOpeningThematicPack = true;
      document.querySelectorAll(".thematic-packs-grid .booster-pack").forEach((btn) => {
        btn.disabled = true;
      });
      const stateEl = document.getElementById("draft-state");
      if (stateEl) stateEl.textContent = `Abriendo ${pack.name}...`;
      sessionClient.send({
        action: "draft_open_thematic_pack",
        pack_id: pack.id,
      });
    });
    actionsEl.appendChild(openBtn);

    listEl.innerHTML = "";
    if (poolCards.length === 0) {
      listEl.innerHTML = `<li class="thematic-pack-card-item thematic-pack-card-item--empty">Lista de cartas no disponible.</li>`;
    } else {
      poolCards.forEach((cardName) => {
        const li = document.createElement("li");
        li.className = "thematic-pack-card-item";
        const nameSpan = document.createElement("span");
        nameSpan.textContent = cardName;
        const wikiLink = document.createElement("a");
        wikiLink.className = "thematic-pack-card-wiki";
        wikiLink.href = `https://yugioh.fandom.com/wiki/${encodeURIComponent(cardName)}`;
        wikiLink.target = "_blank";
        wikiLink.rel = "noopener noreferrer";
        wikiLink.title = `Ver ${cardName} en Yu-Gi-Oh! Wiki`;
        wikiLink.setAttribute("aria-label", `Abrir ${cardName} en Yu-Gi-Oh! Wiki`);
        wikiLink.textContent = "🌐";
        li.append(nameSpan, wikiLink);
        listEl.appendChild(li);
      });
    }

    modal.classList.remove("hidden");
    modal.setAttribute("aria-hidden", "false");
  }

  closeThematicPackModal() {
    const modal = document.getElementById("thematic-pack-modal");
    if (modal) {
      modal.classList.add("hidden");
      modal.setAttribute("aria-hidden", "true");
    }
  }

  /**
   * Muestra las cartas recién obtenidas de un sobre temático (ya añadidas a la colección).
   */
  renderThematicPackReveal(pack, cards, sessionClient, isHost, animateEntrance = false) {
    const grid = document.getElementById("draft-grid");
    const subtitle = document.getElementById("draft-subtitle");
    const stateEl = document.getElementById("draft-state");
    if (!grid) return;

    const packName = pack?.name || "Sobre temático";
    if (subtitle) subtitle.textContent = `Sobre abierto: ${packName}`;
    if (stateEl) {
      stateEl.textContent = `Todas estas ${cards.length} cartas se agregaron a tu colección ✓`;
    }

    grid.innerHTML = "";
    const section = document.createElement("section");
    section.className = "thematic-reveal-section";
    section.style.setProperty("--pack-accent", pack?.accent_color || "#f59e0b");

    const cardsGrid = document.createElement("div");
    cardsGrid.className = "thematic-reveal-grid";

    let unflippedCount = animateEntrance ? cards.length : 0;
    let revealAllBar = null;
    const cardElements = [];

    const syncRevealAllBar = () => {
      if (!revealAllBar) return;
      if (unflippedCount <= 0) {
        revealAllBar.remove();
        revealAllBar = null;
      }
    };

    if (animateEntrance && cards.length > 0) {
      revealAllBar = document.createElement("div");
      revealAllBar.className = "pack-reveal-all-bar";
      revealAllBar.innerHTML = `
        <span class="pack-reveal-all-hint">Hacé click en cada carta para revelarla</span>
        <button type="button" class="btn-small pack-reveal-all-btn">Revelar todas</button>
      `;
      revealAllBar.querySelector(".pack-reveal-all-btn").addEventListener("click", () => {
        cardElements.forEach((el, idx) => {
          if (el.dataset.flipped !== "true") {
            window.setTimeout(() => {
              if (el.dataset.flipped !== "true") {
                el.dataset.flipped = "true";
                el.classList.add("is-flipped");
                unflippedCount = Math.max(0, unflippedCount - 1);
                syncRevealAllBar();
              }
            }, idx * 55);
          }
        });
      });
      section.appendChild(revealAllBar);
    }

    cards.forEach((card, index) => {
      const cardEl = this.createFlipRevealCardElement(card, {
        index,
        startFaceDown: animateEntrance,
        extraClass: "thematic-reveal-card",
        onFlipped: () => {
          unflippedCount = Math.max(0, unflippedCount - 1);
          syncRevealAllBar();
        },
        onInspect: () => {
          this.openCardModal(card, sessionClient, false);
        },
      });
      cardElements.push(cardEl);
      cardsGrid.appendChild(cardEl);
    });

    const actions = document.createElement("div");
    actions.className = "thematic-reveal-actions";

    if (this.pendingCompleteCollections) {
      const finishBtn = document.createElement("button");
      finishBtn.type = "button";
      finishBtn.className = "btn-primary thematic-finish-btn";
      finishBtn.textContent = "Ver colección final →";
      finishBtn.addEventListener("click", () => {
        this.isShowingThematicReveal = false;
        const finalCollections = this.pendingCompleteCollections;
        this.pendingCompleteCollections = null;
        if (subtitle) subtitle.textContent = "Draft finalizado";
        if (stateEl) stateEl.textContent = "";
        this.renderDraftResults(finalCollections, sessionClient, isHost);
      });
      actions.appendChild(finishBtn);
    } else if (this.thematicPacksRemaining > 0) {
      const nextBtn = document.createElement("button");
      nextBtn.type = "button";
      nextBtn.className = "btn-primary";
      const plural = this.thematicPacksRemaining === 1 ? "sobre restante" : "sobres restantes";
      nextBtn.textContent = `Elegir otro sobre (${this.thematicPacksRemaining} ${plural})`;
      nextBtn.addEventListener("click", () => {
        this.renderThematicPackPhase(sessionClient);
      });
      actions.appendChild(nextBtn);
    } else {
      const waitBtn = document.createElement("button");
      waitBtn.type = "button";
      waitBtn.className = "btn-primary";
      waitBtn.textContent = "Continuar";
      waitBtn.addEventListener("click", () => {
        this.renderThematicPackPhase(sessionClient);
      });
      actions.appendChild(waitBtn);
    }

    section.append(cardsGrid, actions);
    grid.appendChild(section);
  }

  /**
   * Renderiza el apartado inferior de cartas elegidas con botón desplegable y miniaturas interactiva.
   */
  renderPickedDrawer(sessionClient) {
    const drawer = document.getElementById("draft-picked");
    const list = document.getElementById("draft-picked-list");
    const summary = document.getElementById("draft-picked-summary");
    const toggleBtn = document.getElementById("btn-toggle-picked-cards");
    if (!drawer || !list) return;

    if (this.currentPickedCards.length > 0) {
      drawer.classList.remove("hidden");
    }

    if (toggleBtn) {
      toggleBtn.innerHTML = `Mis cartas elegidas <span class="draft-picked-count">${this.currentPickedCards.length}</span><span class="draft-picked-chevron" aria-hidden="true">⌄</span>`;
    }

    if (summary) {
      if (this.currentPickedCards.length > 0) {
        summary.innerHTML = buildCardTypeSummaryHtml(this.currentPickedCards);
        summary.classList.remove("hidden");
      } else {
        summary.innerHTML = "";
        summary.classList.add("hidden");
      }
    }

    list.innerHTML = "";

    if (this.currentPickedCards.length === 0) {
      list.innerHTML = `<div style="padding: 1rem; text-align: center; color: var(--text-muted); font-size: 0.9rem;">Aún no has elegido ninguna carta.</div>`;
      return;
    }

    this.currentPickedCards.forEach((c, index) => {
      const item = document.createElement("article");
      item.className = "picked-card-item";
      const stats = [
        c.type,
        c.race,
        c.level !== undefined && c.level !== null ? `Nivel ${c.level} ★` : null,
        c.atk !== undefined && c.atk !== null ? `ATK ${c.atk}` : null,
        c.def !== undefined && c.def !== null ? `DEF ${c.def}` : null,
      ].filter(Boolean).join(" · ");
      const nameButton = document.createElement("button");
      nameButton.className = "picked-card-name";
      nameButton.type = "button";
      nameButton.setAttribute("aria-expanded", "false");
      nameButton.setAttribute("aria-controls", `picked-card-detail-${index}`);
      const name = document.createElement("span");
      name.textContent = c.name || "Carta sin nombre";
      const chevron = document.createElement("span");
      chevron.className = "picked-card-chevron";
      chevron.setAttribute("aria-hidden", "true");
      chevron.textContent = "⌄";
      nameButton.append(name, chevron);

      const detail = document.createElement("div");
      detail.className = "picked-card-detail hidden";
      detail.id = `picked-card-detail-${index}`;
      let image;
      if (c.image_url) {
        image = document.createElement("img");
        image.src = c.image_url;
        image.alt = c.name || "Carta";
        image.loading = "lazy";
        image.className = "picked-card-detail-image";
      } else {
        image = document.createElement("div");
        image.className = "picked-card-detail-image picked-card-detail-fallback";
        image.textContent = c.name || "Carta sin imagen";
      }
      const info = document.createElement("div");
      info.className = "picked-card-detail-info";
      const wikiLink = document.createElement("a");
      wikiLink.className = "picked-card-wiki-link";
      wikiLink.href = `https://yugioh.fandom.com/wiki/${encodeURIComponent(c.name || "")}`;
      wikiLink.target = "_blank";
      wikiLink.rel = "noopener noreferrer";
      wikiLink.setAttribute("aria-label", `Abrir ${c.name || "la carta"} en Yu-Gi-Oh! Wiki`);
      wikiLink.title = "Ver carta en Yu-Gi-Oh! Wiki";
      wikiLink.textContent = "🌐";
      info.appendChild(wikiLink);
      if (stats) {
        const meta = document.createElement("p");
        meta.className = "picked-card-detail-meta";
        meta.textContent = stats;
        info.appendChild(meta);
      }
      if (c.desc) {
        const description = document.createElement("p");
        description.className = "picked-card-detail-desc";
        description.textContent = c.desc;
        info.appendChild(description);
      }
      detail.append(image, info);
      item.append(nameButton, detail);
      nameButton.addEventListener("click", () => {
        const opening = detail.classList.contains("hidden");
        detail.classList.toggle("hidden", !opening);
        nameButton.setAttribute("aria-expanded", String(opening));
      });
      list.appendChild(item);
    });
  }

  renderDraftResults(collections, sessionClient, isHost) {
    const grid = document.getElementById("draft-grid");
    if (!grid) return;

    const myCollection = collections[sessionClient.currentUsername] || [];
    this.currentPickedCards = myCollection;
    this.renderPickedDrawer(sessionClient);
    const pickedDrawer = document.getElementById("draft-picked");
    if (pickedDrawer) pickedDrawer.classList.add("hidden");
    const names = myCollection.map((card) => card.name).filter(Boolean).join("\n");
    const summaryHtml = myCollection.length > 0
      ? `<div class="draft-picked-summary draft-results-summary" aria-label="Resumen por tipo de carta">${buildCardTypeSummaryHtml(myCollection)}</div>`
      : "";
    grid.innerHTML = `
      <section class="draft-results-simple">
        <h2>Tus cartas (${myCollection.length})</h2>
        ${summaryHtml}
        <textarea class="draft-results-names" aria-label="Nombres de tus cartas" wrap="off" readonly></textarea>
        <button class="btn-primary draft-results-copy" type="button">Copiar nombres</button>
        <span class="draft-results-copy-status" role="status" aria-live="polite"></span>
      </section>`;

    const namesField = grid.querySelector(".draft-results-names");
    const copyButton = grid.querySelector(".draft-results-copy");
    const copyStatus = grid.querySelector(".draft-results-copy-status");
    namesField.value = names;
    copyButton.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(names);
        copyStatus.textContent = "Copiado al portapapeles.";
      } catch {
        namesField.focus();
        namesField.select();
        copyStatus.textContent = "Texto seleccionado; cópialo desde aquí.";
      }
    });

    const btnBack = document.getElementById("btn-back-to-lobby-draft");
    if (btnBack) btnBack.classList.remove("hidden");
  }

  openCardModal(card, sessionClient, allowPick = true) {
    this.currentDetailCard = card;

    const modal = document.getElementById("card-detail-modal");
    const nameEl = document.getElementById("modal-card-name");
    const typeEl = document.getElementById("modal-card-type");
    const subtypeEl = document.getElementById("modal-card-subtype");
    const statsEl = document.getElementById("modal-card-stats");
    const descEl = document.getElementById("modal-card-desc");
    const imgEl = document.getElementById("modal-card-image");
    const actionsEl = document.getElementById("modal-card-actions");

    if (!modal) return;

    nameEl.textContent = card.name || "Carta";
    typeEl.textContent = card.type ? `Tipo: ${card.type}` : "";
    subtypeEl.textContent = card.race ? `Raza / Atributo: ${card.race} ${card.attribute ? "/ " + card.attribute : ""}` : "";

    let statsStr = "";
    if (card.level !== undefined && card.level !== null) statsStr += `Nivel: ${card.level} ★  `;
    if (card.atk !== undefined && card.atk !== null) statsStr += `ATK: ${card.atk}  `;
    if (card.def !== undefined && card.def !== null) statsStr += `DEF: ${card.def}`;
    statsEl.textContent = statsStr;

    descEl.textContent = card.desc || "Sin descripción.";

    if (card.image_url) {
      imgEl.innerHTML = `<img src="${card.image_url}" alt="${card.name}" style="max-width: 100%; border-radius: 8px;" />`;
    } else {
      imgEl.innerHTML = `<div class="draft-card-fallback" style="padding: 2rem;">${card.name}</div>`;
    }

    if (allowPick) {
      actionsEl.innerHTML = `
        <button id="btn-modal-pick-card" class="btn-primary" style="width: 100%;">Elegir esta carta 🎴</button>
      `;

      const markButton = document.createElement("button");
      markButton.className = "btn-modal-mark-card";
      markButton.type = "button";
      const updateMarkButton = () => {
        const marked = Boolean(card.draft_card_key && this.markedCardKeys.has(card.draft_card_key));
        markButton.textContent = marked ? "★ Marcada" : "☆ Marcar carta";
        markButton.setAttribute("aria-pressed", String(marked));
      };
      updateMarkButton();
      markButton.addEventListener("click", () => {
        if (!card.draft_card_key) return;
        if (this.markedCardKeys.has(card.draft_card_key)) {
          this.markedCardKeys.delete(card.draft_card_key);
        } else {
          this.markedCardKeys.add(card.draft_card_key);
        }
        const cardEl = [...document.querySelectorAll(".draft-card-only-img")]
          .find((element) => element.dataset.draftCardKey === card.draft_card_key);
        if (cardEl) cardEl.classList.toggle("is-marked", this.markedCardKeys.has(card.draft_card_key));
        updateMarkButton();
      });
      actionsEl.appendChild(markButton);

      document.getElementById("btn-modal-pick-card").onclick = () => {
        this.closeCardModal();
        sessionClient.send({
          action: "draft_pick_card",
          card_name: card.name,
        });
      };
    } else {
      actionsEl.innerHTML = `
        <div style="padding: 0.6rem; text-align: center; color: var(--accent-gold); background: rgba(245, 158, 11, 0.1); border: 1px solid var(--border-gold); border-radius: var(--radius-sm); font-size: 0.9rem; font-weight: 600;">
          Carta en colección ✓
        </div>
      `;
    }

    const wikiLink = document.createElement("a");
    wikiLink.className = "picked-card-wiki-link modal-card-wiki-link";
    wikiLink.href = `https://yugioh.fandom.com/wiki/${encodeURIComponent(card.name || "")}`;
    wikiLink.target = "_blank";
    wikiLink.rel = "noopener noreferrer";
    wikiLink.setAttribute("aria-label", `Abrir ${card.name || "la carta"} en Yu-Gi-Oh! Wiki`);
    wikiLink.title = "Ver carta en Yu-Gi-Oh! Wiki";
    wikiLink.textContent = "🌐";
    actionsEl.appendChild(wikiLink);

    modal.classList.remove("hidden");
  }

  closeCardModal() {
    const modal = document.getElementById("card-detail-modal");
    if (modal) modal.classList.add("hidden");
  }
}
