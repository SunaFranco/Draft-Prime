/**
 * frontend/modes/subasta_pokemon/subasta_quests_ui.js
 *
 * UI de Quests Generales (independientes de las Órdenes).
 * Las quests secretas permanecen ocultas hasta que el jugador consigue su primer avance
 * o alguien en la sala la completa.
 */

import { getItemTextEs } from "../../js/showdown_text_es.js";
import { logEvent } from "../../js/core/ui.js";

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function buildPlateSpriteUrl(plateName) {
  const slug = String(plateName || "").trim().toLowerCase().replace(/\s+/g, "-");
  return `https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/${slug}.png`;
}

function buildUnownSpriteUrl(letter) {
  const lower = String(letter || "a").trim().toLowerCase();
  if (lower === "a") {
    return "https://play.pokemonshowdown.com/sprites/gen5/unown.png";
  }
  return `https://play.pokemonshowdown.com/sprites/gen5/unown-${lower}.png`;
}

const DRIVE_LABELS = {
  "Burn Drive": { short: "🔥", es: "PiroROM" },
  "Chill Drive": { short: "❄️", es: "CrioROM" },
  "Douse Drive": { short: "💧", es: "HidroROM" },
  "Shock Drive": { short: "⚡", es: "FulgoROM" },
};

function getDriveShort(driveName) {
  return DRIVE_LABELS[driveName]?.short || "◆";
}

function getDriveLabelEs(driveName) {
  const info = getItemTextEs(driveName);
  return info?.es || DRIVE_LABELS[driveName]?.es || driveName;
}

export function renderGlobalQuestsHud(state) {
  const gq = state?.global_quests;
  if (!gq || !gq.has_visible_quests || !Array.isArray(gq.quests) || !gq.quests.length) {
    return "";
  }

  const chipsHtml = gq.quests.map((quest) => {
    if (quest.key === "llamada_divina") {
      const ownedSet = new Set(quest.owned_letters || []);
      const runesHtml = (quest.letters || []).map((letter) => {
        const hasIt = ownedSet.has(letter) || quest.completed_by_me;
        return `<span class="quest-rune-chip${hasIt ? " is-found" : ""}">${escapeHtml(letter)}</span>`;
      }).join("");
      const statusHtml = quest.completed_by
        ? `<span class="quest-hud-status is-done">${quest.completed_by_me ? "Completada ✓" : `Lograda por ${escapeHtml(quest.completed_by)}`}</span>`
        : `<span class="quest-hud-status">${quest.progress_count}/${quest.target_count}</span>`;
      return `
        <div class="quest-hud-item">
          <span class="quest-hud-name">✦ ${escapeHtml(quest.name)}</span>
          <span class="quest-hud-runes">${runesHtml}</span>
          ${statusHtml}
        </div>
      `;
    }
    if (quest.key === "proyecto_genesis") {
      const ownedSet = new Set(quest.owned_drives || []);
      const drivesHtml = (quest.drives || []).map((drive) => {
        const hasIt = ownedSet.has(drive) || quest.completed_by_me;
        return `<span class="quest-rune-chip${hasIt ? " is-found" : ""}" title="${escapeHtml(getDriveLabelEs(drive))}">${getDriveShort(drive)}</span>`;
      }).join("");
      const statusHtml = quest.completed_by
        ? `<span class="quest-hud-status is-done">${quest.completed_by_me ? "Completada ✓" : `Lograda por ${escapeHtml(quest.completed_by)}`}</span>`
        : `<span class="quest-hud-status">${quest.progress_count}/${quest.target_count}</span>`;
      return `
        <div class="quest-hud-item">
          <span class="quest-hud-name">🧬 ${escapeHtml(quest.name)}</span>
          <span class="quest-hud-runes">${drivesHtml}</span>
          ${statusHtml}
        </div>
      `;
    }
    return `
      <div class="quest-hud-item">
        <span class="quest-hud-name">✦ ${escapeHtml(quest.name)}</span>
      </div>
    `;
  }).join("");

  return `
    <div class="global-quests-hud" role="region" aria-label="Quests Generales">
      <div class="global-quests-hud-left">
        <span class="global-quests-kicker">QUESTS</span>
        <div class="global-quests-list">${chipsHtml}</div>
      </div>
      <button type="button" class="btn btn-small btn-secondary" id="btn-open-global-quests">Ver detalles</button>
    </div>
  `;
}

export function renderGlobalQuestsModal(state) {
  const gq = state?.global_quests;
  if (!gq || !gq.has_visible_quests || !Array.isArray(gq.quests) || !gq.quests.length) {
    return "";
  }

  const cardsHtml = gq.quests.map((quest) => {
    const ownedSet = new Set(quest.owned_letters || []);
    const isCompleted = Boolean(quest.completed_by);
    const statusBadge = isCompleted
      ? (quest.completed_by_me
          ? `<span class="badge badge-success">Completada por vos ✓</span>`
          : `<span class="badge">Completada por ${escapeHtml(quest.completed_by)}</span>`)
      : `<span class="badge badge-gold">En progreso · ${quest.progress_count}/${quest.target_count}</span>`;

    const runesBoard = quest.key === "llamada_divina"
      ? `
        <div class="quest-unown-grid">
          ${(quest.letters || []).map((letter) => {
            const hasIt = ownedSet.has(letter) || quest.completed_by_me;
            return `
              <div class="quest-unown-slot${hasIt ? " is-found" : ""}">
                <img src="${buildUnownSpriteUrl(letter)}" alt="Unown ${escapeHtml(letter)}" class="quest-unown-sprite" loading="lazy" />
                <span class="quest-unown-letter">${escapeHtml(letter)}</span>
              </div>
            `;
          }).join("")}
        </div>
      `
      : quest.key === "proyecto_genesis"
        ? `
          <div class="quest-unown-grid">
            ${(quest.drives || []).map((drive) => {
              const ownedDrives = new Set(quest.owned_drives || []);
              const hasIt = ownedDrives.has(drive) || quest.completed_by_me;
              return `
                <div class="quest-unown-slot${hasIt ? " is-found" : ""}">
                  <img src="${buildPlateSpriteUrl(drive)}" alt="${escapeHtml(getDriveLabelEs(drive))}" class="quest-unown-sprite" loading="lazy" onerror="this.style.display='none'" />
                  <span class="quest-unown-letter">${escapeHtml(getDriveLabelEs(drive))}</span>
                </div>
              `;
            }).join("")}
          </div>
        `
        : "";

    const platesHtml = quest.completed_by_me && Array.isArray(quest.plates_granted) && quest.plates_granted.length
      ? `
        <div class="quest-plates-row">
          <span class="quest-plates-label">6 Tablas recibidas:</span>
          <div class="quest-plates-list">
            ${quest.plates_granted.map((p) => {
              const info = getItemTextEs(p);
              return `<span class="quest-plate-pill"><img src="${buildPlateSpriteUrl(p)}" alt="" onerror="this.style.display='none'" />${escapeHtml(info.es || p)}</span>`;
            }).join("")}
          </div>
        </div>
      `
      : "";

    return `
      <article class="global-quest-card${isCompleted ? " is-completed" : ""}">
        <div class="global-quest-card-head">
          <div>
            <h4>✦ ${escapeHtml(quest.name)}</h4>
            <p class="global-quest-subtitle">${escapeHtml(quest.subtitle || "")}</p>
          </div>
          ${statusBadge}
        </div>
        <p class="global-quest-desc">${escapeHtml(quest.description || "")}</p>
        ${runesBoard}
        <p class="global-quest-reward"><strong>Recompensa (solo el primero):</strong> ${escapeHtml(quest.reward_summary || "")}</p>
        ${platesHtml}
      </article>
    `;
  }).join("");

  return `
    <div id="global-quests-modal" class="modal-overlay hidden" aria-hidden="true">
      <div class="modal global-quests-modal-box">
        <button type="button" id="btn-close-global-quests" class="modal-close" aria-label="Cerrar quests">×</button>
        <div class="global-quests-modal-head">
          <span class="global-quests-kicker">MISIONES SECRETAS DE LA SALA</span>
          <h3>Quests Generales</h3>
        </div>
        <div class="global-quests-modal-body">
          ${cardsHtml}
        </div>
      </div>
    </div>
  `;
}

export function attachGlobalQuestsListeners(rootEl) {
  if (!rootEl) return;
  const openBtn = rootEl.querySelector("#btn-open-global-quests");
  const modal = rootEl.querySelector("#global-quests-modal");
  const closeBtn = rootEl.querySelector("#btn-close-global-quests");

  if (openBtn && modal) {
    openBtn.addEventListener("click", () => {
      modal.classList.remove("hidden");
      modal.setAttribute("aria-hidden", "false");
    });
  }
  if (closeBtn && modal) {
    closeBtn.addEventListener("click", () => {
      modal.classList.add("hidden");
      modal.setAttribute("aria-hidden", "true");
    });
  }
  if (modal) {
    modal.addEventListener("click", (e) => {
      if (e.target === modal) {
        modal.classList.add("hidden");
        modal.setAttribute("aria-hidden", "true");
      }
    });
  }
}

export function showGlobalQuestCompletionFeedback(completionEvent, currentUsername) {
  if (!completionEvent) return;
  const isWinner = completionEvent.winner === currentUsername;

  logEvent(`✦ ${completionEvent.message || `${completionEvent.winner} completó ${completionEvent.quest_name}.`}`);

  const tiedPlayers = Array.isArray(completionEvent.tied_players) ? completionEvent.tied_players : [];
  const tieBannerText = tiedPlayers.length > 1
    ? `Empate entre ${tiedPlayers.join(", ")} — Arceus eligió a ${completionEvent.winner}.`
    : "";

  if (!isWinner) {
    // Notificación sutil para los demás jugadores de la sala
    const toast = document.createElement("div");
    toast.className = "global-quest-toast";
    toast.setAttribute("role", "status");
    toast.innerHTML = `
      <div class="global-quest-toast-kicker">✦ QUEST COMPLETADA</div>
      <p><strong>${escapeHtml(completionEvent.winner)}</strong> completó la misión secreta <strong>${escapeHtml(completionEvent.quest_name)}</strong> y convocó a <strong>${escapeHtml(completionEvent.pokemon?.name || "Arceus")}</strong>.</p>
      ${tieBannerText ? `<p class="text-muted">${escapeHtml(tieBannerText)}</p>` : ""}
      <button type="button" class="btn btn-small btn-secondary global-quest-toast-close">Entendido</button>
    `;
    document.body.appendChild(toast);
    const removeToast = () => toast.remove();
    toast.querySelector(".global-quest-toast-close")?.addEventListener("click", removeToast);
    window.setTimeout(removeToast, 9000);
    return;
  }

  const isGenesis = completionEvent.quest_key === "proyecto_genesis";
  if (isGenesis) {
    const genesectImg = completionEvent.pokemon?.image_url || "https://play.pokemonshowdown.com/sprites/gen5/genesect.png";
    const drives = Array.isArray(completionEvent.drives) ? completionEvent.drives : [];
    const overlay = document.createElement("div");
    overlay.className = "event-roulette-overlay arceus-event-overlay";
    overlay.innerHTML = `
      <div class="event-roulette-modal arceus-event-modal">
        <div class="arceus-light-pillar" aria-hidden="true"></div>
        <div class="event-roulette-kicker">🧬 QUEST SECRETA COMPLETADA</div>
        <h2>Proyecto Génesis</h2>
        <div class="arceus-descent-stage">
          <img src="${escapeHtml(genesectImg)}" alt="Genesect" class="arceus-descent-sprite" />
        </div>
        <p class="arceus-event-desc">
          <strong>Genesect</strong> fue reconstruido y se unió a tu equipo junto con los <strong>4 Módulos elementales</strong>:
        </p>
        <div class="arceus-plates-grid">
          ${drives.map((driveName, idx) => `
            <div class="arceus-plate-card" style="--plate-idx:${idx}">
              <span class="arceus-plate-rune">${getDriveShort(driveName)}</span>
              <img src="${buildPlateSpriteUrl(driveName)}" alt="" class="arceus-plate-icon" onerror="this.style.display='none'" />
              <span>${escapeHtml(getDriveLabelEs(driveName))}</span>
            </div>
          `).join("")}
        </div>
        <button type="button" class="btn btn-primary btn-large" id="btn-accept-arceus-quest">Activar a Genesect</button>
      </div>
    `;
    document.body.appendChild(overlay);
    overlay.querySelector("#btn-accept-arceus-quest")?.addEventListener("click", () => {
      overlay.remove();
    });
    return;
  }

  // Cinemática Swiss Grid de descenso de Arceus + transformación de los 6 Unown en 6 Tablas
  const arceusImg = completionEvent.pokemon?.image_url || "https://play.pokemonshowdown.com/sprites/gen5/arceus.png";
  const plates = Array.isArray(completionEvent.plates) ? completionEvent.plates : [];
  const letters = Array.isArray(completionEvent.letters) ? completionEvent.letters : ["A", "R", "C", "E", "U", "S"];

  const overlay = document.createElement("div");
  overlay.className = "event-roulette-overlay arceus-event-overlay";
  overlay.innerHTML = `
    <div class="event-roulette-modal arceus-event-modal">
      <div class="arceus-light-pillar" aria-hidden="true"></div>
      <div class="event-roulette-kicker">✦ QUEST SECRETA COMPLETADA</div>
      <h2>Llamada Divina</h2>
      <div class="arceus-descent-stage">
        <img src="${escapeHtml(arceusImg)}" alt="Arceus" class="arceus-descent-sprite" />
      </div>
      <p class="arceus-event-desc">
        ${tieBannerText ? `<strong>${escapeHtml(tieBannerText)}</strong><br/>` : ""}
        <strong>Arceus</strong> descendió del cielo y se unió a tu equipo.
        Los 6 Unown (<strong>${letters.join("·")}</strong>) se transformaron en <strong>6 Tablas de Tipo</strong>:
      </p>
      <div class="arceus-plates-grid">
        ${plates.map((plateName, idx) => {
          const info = getItemTextEs(plateName);
          return `
            <div class="arceus-plate-card" style="--plate-idx:${idx}">
              <span class="arceus-plate-rune">${escapeHtml(letters[idx] || "")} →</span>
              <img src="${buildPlateSpriteUrl(plateName)}" alt="" class="arceus-plate-icon" onerror="this.style.display='none'" />
              <span>${escapeHtml(info.es || plateName)}</span>
            </div>
          `;
        }).join("")}
      </div>
      <button type="button" class="btn btn-primary btn-large" id="btn-accept-arceus-quest">Recibir bendición</button>
    </div>
  `;
  document.body.appendChild(overlay);
  overlay.querySelector("#btn-accept-arceus-quest")?.addEventListener("click", () => {
    overlay.remove();
  });
}
