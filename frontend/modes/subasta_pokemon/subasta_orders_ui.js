/**
 * frontend/modes/subasta_pokemon/subasta_orders_ui.js
 * Componentes visuales V2.0 para el Sistema de Órdenes, Misiones Secretas,
 * Selección de Eventos 1-de-3, Eventos Exclusivos de Orden y Fusión de Lujuria.
 */

import { getItemTextEs } from "../../js/showdown_text_es.js";

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatMoneyCompact(value) {
  const num = Number(value || 0);
  const k = num / 1000;
  const formatted = k.toFixed(3).replace(/\.?0+$/, "");
  return `${formatted || "0"}K`;
}

/**
 * Renderiza el modal de Draft Secreto de Órdenes y Misiones (Inicio del Año 1).
 */
export function renderOrderDraftModal(state) {
  const orders = state?.orders;
  if (!orders || !orders.enabled || !orders.draft_active) return "";

  if (orders.confirmed) {
    const order = orders.order || {};
    const mission = orders.mission || {};
    return `
      <div class="orders-draft-overlay" id="orders-draft-overlay">
        <div class="orders-draft-modal orders-draft-waiting">
          <div class="orders-kicker">🎴 DRAFT-PRIME V2.0 • PACTO SELLADO EN SECRETO</div>
          <h2>${escapeHtml(order.icon || "✨")} ${escapeHtml(order.name || "Orden Elegida")} (${escapeHtml(order.sin || "")})</h2>
          <p class="orders-waiting-subtitle">
            Tu elección es 100% secreta. Esperando a que los demás entrenadores elijan su Orden...
          </p>
          <div class="orders-waiting-progress">
            <strong>${orders.confirmed_count || 0} / ${orders.total_count || 0}</strong> entrenadores listos
          </div>
          <div class="orders-waiting-summary">
            <div><strong>🎯 Misión:</strong> ${escapeHtml(mission.name || "")} — ${escapeHtml(mission.description || "")}</div>
            <div><strong>🐾 Mascota (Al cumplir):</strong> ${escapeHtml(order.mascot || "")} &nbsp;|&nbsp; <strong>🌟 Legendario (Año 3):</strong> ${escapeHtml(order.legendary || "")}</div>
            ${orders.marked_rival ? `<div><strong>🎭 Rival Marcado:</strong> ${escapeHtml(orders.marked_rival)}</div>` : ""}
          </div>
        </div>
      </div>
    `;
  }

  const offers = Array.isArray(orders.draft_offers) ? orders.draft_offers : [];
  const rivals = Array.isArray(orders.rivals_list) ? orders.rivals_list : [];

  return `
    <div class="orders-draft-overlay" id="orders-draft-overlay">
      <div class="orders-draft-modal">
        <div class="orders-kicker">🎴 DRAFT-PRIME V2.0 • ELECCIÓN SECRETA DE AÑO 1</div>
        <h2>Elige tu Orden y tu Misión Secreta</h2>
        <p class="orders-draft-intro">
          Selecciona <strong>1 de estas 3 Órdenes</strong> y luego elige <strong>1 Misión exclusiva</strong>.
          Completar tu misión te otorga de inmediato a la <strong>Mascota</strong> y en el Año 3 al <strong>Legendario (Nv. 100)</strong>.
        </p>

        <div class="orders-cards-grid" id="orders-cards-grid">
          ${offers.map((ord) => `
            <div class="order-offer-card" data-order-key="${escapeHtml(ord.key)}" style="--order-accent: ${escapeHtml(ord.color || "#8b5cf6")};">
              <div class="order-offer-header">
                <span class="order-offer-icon">${escapeHtml(ord.icon || "✨")}</span>
                <div>
                  <div class="order-offer-sin">${escapeHtml(ord.sin)}</div>
                  <div class="order-offer-name">${escapeHtml(ord.name)}</div>
                </div>
              </div>
              <div class="order-offer-rewards">
                <span>🐾 ${escapeHtml(ord.mascot)}</span>
                <span>🌟 ${escapeHtml(ord.legendary)}</span>
              </div>
              <div class="order-offer-passive">
                <strong>⚡ ${escapeHtml(ord.passive_title)}:</strong> ${escapeHtml(ord.passive_description)}
              </div>
              <div class="order-offer-farming">
                <strong>🌾 ${escapeHtml(ord.farming_passive_title)}:</strong> ${escapeHtml(ord.farming_passive_description)}
              </div>

              <div class="order-offer-missions" data-missions-for="${escapeHtml(ord.key)}">
                <div class="order-missions-label">🎯 Elige 1 Misión Secreta:</div>
                ${(ord.missions || []).map((m) => `
                  <label class="order-mission-radio">
                    <input type="radio" name="selected-order-mission" value="${escapeHtml(ord.key)}::${escapeHtml(m.id)}" />
                    <span>
                      <strong>${escapeHtml(m.name)}:</strong> ${escapeHtml(m.description)}
                    </span>
                  </label>
                `).join("")}
              </div>

              ${ord.requires_marked_rival && rivals.length ? `
                <div class="order-rival-picker" data-rival-for="${escapeHtml(ord.key)}">
                  <label><strong>🎭 Elige tu Rival Marcado:</strong></label>
                  <select class="select-marked-rival" data-order-key="${escapeHtml(ord.key)}">
                    ${rivals.map((r) => `<option value="${escapeHtml(r)}">${escapeHtml(r)}</option>`).join("")}
                  </select>
                </div>
              ` : ""}
            </div>
          `).join("")}
        </div>

        <div class="orders-draft-footer">
          <button type="button" id="btn-confirm-order-draft" class="btn btn-primary btn-large" disabled>
            🔒 Sellar Orden y Misión en Secreto
          </button>
        </div>
      </div>
    </div>
  `;
}

/**
 * Renderiza el HUD privado persistente con la Orden, Progreso de Misión y paneles de pasivas (Avaricia/Envidia/Soberbia).
 */
export function renderOrderHudBanner(state) {
  const orders = state?.orders;
  if (!orders || !orders.enabled || !orders.confirmed || !orders.order) return "";

  const ord = orders.order;
  const mission = orders.mission || {};
  const progress = Number(orders.mission_progress || 0);
  const target = Math.max(1, Number(orders.mission_target || 1));
  const pct = Math.min(100, Math.round((progress / target) * 100));
  const isCompleted = Boolean(orders.mission_completed);
  const progressLabel = target >= 10000
    ? `$${formatMoneyCompact(progress)} / $${formatMoneyCompact(target)}`
    : `${progress} / ${target}`;

  // Panel de espionaje de dinero para Avaricia
  let avariciaMoneyPanel = "";
  if (ord.key === "avaricia" && state.all_players) {
    const rows = Object.entries(state.all_players)
      .filter(([, p]) => p.money !== null && p.money !== undefined)
      .map(([u, p]) => `<span class="order-spy-pill"><strong>${escapeHtml(u)}:</strong> $${formatMoneyCompact(p.money)}</span>`)
      .join("");
    avariciaMoneyPanel = `
      <div class="order-spy-box">
        <strong>💰 Ojo del Banquero (Saldos en Vivo):</strong>
        <div class="order-spy-pills">${rows}</div>
      </div>
    `;
  }

  // Panel de espionaje de mochila para Envidia
  let envidiaSpyPanel = "";
  if (ord.key === "envidia" && orders.marked_rival_inventory) {
    const spy = orders.marked_rival_inventory;
    const itemEntries = Object.entries(spy.items || {});
    const itemsHtml = itemEntries.length
      ? itemEntries.map(([name, qty]) => `<span class="order-spy-pill" title="${escapeHtml(getItemTextEs(name).desc || name)}">${escapeHtml(getItemTextEs(name).es)} x${qty} (-20%)</span>`).join("")
      : `<span class="text-muted">Mochila vacía por ahora</span>`;
    envidiaSpyPanel = `
      <div class="order-spy-box">
        <strong>🎭 Mochila de tu Rival Marcado (${escapeHtml(spy.username)}):</strong>
        <div class="order-spy-pills">${itemsHtml}</div>
      </div>
    `;
  }

  // Panel de Visión del Monarca para Soberbia
  let monarchPanel = "";
  if (orders.monarch_vision_preview) {
    const mp = orders.monarch_vision_preview;
    monarchPanel = `
      <div class="order-spy-box">
        <strong>👑 Visión del Monarca (1° Lote Próximo Año):</strong>
        <span>${escapeHtml(mp.name)} (${escapeHtml((mp.types || []).join(" / "))} • Hab: ${escapeHtml(mp.ability || "?")} • Nat: ${escapeHtml(mp.nature || "?")})</span>
      </div>
    `;
  }

  const notifications = (orders.notifications || []).slice(-4).reverse();

  return `
    <div class="order-hud-banner" style="--order-accent: ${escapeHtml(ord.color || "#8b5cf6")};">
      <div class="order-hud-main">
        <div class="order-hud-identity">
          <span class="order-hud-icon">${escapeHtml(ord.icon)}</span>
          <div>
            <div class="order-hud-title">
              <strong>${escapeHtml(ord.sin)}</strong> · ${escapeHtml(ord.name)}
              <span class="order-secret-tag">🔒 Secreto</span>
            </div>
            <div class="order-hud-rewards-row">
              <span class="order-reward-chip ${orders.mascot_claimed ? "is-claimed" : ""}">
                🐾 ${escapeHtml(ord.mascot)} ${orders.mascot_claimed ? "✓ Obtenida" : "(Al cumplir)"}
              </span>
              <span class="order-reward-chip ${orders.legendary_claimed ? "is-claimed" : ""}">
                🌟 ${escapeHtml(ord.legendary)} ${orders.legendary_claimed ? "✓ Obtenido" : "(Año 3 Lv.100)"}
              </span>
            </div>
          </div>
        </div>

        <div class="order-hud-mission">
          <div class="order-hud-mission-top">
            <span>🎯 <strong>${escapeHtml(mission.name || "")}</strong></span>
            <span class="order-hud-progress-text ${isCompleted ? "is-done" : ""}">
              ${isCompleted ? "✅ ¡COMPLETADA!" : progressLabel}
            </span>
          </div>
          <div class="order-progress-track">
            <div class="order-progress-fill" style="width: ${pct}%;"></div>
          </div>
          <div class="order-hud-mission-desc">${escapeHtml(mission.description || "")}</div>
        </div>
      </div>

      <details class="order-hud-details">
        <summary>Ver pasivas, farmeo y registro de Orden</summary>
        <div class="order-hud-details-body">
          <p><strong>⚡ ${escapeHtml(ord.passive_title)}:</strong> ${escapeHtml(ord.passive_description)}</p>
          <p><strong>🌾 ${escapeHtml(ord.farming_passive_title)}:</strong> ${escapeHtml(ord.farming_passive_description)}</p>
          ${orders.free_roulette_tickets > 0 ? `<p class="text-success">🎟️ Cupones de ruleta gratis: <strong>${orders.free_roulette_tickets}</strong></p>` : ""}
          ${orders.free_shop_item_tickets > 0 ? `<p class="text-success">🎟️ Cupones de objeto gratis en tienda: <strong>${orders.free_shop_item_tickets}</strong></p>` : ""}
          ${orders.pending_usury_debt > 0 ? `<p class="text-danger">💸 Deuda Usurera pendiente: <strong>$${formatMoneyCompact(orders.pending_usury_debt)}</strong></p>` : ""}
          ${avariciaMoneyPanel}
          ${envidiaSpyPanel}
          ${monarchPanel}
          ${notifications.length ? `
            <div class="order-notif-list">
              <strong>📜 Últimos avisos de Orden:</strong>
              <ul>
                ${notifications.map((n) => `<li>${escapeHtml(n.message)}</li>`).join("")}
              </ul>
            </div>
          ` : ""}
        </div>
      </details>
    </div>
  `;
}

/**
 * Renderiza la pantalla de selección de 1 entre 3 eventos de turno (V2.0).
 */
export function renderTurnEventChoicesView(data, sessionClient) {
  const choices = data.current_turn_event_choices;
  const myData = data.my_data || {};
  const isResolved = myData.resolved_turn;
  if (!Array.isArray(choices) || choices.length === 0 || isResolved) return "";

  const category = choices[0]?.category || "positive";
  const categoryLabel = {
    positive: "✨ Elige 1 Evento Positivo",
    neutral: "⚖️ Elige 1 Evento Neutral / Riesgo",
    negative: "⚠️ Elige 1 Evento Negativo",
  }[category] || "🎲 Elige 1 Evento";

  const isPereza = data.orders?.order?.key === "pereza";

  return `
    <div class="card event-turn-card event-choices-wrapper">
      <h2>🎲 ${escapeHtml(data.stage_name || "Eventos de Turno")} — Turno ${data.current_turn} de ${data.max_turns}</h2>
      <p class="event-choices-subtitle">${categoryLabel} (3 opciones disponibles):</p>
      <hr />

      <div class="event-choices-grid">
        ${choices.map((ev, idx) => `
          <div class="event-choice-card ${ev.is_order_exclusive ? "is-order-exclusive" : ""} category-${escapeHtml(ev.category || "positive")}">
            ${ev.is_order_exclusive ? `<div class="event-exclusive-pill">⭐ EXCLUSIVO DE TU ORDEN</div>` : ""}
            <h3>${escapeHtml(ev.title || "Evento")}</h3>
            <p>${escapeHtml(ev.description || "")}</p>
            <button type="button" class="btn btn-primary btn-choose-turn-event" data-event-id="${escapeHtml(ev.id)}" data-choice-index="${idx}">
              Elegir este evento
            </button>
          </div>
        `).join("")}
      </div>

      ${isPereza ? `
        <div class="pereza-skip-event-box">
          <button type="button" id="btn-pereza-skip-event" class="btn btn-secondary btn-large">
            💤 Pasiva de Pereza: Saltar este evento y cobrar +$25K
          </button>
        </div>
      ` : ""}
    </div>
  `;
}

/**
 * Renderiza controles interactivos para resolver un Evento Exclusivo de Orden ya elegido.
 */
export function renderOrderExclusiveEventControls(data, sessionClient) {
  const turnEvent = data.current_turn_event || {};
  if (!turnEvent.is_order_exclusive) return "";

  const myData = data.my_data || {};
  const evType = turnEvent.type;
  const rivals = Object.keys(data.all_players || {}).filter((u) => u !== sessionClient.currentUsername);
  const pokemonList = myData.pokemon || [];
  const isPereza = data.orders?.order?.key === "pereza";

  const perezaSkipBtn = isPereza
    ? `<button type="button" id="btn-pereza-skip-event" class="btn btn-secondary" style="margin-top: 0.75rem;">💤 Saltar Evento (+$25K)</button>`
    : "";

  // Eventos que requieren elegir un rival
  if (evType === "order_desafio_sangre_azul" || evType === "order_hurto_envidioso") {
    return `
      <div class="order-event-controls">
        <label for="order-event-rival-select"><strong>Selecciona a tu rival objetivo:</strong></label>
        <select id="order-event-rival-select">
          ${rivals.map((r) => `<option value="${escapeHtml(r)}">${escapeHtml(r)}</option>`).join("")}
        </select>
        <button type="button" id="btn-resolve-order-event" class="btn btn-primary btn-large" data-mode="rival">
          Confirmar y Ejecutar
        </button>
        ${perezaSkipBtn}
      </div>
    `;
  }

  // Envidia Positivo: Disfraz Imitador (elegir objeto de algún rival)
  if (evType === "order_disfraz_imitador") {
    const rivalItems = [];
    Object.entries(data.all_players || {}).forEach(([u, info]) => {
      if (u === sessionClient.currentUsername) return;
      Object.entries(info.items || {}).forEach(([itemName, qty]) => {
        if (qty > 0) rivalItems.push({ username: u, itemName });
      });
    });
    if (rivalItems.length) {
      return `
        <div class="order-event-controls">
          <label for="order-event-item-select"><strong>Elige un objeto rival para copiar gratis:</strong></label>
          <select id="order-event-item-select">
            ${rivalItems.map((entry) => `<option value="${escapeHtml(entry.username)}::${escapeHtml(entry.itemName)}">${escapeHtml(getItemTextEs(entry.itemName).es)} (de ${escapeHtml(entry.username)})</option>`).join("")}
          </select>
          <button type="button" id="btn-resolve-order-event" class="btn btn-primary btn-large" data-mode="copy_item">
            🎭 Copiar Objeto Gratis
          </button>
          ${perezaSkipBtn}
        </div>
      `;
    }
  }

  // Eventos de dilema Aceptar / Rechazar
  if (evType === "order_prestamo_usurero" || evType === "order_duelo_muerte" || evType === "order_huelga_brazos") {
    return `
      <div class="order-event-controls btn-group">
        <button type="button" class="btn btn-success btn-large btn-resolve-order-dilemma" data-accept="true">
          ✅ Aceptar Oferta
        </button>
        <button type="button" class="btn btn-secondary btn-large btn-resolve-order-dilemma" data-accept="false">
          ❌ Rechazar Oferta
        </button>
        ${perezaSkipBtn}
      </div>
    `;
  }

  // Lujuria Neutral: Pacto de Alquimia Prohibida (elegir 2 Pokémon o rechazar)
  if (evType === "order_alquimia_prohibida") {
    if (pokemonList.length < 2) {
      return `
        <div class="order-event-controls">
          <p class="text-muted">Necesitas al menos 2 Pokémon en tu caja para fusionar.</p>
          <button type="button" class="btn btn-secondary btn-large btn-resolve-order-dilemma" data-accept="false">
            Rechazar Pacto y Continuar
          </button>
        </div>
      `;
    }
    return `
      <div class="order-event-controls">
        <div class="order-fusion-selects">
          <select id="order-alchemy-poke-1">
            ${pokemonList.map((p, idx) => `<option value="${idx}">${escapeHtml(p.name)} (Nv.${p.level || 20})</option>`).join("")}
          </select>
          <select id="order-alchemy-poke-2">
            ${pokemonList.map((p, idx) => `<option value="${idx}" ${idx === 1 ? "selected" : ""}>${escapeHtml(p.name)} (Nv.${p.level || 20})</option>`).join("")}
          </select>
        </div>
        <div class="btn-group">
          <button type="button" id="btn-resolve-order-alchemy" class="btn btn-primary btn-large">
            💋 Fusionar Gratis (Aleatorio)
          </button>
          <button type="button" class="btn btn-secondary btn-large btn-resolve-order-dilemma" data-accept="false">
            Rechazar Pacto
          </button>
        </div>
      </div>
    `;
  }

  // Gula Neutral: Todo o Nada en el Bufé (Ruleta visual de alto riesgo)
  if (evType === "order_bufe_gambling") {
    return `
      <div class="order-event-controls">
        <div class="order-spy-pills" style="justify-content: center; margin-bottom: 0.5rem;">
          <span class="order-spy-pill" style="border-color: rgba(239,68,68,0.5); color: #fca5a5;">35% 🤢 Empacho (-$50K)</span>
          <span class="order-spy-pill" style="border-color: rgba(245,158,11,0.5); color: #fde68a;">25% 💰 +$150K</span>
          <span class="order-spy-pill" style="border-color: rgba(168,85,247,0.5); color: #d8b4fe;">20% 🟣 Master Ball</span>
          <span class="order-spy-pill" style="border-color: rgba(16,185,129,0.5); color: #6ee7b7;">20% 🍎 Restos</span>
        </div>
        <button type="button" id="btn-resolve-order-event" class="btn btn-warning btn-large" data-mode="simple">
          🎰 Girar la Ruleta del Bufé
        </button>
        ${perezaSkipBtn}
      </div>
    `;
  }

  // Evento exclusivo directo (confirmación simple)
  return `
    <div class="order-event-controls">
      <button type="button" id="btn-resolve-order-event" class="btn btn-primary btn-large" data-mode="simple">
        Aceptar Evento Exclusivo y Continuar
      </button>
      ${perezaSkipBtn}
    </div>
  `;
}

/**
 * Modal de Lujuria para elegir entre las 2 fusiones sorteadas.
 */
export function renderLujuriaFusionChoiceModal(state) {
  const pending = state?.pending_lujuria_fusion;
  if (!pending || !Array.isArray(pending.options) || pending.options.length === 0) return "";

  return `
    <div class="orders-draft-overlay" id="lujuria-fusion-choice-overlay">
      <div class="orders-draft-modal" style="max-width: 680px;">
        <div class="orders-kicker">💋 PASIVA DE LUJURIA • ALQUIMIA GENÉTICA</div>
        <h2>Elige el Resultado de tu Fusión</h2>
        <p class="orders-draft-intro">
          Sacrificaste a <strong>${escapeHtml((pending.sacrificed || []).join(" y "))}</strong>.
          Tu pasiva sorteó 2 combinaciones posibles — elige cuál quieres conservar:
        </p>
        <div class="lujuria-fusion-options-grid">
          ${pending.options.map((opt, idx) => `
            <div class="lujuria-fusion-option-card">
              <h3>${escapeHtml(opt.name)}</h3>
              <p class="text-muted">Tipos: ${escapeHtml((opt.combination || []).join(" / "))}</p>
              <p class="text-muted">Tier: ${escapeHtml(opt.tier || "normal")}</p>
              <button type="button" class="btn btn-primary btn-choose-lujuria-fusion" data-choice-index="${idx}">
                💋 Elegir a ${escapeHtml(opt.name)}
              </button>
            </div>
          `).join("")}
        </div>
      </div>
    </div>
  `;
}

/**
 * Conecta todos los listeners de eventos V2.0 dentro del contenedor principal.
 */
export function attachOrderUiListeners(container, state, sessionClient) {
  if (!container) return;

  // 1. Draft de Órdenes y Misiones
  const confirmDraftBtn = container.querySelector("#btn-confirm-order-draft");
  if (confirmDraftBtn) {
    let selectedOrderKey = null;
    let selectedMissionId = null;

    container.querySelectorAll('input[name="selected-order-mission"]').forEach((radio) => {
      radio.addEventListener("change", () => {
        const [oKey, mId] = radio.value.split("::");
        selectedOrderKey = oKey;
        selectedMissionId = mId;
        container.querySelectorAll(".order-offer-card").forEach((card) => {
          card.classList.toggle("is-selected", card.dataset.orderKey === oKey);
        });
        confirmDraftBtn.disabled = false;
      });
    });

    confirmDraftBtn.addEventListener("click", () => {
      if (!selectedOrderKey || !selectedMissionId) return;
      const rivalSelect = container.querySelector(`.select-marked-rival[data-order-key="${selectedOrderKey}"]`);
      const markedRival = rivalSelect ? rivalSelect.value : null;
      confirmDraftBtn.disabled = true;
      sessionClient.send({
        action: "subasta_select_order_mission",
        order_key: selectedOrderKey,
        mission_id: selectedMissionId,
        marked_rival: markedRival,
      });
    });
  }

  // 2. Selección de 1 entre 3 eventos de turno
  container.querySelectorAll(".btn-choose-turn-event").forEach((btn) => {
    btn.addEventListener("click", () => {
      btn.disabled = true;
      sessionClient.send({
        action: "subasta_choose_turn_event",
        event_id: btn.dataset.eventId,
        choice_index: Number(btn.dataset.choiceIndex),
      });
    });
  });

  // 3. Pasiva de Pereza: Saltar evento por +$25K
  const perezaSkipBtn = container.querySelector("#btn-pereza-skip-event");
  if (perezaSkipBtn) {
    perezaSkipBtn.addEventListener("click", () => {
      perezaSkipBtn.disabled = true;
      sessionClient.send({ action: "subasta_skip_turn_event" });
    });
  }

  // 4. Resolución de Eventos Exclusivos de Orden
  const resolveOrderBtn = container.querySelector("#btn-resolve-order-event");
  if (resolveOrderBtn) {
    resolveOrderBtn.addEventListener("click", () => {
      resolveOrderBtn.disabled = true;
      const mode = resolveOrderBtn.dataset.mode;
      const payload = { action: "subasta_resolve_order_event" };
      if (mode === "rival") {
        const sel = container.querySelector("#order-event-rival-select");
        if (sel) payload.target_username = sel.value;
      } else if (mode === "copy_item") {
        const sel = container.querySelector("#order-event-item-select");
        if (sel && sel.value) {
          const [targetUser, itemName] = sel.value.split("::");
          payload.target_username = targetUser;
          payload.item_name = itemName;
        }
      }
      sessionClient.send(payload);
    });
  }

  container.querySelectorAll(".btn-resolve-order-dilemma").forEach((btn) => {
    btn.addEventListener("click", () => {
      btn.disabled = true;
      sessionClient.send({
        action: "subasta_resolve_order_event",
        accept: btn.dataset.accept === "true",
      });
    });
  });

  const alchemyBtn = container.querySelector("#btn-resolve-order-alchemy");
  if (alchemyBtn) {
    alchemyBtn.addEventListener("click", () => {
      const idx1 = Number(container.querySelector("#order-alchemy-poke-1")?.value);
      const idx2 = Number(container.querySelector("#order-alchemy-poke-2")?.value);
      if (idx1 === idx2) return;
      alchemyBtn.disabled = true;
      sessionClient.send({
        action: "subasta_resolve_order_event",
        accept: true,
        pokemon_index_one: idx1,
        pokemon_index_two: idx2,
      });
    });
  }

  // 5. Lujuria: elegir 1 de las 2 combinaciones de fusión
  container.querySelectorAll(".btn-choose-lujuria-fusion").forEach((btn) => {
    btn.addEventListener("click", () => {
      btn.disabled = true;
      sessionClient.send({
        action: "subasta_fusion_choose_lujuria",
        choice_index: Number(btn.dataset.choiceIndex),
      });
    });
  });

  // 6. Compra Directa con Master Ball (gratis)
  const masterBallBtn = container.querySelector("#btn-buyout-master-ball");
  if (masterBallBtn) {
    masterBallBtn.addEventListener("click", () => {
      masterBallBtn.disabled = true;
      sessionClient.send({
        action: "subasta_buyout",
        use_master_ball: true,
      });
    });
  }
}
