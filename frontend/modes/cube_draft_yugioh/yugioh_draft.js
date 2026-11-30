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
  }

  resetState() {
    this.currentDraftCards = [];
    this.currentPickedCards = [];
    this.currentDraftPackId = null;
    this.currentDetailCard = null;
    this.lastCompletedCollection = [];
    this.sessionClient = null;
    this.markedCardKeys = new Set();
  }

  renderConfigFields(containerEl, data, isHost) {
    const cubes = data.available_cubes || [];

    const cubeSelect = document.getElementById("cube-select");
    const packCount = document.getElementById("pack-count");
    const cardsPerPack = document.getElementById("cards-per-pack");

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
  }

  readConfigFields(containerEl) {
    const cubeSelect = document.getElementById("cube-select");
    const packCount = document.getElementById("pack-count");
    const cardsPerPack = document.getElementById("cards-per-pack");

    return {
      cube_key: cubeSelect ? cubeSelect.value : "",
      pack_count: packCount ? parseInt(packCount.value, 10) : 3,
      cards_per_pack: cardsPerPack ? parseInt(cardsPerPack.value, 10) : 5,
    };
  }

  handleEvent(event, data, context) {
    const { sessionClient, isHost } = context;
    this.sessionClient = sessionClient;

    switch (event) {
      case "session_state":
        if (data.draft_state) {
          const ds = data.draft_state;
          this.currentPickedCards = ds.collection || [];
          this.renderPickedDrawer(sessionClient);

          if (ds.finished) {
            showScreen("draft");
            document.getElementById("draft-subtitle").textContent = "Draft finalizado";
            document.getElementById("draft-state").textContent = "Todas las rondas han completado. Revisa las colecciones de cartas.";
            this.renderDraftResults(ds.collections, sessionClient, isHost);
          } else {
            showScreen("draft");
            if (ds.has_picked_this_step) {
              document.getElementById("draft-subtitle").textContent = `Ronda ${ds.round} / ${ds.total_rounds} — Paso ${ds.step}`;
              document.getElementById("draft-state").textContent = `Carta elegida. Esperando a los demás jugadores... (${ds.picked_count}/${ds.total_players})`;
              document.getElementById("draft-grid").innerHTML = `
                <div class="card empty-pack-msg" style="grid-column: 1 / -1; text-align: center; padding: 2rem;">
                  <h3>Carta elegida ✓</h3>
                  <p>Esperando a que el resto de los jugadores completen su selección... <strong>(${ds.picked_count}/${ds.total_players})</strong></p>
                </div>
              `;
            } else if (ds.current_pack) {
              this.currentDraftPackId = ds.current_pack.pack_id;
              this.currentDraftCards = ds.current_pack.cards || [];
              document.getElementById("draft-subtitle").textContent = `Ronda ${ds.round} / ${ds.total_rounds} — Paso ${ds.step}`;
              document.getElementById("draft-state").textContent = `Selecciona 1 carta de las ${this.currentDraftCards.length} restantes`;
              this.renderPackCards(this.currentDraftCards, sessionClient);
            }
          }
        }
        return true;

      case "draft_started":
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
        document.getElementById("draft-state").textContent = `Selecciona 1 carta de las ${data.remaining} restantes`;
        this.renderPackCards(this.currentDraftCards, sessionClient);
        this.renderPickedDrawer(sessionClient);
        return true;

      case "draft_pick_confirmed":
        logEvent(`Has elegido: ${data.card.name}`);
        this.currentPickedCards = data.collection || [];
        document.getElementById("draft-state").textContent = "Carta elegida. Esperando a los demás jugadores...";
        document.getElementById("draft-grid").innerHTML = `
          <div class="card empty-pack-msg" style="grid-column: 1 / -1; text-align: center; padding: 2rem;">
            <h3>Carta elegida ✓</h3>
            <p>Esperando a que el resto de los jugadores completen su selección...</p>
          </div>
        `;
        this.renderPickedDrawer(sessionClient);
        return true;

      case "draft_step_progress":
        if (data.picker !== sessionClient.currentUsername) {
          logEvent(`${data.picker} ha realizado su selección (${data.picked_count}/${data.total_players})`);
        }
        {
          const stateEl = document.getElementById("draft-state");
          if (stateEl && stateEl.textContent.includes("Esperando")) {
            stateEl.textContent = `Carta elegida. Esperando a los demás jugadores... (${data.picked_count}/${data.total_players})`;
          }
          const waitMsg = document.querySelector(".empty-pack-msg p");
          if (waitMsg) {
            waitMsg.innerHTML = `Esperando a que el resto de los jugadores completen su selección... <strong>(${data.picked_count}/${data.total_players})</strong>`;
          }
        }
        return true;

      case "draft_round_start":
        logEvent(`--- INICIO DE LA RONDA ${data.round} DE ${data.total_rounds} ---`);
        return true;

      case "draft_complete":
        logEvent("🎉 ¡El draft ha finalizado!");
        showScreen("draft");
        document.getElementById("draft-subtitle").textContent = "Draft finalizado";
        document.getElementById("draft-state").textContent = "Todas las rondas han completado. Revisa las colecciones de cartas.";
        this.renderDraftResults(data.collections, sessionClient, isHost);
        return true;
    }

    return false;
  }

  /**
   * Renderiza las cartas del sobre activo mostrando únicamente la imagen entera como marco clickeable.
   */
  renderPackCards(cards, sessionClient) {
    const grid = document.getElementById("draft-grid");
    if (!grid) return;
    grid.innerHTML = "";

    cards.forEach((card) => {
      const cardEl = document.createElement("div");
      cardEl.className = "draft-card-only-img";
      const cardKey = card.draft_card_key;
      if (cardKey && this.markedCardKeys.has(cardKey)) cardEl.classList.add("is-marked");
      cardEl.dataset.draftCardKey = cardKey || "";

      if (card.image_url) {
        cardEl.innerHTML = `<img src="${card.image_url}" alt="${card.name}" class="card-image-full" loading="lazy" />`;
      } else {
        cardEl.innerHTML = `<div class="card-image-fallback-full"><span>${card.name}</span></div>`;
      }

      cardEl.addEventListener("click", () => {
        this.openCardModal(card, sessionClient, true);
      });

      grid.appendChild(cardEl);
    });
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
        <h2>Resumen de tus cartas (${myCollection.length})</h2>
        ${summaryHtml}
        <p>Un nombre por línea. Puedes seleccionar el texto o copiar la lista completa.</p>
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
