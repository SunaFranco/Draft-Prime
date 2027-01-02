/**
 * frontend/modes/subasta_pokemon/subasta_ui_components.js - Componentes de renderizado UI para Subasta Pokémon
 */

import { getMoveTextEs, getAbilityTextEs, getItemTextEs } from "../../js/showdown_text_es.js";
import { renderTurnEventChoicesView, renderOrderExclusiveEventControls } from "./subasta_orders_ui.js";

const POKEMON_TYPES = [
  "Normal", "Fire", "Water", "Electric", "Grass", "Ice", "Fighting", "Poison",
  "Ground", "Flying", "Psychic", "Bug", "Rock", "Ghost", "Dragon", "Dark",
  "Steel", "Fairy",
];

export const TYPE_TRANSLATIONS_ES = {
  Normal: "Normal", Fire: "Fuego", Water: "Agua", Grass: "Planta",
  Electric: "Eléctrico", Ice: "Hielo", Fighting: "Lucha", Poison: "Veneno",
  Ground: "Tierra", Flying: "Volador", Psychic: "Psíquico", Bug: "Bicho",
  Rock: "Roca", Ghost: "Fantasma", Dragon: "Dragón", Steel: "Acero",
  Dark: "Siniestro", Fairy: "Hada", Stellar: "Astral"
};

export function formatTypeEs(type) {
  if (!type) return "";
  if (type === "No tiene" || type === "Ninguno") return "No tiene";
  const es = TYPE_TRANSLATIONS_ES[type] || type;
  return es !== type ? `${es} (${type})` : es;
}

export const POKEMON_CARD_COLORS = {
  green: { label: "Verde", hex: "#10b981", rgb: "16, 185, 129" },
  blue: { label: "Azul", hex: "#3b82f6", rgb: "59, 130, 246" },
  purple: { label: "Morado", hex: "#a855f7", rgb: "168, 85, 247" },
  red: { label: "Rojo", hex: "#ef4444", rgb: "239, 68, 68" },
  orange: { label: "Naranja", hex: "#f97316", rgb: "249, 115, 22" },
  yellow: { label: "Amarillo", hex: "#eab308", rgb: "234, 179, 8" },
};

const POKEMON_COLORS = {
  black: { label: "Negro", hex: "#303030" },
  blue: { label: "Azul", hex: "#6890f0" },
  brown: { label: "Marrón", hex: "#a07850" },
  gray: { label: "Gris", hex: "#a8a8a8" },
  green: { label: "Verde", hex: "#78c850" },
  pink: { label: "Rosa", hex: "#f85888" },
  purple: { label: "Morado", hex: "#a040a0" },
  red: { label: "Rojo", hex: "#f05030" },
  white: { label: "Blanco", hex: "#f8f8f8" },
  yellow: { label: "Amarillo", hex: "#f8d030" },
};

export function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[char]);
}

export function buildPokemonSpriteMarkup(pokemon, alt = "") {
  const spriteId = Number(pokemon?.id) || 0;
  const miniSpriteUrl = spriteId
    ? `https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/versions/generation-viii/icons/${spriteId}.png`
    : (pokemon?.image_url || "");
  const fullSpriteUrl = spriteId
    ? `https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/${spriteId}.png`
    : (pokemon?.image_url || "");
  const artworkUrl = pokemon?.image_url || fullSpriteUrl;
  return `
    <picture>
      <source media="(min-width: 769px)" srcset="${escapeHtml(fullSpriteUrl)}" />
      <img src="${escapeHtml(miniSpriteUrl)}" alt="${escapeHtml(alt)}" loading="lazy"
        onerror="if (!this.dataset.fallback) { this.dataset.fallback = '1'; this.parentElement.querySelector('source')?.remove(); this.src = '${escapeHtml(fullSpriteUrl)}'; } else if (!this.dataset.artFallback) { this.dataset.artFallback = '1'; this.src = '${escapeHtml(artworkUrl)}'; } else { this.style.visibility = 'hidden'; }" />
    </picture>
  `;
}

function buildWikidexUrl(name) {
  if (!name) return "";
  const megaInfo = getMegaInfo(name);
  const raw = String(
    megaInfo?.baseName || (typeof name === "object" ? name.name : name) || ""
  ).trim();
  if (!raw) return "";

  // Detectar variantes regionales (ej: "Rattata-alola", "Rattata Alola", "Meowth Galar", "Growlithe Hisui", "Wooper Paldea")
  const regionalMatch = raw.match(/^(.*?)(?:[-_\s]+|\s*\()(alola|galar|hisui|paldea|paldean)\)?$/i);
  if (regionalMatch) {
    let base = regionalMatch[1].trim().replace(/[()]/g, "");
    let region = regionalMatch[2].toLowerCase();
    if (region === "paldean") region = "paldea";
    const capitalizedRegion = region.charAt(0).toUpperCase() + region.slice(1);

    base = base.replace(/[-_]+/g, " ");
    const formattedBase = base
      .split(/\s+/)
      .map((w) => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase())
      .join("_");

    const finalName = `${formattedBase}_de_${capitalizedRegion}`;
    return `https://www.wikidex.net/wiki/${encodeURI(finalName)}`;
  }

  const formatted = raw.replace(/[()]/g, "").replace(/\s+/g, "_");
  return `https://www.wikidex.net/wiki/${encodeURI(formatted)}`;
}

export const TM_MOVES = {
  "MT Earthquake": "Earthquake",
  "MT Ice Beam": "Ice Beam",
  "MT Flamethrower": "Flamethrower",
  "MT Thunderbolt": "Thunderbolt",
  "MT Psychic": "Psychic",
  "MT Shadow Ball": "Shadow Ball",
  "MT Protect": "Protect",
  "MT Substitute": "Substitute",
  "MT Swords Dance": "Swords Dance",
  "MT Calm Mind": "Calm Mind",
  "MT Surf": "Surf",
  "MT Dragon Claw": "Dragon Claw",
  "MT Stone Edge": "Stone Edge",
  "MT U-turn": "U Turn",
  "MT Volt Switch": "Volt Switch",
  "MT Stealth Rock": "Stealth Rock",
  "MT Spikes": "Spikes",
  "MT Toxic": "Toxic",
  "MT Roost": "Roost",
  "MT Iron Head": "Iron Head",
  "MT Close Combat": "Close Combat",
  "MT Dazzling Gleam": "Dazzling Gleam",
  "MT Energy Ball": "Energy Ball",
  "MT Dark Pulse": "Dark Pulse",
  "MT Sludge Bomb": "Sludge Bomb",
  "MT Focus Blast": "Focus Blast",
  "MT Thunder Wave": "Thunder Wave",
  "MT Will-O-Wisp": "Will O Wisp",
  "MT Taunt": "Taunt",
  "MT Trick Room": "Trick Room",
  "MT Giga Drain": "Giga Drain",
  "MT Brick Break": "Brick Break",
  "MT Knock Off": "Knock Off",
  "MT Ice Spinner": "Ice Spinner",
  "MT Fire Punch": "Fire Punch",
  "MT Thunder Punch": "Thunder Punch",
  "MT Ice Punch": "Ice Punch",
};

export function getTmMoveName(itemName) {
  if (!itemName) return "";
  if (TM_MOVES[itemName]) return TM_MOVES[itemName];
  if (String(itemName).startsWith("MT ")) {
    return String(itemName).slice(3).replace(/-/g, " ").trim();
  }
  return String(itemName).trim();
}

function normalizeMoveIdentifier(name) {
  return String(name || "").toLowerCase().replace(/[^a-z0-9]/g, "");
}

export function checkTmCompatibility(poke, itemNameOrMoveName) {
  if (!poke) {
    return { canLearn: false, reason: "no_poke", label: "No seleccionado", badgeClass: "badge-muted" };
  }
  const moveName = getTmMoveName(itemNameOrMoveName);
  const targetNorm = normalizeMoveIdentifier(moveName);
  if (!targetNorm) {
    return { canLearn: false, reason: "unknown_move", label: "Desconocido", badgeClass: "badge-muted" };
  }

  const learnedTmMoves = (poke.learned_tm_moves || []).map(normalizeMoveIdentifier);
  const selectedMoves = (poke.selected_moves || []).map(normalizeMoveIdentifier);

  if (learnedTmMoves.includes(targetNorm) || selectedMoves.includes(targetNorm)) {
    return { canLearn: false, reason: "already_learned", label: "⚠️ Ya la sabe", badgeClass: "badge-warning" };
  }

  const tmMoves = (poke.tm_moves || []).map(normalizeMoveIdentifier);
  if (tmMoves.includes(targetNorm)) {
    return { canLearn: true, reason: "can_learn", label: "✅ Puede aprender", badgeClass: "badge-success" };
  }

  return { canLearn: false, reason: "incompatible", label: "❌ No puede", badgeClass: "badge-danger" };
}

function getItemWikiName(itemName) {
  const name = String(itemName || "");
  return name.startsWith("MT ") ? name.slice(3) : name;
}

function normalizeItemMap(items) {
  if (!items) return {};
  if (Array.isArray(items)) {
    const counts = {};
    items.forEach((item) => {
      const key = String(item || "").trim();
      if (!key) return;
      counts[key] = (counts[key] || 0) + 1;
    });
    return counts;
  }
  return Object.entries(items).reduce((acc, [key, value]) => {
    const qty = Number(value) || 0;
    if (qty > 0) acc[String(key)] = qty;
    return acc;
  }, {});
}

export function buildItemSpriteUrl(name) {
  const slugOverrides = {
    "Capsula Habilidad": "ability-capsule",
    "Caja Misteriosa I": "relic-silver",
    "Caja Misteriosa 1": "relic-silver",
    "Regalo del Primo jeque": "relic-gold",
    "Up-Grade": "up-grade",
    "Mejora": "up-grade",
  };
  const tmMove = String(name || "").startsWith("MT ") ? String(name).slice(3) : "";
  const slug = slugOverrides[name] || String(name || "").trim().toLowerCase().replace(/\s+/g, "-");
  const itemSlug = tmMove ? "tm-normal" : slug;
  return itemSlug ? `https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/${encodeURIComponent(itemSlug)}.png` : "";
}

export function formatMoneyCompact(value) {
  const amount = Number(value) || 0;
  return `${(amount / 1000).toFixed(3).replace(/\.?0+$/, "")}K`;
}

function getNextBidValue(currentBid) {
  const current = Number(currentBid) || 0;
  return Math.max(5000, Math.ceil((current + 5000) / 5000) * 5000);
}

export const MEGA_DATA = {
  "venusaur-mega": { baseName: "Venusaur", megaStone: "Venusaurite" },
  "charizard-mega-x": { baseName: "Charizard", megaStone: "Charizardite X" },
  "charizard-mega-y": { baseName: "Charizard", megaStone: "Charizardite Y" },
  "blastoise-mega": { baseName: "Blastoise", megaStone: "Blastoisinite" },
  "beedrill-mega": { baseName: "Beedrill", megaStone: "Beedrillite" },
  "pidgeot-mega": { baseName: "Pidgeot", megaStone: "Pidgeotite" },
  "alakazam-mega": { baseName: "Alakazam", megaStone: "Alakazite" },
  "slowbro-mega": { baseName: "Slowbro", megaStone: "Slowbronite" },
  "gengar-mega": { baseName: "Gengar", megaStone: "Gengarite" },
  "kangaskhan-mega": { baseName: "Kangaskhan", megaStone: "Kangaskhanite" },
  "pinsir-mega": { baseName: "Pinsir", megaStone: "Pinsirite" },
  "gyarados-mega": { baseName: "Gyarados", megaStone: "Gyaradosite" },
  "aerodactyl-mega": { baseName: "Aerodactyl", megaStone: "Aerodactylite" },
  "mewtwo-mega-x": { baseName: "Mewtwo", megaStone: "Mewtwonite X" },
  "mewtwo-mega-y": { baseName: "Mewtwo", megaStone: "Mewtwonite Y" },
  "ampharos-mega": { baseName: "Ampharos", megaStone: "Ampharosite" },
  "steelix-mega": { baseName: "Steelix", megaStone: "Steelixite" },
  "scizor-mega": { baseName: "Scizor", megaStone: "Scizorite" },
  "heracross-mega": { baseName: "Heracross", megaStone: "Heracronite" },
  "houndoom-mega": { baseName: "Houndoom", megaStone: "Houndoominite" },
  "tyranitar-mega": { baseName: "Tyranitar", megaStone: "Tyranitarite" },
  "sceptile-mega": { baseName: "Sceptile", megaStone: "Sceptilite" },
  "blaziken-mega": { baseName: "Blaziken", megaStone: "Blazikenite" },
  "swampert-mega": { baseName: "Swampert", megaStone: "Swampertite" },
  "gardevoir-mega": { baseName: "Gardevoir", megaStone: "Gardevoirite" },
  "sableye-mega": { baseName: "Sableye", megaStone: "Sablenite" },
  "mawile-mega": { baseName: "Mawile", megaStone: "Mawilite" },
  "aggron-mega": { baseName: "Aggron", megaStone: "Aggronite" },
  "medicham-mega": { baseName: "Medicham", megaStone: "Medichamite" },
  "manectric-mega": { baseName: "Manectric", megaStone: "Manectite" },
  "sharpedo-mega": { baseName: "Sharpedo", megaStone: "Sharpedonite" },
  "camerupt-mega": { baseName: "Camerupt", megaStone: "Cameruptite" },
  "altaria-mega": { baseName: "Altaria", megaStone: "Altarianite" },
  "banette-mega": { baseName: "Banette", megaStone: "Banettite" },
  "absol-mega": { baseName: "Absol", megaStone: "Absolite" },
  "glalie-mega": { baseName: "Glalie", megaStone: "Glalitite" },
  "salamence-mega": { baseName: "Salamence", megaStone: "Salamencite" },
  "metagross-mega": { baseName: "Metagross", megaStone: "Metagrossite" },
  "latias-mega": { baseName: "Latias", megaStone: "Latiasite" },
  "latios-mega": { baseName: "Latios", megaStone: "Latiosite" },
  "kyogre-primal": { baseName: "Kyogre", megaStone: "Blue Orb" },
  "groudon-primal": { baseName: "Groudon", megaStone: "Red Orb" },
  "rayquaza-mega": { baseName: "Rayquaza", megaStone: "Life Orb" },
  "lopunny-mega": { baseName: "Lopunny", megaStone: "Lopunnite" },
  "garchomp-mega-z": { baseName: "Garchomp", megaStone: "Garchompite Z" },
  "lucario-mega-z": { baseName: "Lucario", megaStone: "Lucarionite Z" },
  "abomasnow-mega": { baseName: "Abomasnow", megaStone: "Abomasite" },
  "gallade-mega": { baseName: "Gallade", megaStone: "Galladite" },
  "audino-mega": { baseName: "Audino", megaStone: "Audinite" },
  "diancie-mega": { baseName: "Diancie", megaStone: "Diancite" },
  "clefable-mega": { baseName: "Clefable", megaStone: "Clefablite" },
  "victreebel-mega": { baseName: "Victreebel", megaStone: "Victreebelite" },
  "starmie-mega": { baseName: "Starmie", megaStone: "Starmite" },
  "dragonite-mega": { baseName: "Dragonite", megaStone: "Dragoninite" },
  "meganium-mega": { baseName: "Meganium", megaStone: "Meganiumite" },
  "feraligatr-mega": { baseName: "Feraligatr", megaStone: "Feraligatite" },
  "skarmory-mega": { baseName: "Skarmory", megaStone: "Skarmorite" },
  "froslass-mega": { baseName: "Froslass", megaStone: "Froslassite" },
  "emboar-mega": { baseName: "Emboar", megaStone: "Emboarite" },
  "excadrill-mega": { baseName: "Excadrill", megaStone: "Excadrillite" },
  "scolipede-mega": { baseName: "Scolipede", megaStone: "Scolipite" },
  "scrafty-mega": { baseName: "Scrafty", megaStone: "Scraftite" },
  "eelektross-mega": { baseName: "Eelektross", megaStone: "Eelektrossite" },
  "chandelure-mega": { baseName: "Chandelure", megaStone: "Chandelurite" },
  "chesnaught-mega": { baseName: "Chesnaught", megaStone: "Chesnaughtite" },
  "delphox-mega": { baseName: "Delphox", megaStone: "Delphoxite" },
  "greninja-mega": { baseName: "Greninja", megaStone: "Greninjite" },
  "pyroar-mega": { baseName: "Pyroar", megaStone: "Pyroarite" },
  "malamar-mega": { baseName: "Malamar", megaStone: "Malamarite" },
  "barbaracle-mega": { baseName: "Barbaracle", megaStone: "Barbaracite" },
  "dragalge-mega": { baseName: "Dragalge", megaStone: "Dragalgite" },
  "hawlucha-mega": { baseName: "Hawlucha", megaStone: "Hawluchanite" },
  "drampa-mega": { baseName: "Drampa", megaStone: "Drampanite" },
  "falinks-mega": { baseName: "Falinks", megaStone: "Falinksite" },
  "raichu-mega-x": { baseName: "Raichu", megaStone: "Raichunite X" },
  "raichu-mega-y": { baseName: "Raichu", megaStone: "Raichunite Y" },
  "chimecho-mega": { baseName: "Chimecho", megaStone: "Chimechonite" },
  "staraptor-mega": { baseName: "Staraptor", megaStone: "Staraptorite" },
  "golurk-mega": { baseName: "Golurk", megaStone: "Golurkite" },
  "meowstic-mega": { baseName: "Meowstic", megaStone: "Meowsticite" },
  "crabominable-mega": { baseName: "Crabominable", megaStone: "Crabominite" },
  "golisopod-mega": { baseName: "Golisopod", megaStone: "Golisopodite" },
  "scovillain-mega": { baseName: "Scovillain", megaStone: "Scovillainite" },
  "baxcalibur-mega": { baseName: "Baxcalibur", megaStone: "Baxcalibrite" },
};

export function normalizeMegaSlug(name) {
  let slug = String(name || "").trim().toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
  if (slug.startsWith("mega-")) {
    const parts = slug.split("-");
    if (parts.length === 2) {
      slug = `${parts[1]}-mega`;
    } else if (parts.length >= 3) {
      slug = `${parts[1]}-mega-${parts.slice(2).join("-")}`;
    }
  } else if (slug.startsWith("primal-")) {
    const parts = slug.split("-");
    if (parts.length >= 2) {
      slug = `${parts[1]}-primal`;
    }
  }
  return slug;
}

export function getMegaInfo(pokeOrName) {
  if (!pokeOrName) return null;
  if (typeof pokeOrName === "object") {
    if (pokeOrName.is_mega && pokeOrName.base_species && pokeOrName.mega_stone) {
      return {
        isMega: true,
        baseName: pokeOrName.base_species,
        megaStone: pokeOrName.mega_stone,
      };
    }
    const name = pokeOrName.name || "";
    const slug = normalizeMegaSlug(name);
    if (MEGA_DATA[slug]) {
      return { isMega: true, ...MEGA_DATA[slug] };
    }
    if (slug.includes("-mega") || slug.startsWith("mega-")) {
      const cleanBase = slug.replace(/-mega|mega-/g, "").replace(/-/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
      return { isMega: true, baseName: cleanBase, megaStone: `${cleanBase}ite` };
    }
    return null;
  }
  const slug = normalizeMegaSlug(pokeOrName);
  if (MEGA_DATA[slug]) {
    return { isMega: true, ...MEGA_DATA[slug] };
  }
  if (slug.includes("-mega") || slug.startsWith("mega-")) {
    const cleanBase = slug.replace(/-mega|mega-/g, "").replace(/-/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
    return { isMega: true, baseName: cleanBase, megaStone: `${cleanBase}ite` };
  }
  return null;
}

export function isMegaPokemon(pokeOrName) {
  return Boolean(getMegaInfo(pokeOrName));
}

export const NATURE_EFFECTS = {
  Hardy: ["", ""], Lonely: ["Attack", "Defense"], Brave: ["Attack", "Speed"], Adamant: ["Attack", "Sp. Atk"], Naughty: ["Attack", "Sp. Def"],
  Bold: ["Defense", "Attack"], Docile: ["", ""], Relaxed: ["Defense", "Speed"], Impish: ["Defense", "Sp. Atk"], Lax: ["Defense", "Sp. Def"],
  Timid: ["Speed", "Attack"], Hasty: ["Speed", "Defense"], Serious: ["", ""], Jolly: ["Speed", "Sp. Atk"], Naive: ["Speed", "Sp. Def"],
  Modest: ["Sp. Atk", "Attack"], Mild: ["Sp. Atk", "Defense"], Quiet: ["Sp. Atk", "Speed"], Bashful: ["", ""], Rash: ["Sp. Atk", "Sp. Def"],
  Calm: ["Sp. Def", "Attack"], Gentle: ["Sp. Def", "Defense"], Sassy: ["Sp. Def", "Speed"], Careful: ["Sp. Def", "Sp. Atk"], Quirky: ["", ""],
};

export function formatNature(nature) {
  const name = nature || "Desconocida";
  const effects = NATURE_EFFECTS[name];
  if (!effects) return name;
  if (!effects[0]) return `${name} (sin cambios)`;
  return `${name} (+${effects[0]}, -${effects[1]})`;
}

export function renderConfigForm(containerEl, data, isHost) {
  const defaults = {
    turns_per_year: 3,
    yearly_money: 1000000,
    year_event_counts: {
      1: { positive: 3, neutral: 0, negative: 0 },
      2: { positive: 3, neutral: 0, negative: 0 },
      3: { positive: 3, neutral: 0, negative: 0 },
    },
    year_pools: {
      1: { normal: 2, mega: 0, legendary: 0 },
      2: { normal: 2, mega: 1, legendary: 0 },
      3: { normal: 0, mega: 1, legendary: 2 },
    },
  };

  const config = data?.mode_config || {};
  const yp = config.year_pools || defaults.year_pools;
  const y1 = yp[1] || yp["1"] || defaults.year_pools[1];
  const y2 = yp[2] || yp["2"] || defaults.year_pools[2];
  const y3 = yp[3] || yp["3"] || defaults.year_pools[3];

  const y1_norm = config.year1_normal ?? y1.normal ?? 2;
  const y1_mega = config.year1_mega ?? y1.mega ?? 0;
  const y1_leg = config.year1_legendary ?? y1.legendary ?? 0;

  const y2_norm = config.year2_normal ?? y2.normal ?? 2;
  const y2_mega = config.year2_mega ?? y2.mega ?? 1;
  const y2_leg = config.year2_legendary ?? y2.legendary ?? 0;

  const y3_norm = config.year3_normal ?? y3.normal ?? 0;
  const y3_mega = config.year3_mega ?? y3.mega ?? 1;
  const y3_leg = config.year3_legendary ?? y3.legendary ?? 2;

  const legacyEventCount = config.turns_per_year ?? defaults.turns_per_year;
  const legacyEventCounts = {
    1: { positive: legacyEventCount, neutral: 0, negative: 0 },
    2: { positive: legacyEventCount, neutral: 0, negative: 0 },
    3: { positive: legacyEventCount, neutral: 0, negative: 0 },
  };
  const eventCounts = config.year_event_counts || legacyEventCounts;
  const y1_events = eventCounts[1] || eventCounts["1"] || defaults.year_event_counts[1];
  const y2_events = eventCounts[2] || eventCounts["2"] || defaults.year_event_counts[2];
  const y3_events = eventCounts[3] || eventCounts["3"] || defaults.year_event_counts[3];

  const yearly_money = config.yearly_money ?? config.starting_money ?? config.year_starting_money_1 ?? defaults.yearly_money;
  const combat_schedule_mode = config.combat_schedule_mode === "sequential" ? "sequential" : "parallel";

  containerEl.innerHTML = `
    <div class="subasta-config-container">
      <div class="config-section-title">⚙️ Configuración General</div>
      <div class="subasta-config-panel">
        <div class="form-group">
          <label for="subasta-yearly-money">💰 Dinero por Año (K):</label>
          <input type="number" id="subasta-yearly-money" value="${yearly_money / 1000}" min="0" step="50" ${!isHost ? "disabled" : ""} />
        </div>
        <div class="form-group" style="margin-top: 10px;">
          <label for="subasta-combat-schedule-mode">⚔️ Formato de Combates:</label>
          <select id="subasta-combat-schedule-mode" ${!isHost ? "disabled" : ""}>
            <option value="parallel" ${combat_schedule_mode === "parallel" ? "selected" : ""}>⚡ En paralelo</option>
            <option value="sequential" ${combat_schedule_mode === "sequential" ? "selected" : ""}>🎭 Por orden (1 a la vez + espectador)</option>
          </select>
        </div>
      </div>

      <div class="config-section-title" style="margin-top: 1rem;">🏆 Pokémon por jugador y pool</div>
      <p class="config-help-text">Rondas = cantidad × jugadores.</p>

      <div class="year-pools-config-grid">
        <!-- AÑO 1 -->
        <div class="year-pool-card">
          <div class="year-pool-card-header">
            <h4>Año 1 (Cap Nv. 20)</h4>
          </div>
          <div class="pool-input-row">
            <label for="subasta-year1-normal">🔵 Pool Normal:</label>
            <input type="number" id="subasta-year1-normal" value="${y1_norm}" min="0" max="10" ${!isHost ? "disabled" : ""} />
          </div>
          <div class="pool-input-row">
            <label for="subasta-year1-mega">🟣 Pool Mega:</label>
            <input type="number" id="subasta-year1-mega" value="${y1_mega}" min="0" max="10" ${!isHost ? "disabled" : ""} />
          </div>
          <div class="pool-input-row">
            <label for="subasta-year1-legendary">🟡 Pool Legendaria:</label>
            <input type="number" id="subasta-year1-legendary" value="${y1_leg}" min="0" max="10" ${!isHost ? "disabled" : ""} />
          </div>
        </div>

        <!-- AÑO 2 -->
        <div class="year-pool-card">
          <div class="year-pool-card-header">
            <h4>Año 2 (Cap Nv. 40)</h4>
          </div>
          <div class="pool-input-row">
            <label for="subasta-year2-normal">🔵 Pool Normal:</label>
            <input type="number" id="subasta-year2-normal" value="${y2_norm}" min="0" max="10" ${!isHost ? "disabled" : ""} />
          </div>
          <div class="pool-input-row">
            <label for="subasta-year2-mega">🟣 Pool Mega:</label>
            <input type="number" id="subasta-year2-mega" value="${y2_mega}" min="0" max="10" ${!isHost ? "disabled" : ""} />
          </div>
          <div class="pool-input-row">
            <label for="subasta-year2-legendary">🟡 Pool Legendaria:</label>
            <input type="number" id="subasta-year2-legendary" value="${y2_leg}" min="0" max="10" ${!isHost ? "disabled" : ""} />
          </div>
        </div>

        <!-- AÑO 3 -->
        <div class="year-pool-card">
          <div class="year-pool-card-header">
            <h4>Año 3 (Cap Nv. 100)</h4>
          </div>
          <div class="pool-input-row">
            <label for="subasta-year3-normal">🔵 Pool Normal:</label>
            <input type="number" id="subasta-year3-normal" value="${y3_norm}" min="0" max="10" ${!isHost ? "disabled" : ""} />
          </div>
          <div class="pool-input-row">
            <label for="subasta-year3-mega">🟣 Pool Mega:</label>
            <input type="number" id="subasta-year3-mega" value="${y3_mega}" min="0" max="10" ${!isHost ? "disabled" : ""} />
          </div>
          <div class="pool-input-row">
            <label for="subasta-year3-legendary">🟡 Pool Legendaria:</label>
            <input type="number" id="subasta-year3-legendary" value="${y3_leg}" min="0" max="10" ${!isHost ? "disabled" : ""} />
          </div>
        </div>
      </div>

      <div class="config-section-title" style="margin-top: 1rem;">🎲 Eventos por Año</div>
      <div class="year-pools-config-grid">
        ${[
          { year: 1, counts: y1_events, neutral: true, negative: true },
          { year: 2, counts: y2_events, neutral: true, negative: true },
          { year: 3, counts: y3_events, neutral: true, negative: false },
        ].map(({ year, counts, neutral, negative }) => `
          <div class="year-pool-card">
            <div class="year-pool-card-header"><h4>Año ${year}</h4></div>
            <div class="pool-input-row">
              <label for="subasta-year${year}-events-positive">✨ Positivos:</label>
              <input type="number" id="subasta-year${year}-events-positive" value="${counts.positive ?? 3}" min="0" max="10" ${!isHost ? "disabled" : ""} />
            </div>
            <div class="pool-input-row">
              <label for="subasta-year${year}-events-neutral">⚖️ Neutrales:</label>
              <input type="number" id="subasta-year${year}-events-neutral" value="${counts.neutral ?? 0}" min="0" max="10" ${!isHost || !neutral ? "disabled" : ""} />
            </div>
            <div class="pool-input-row">
              <label for="subasta-year${year}-events-negative">⚠️ Negativos:</label>
              <input type="number" id="subasta-year${year}-events-negative" value="${counts.negative ?? 0}" min="0" max="10" ${!isHost || !negative ? "disabled" : ""} />
            </div>
            ${!negative ? `<p class="config-help-text">No disponible en Año 3.</p>` : ""}
          </div>
        `).join("")}
      </div>
    </div>
  `;
}

export function readConfigForm(containerEl) {
  const getInt = (id, fallback = 0) => {
    const el = document.getElementById(id);
    return el ? parseInt(el.value, 10) || 0 : fallback;
  };

  const y1_norm = getInt("subasta-year1-normal", 2);
  const y1_mega = getInt("subasta-year1-mega", 0);
  const y1_leg = getInt("subasta-year1-legendary", 0);

  const y2_norm = getInt("subasta-year2-normal", 2);
  const y2_mega = getInt("subasta-year2-mega", 1);
  const y2_leg = getInt("subasta-year2-legendary", 0);

  const y3_norm = getInt("subasta-year3-normal", 0);
  const y3_mega = getInt("subasta-year3-mega", 1);
  const y3_leg = getInt("subasta-year3-legendary", 2);

  const year_event_counts = {
    1: {
      positive: getInt("subasta-year1-events-positive", 3),
      neutral: getInt("subasta-year1-events-neutral", 0),
      negative: getInt("subasta-year1-events-negative", 0),
    },
    2: {
      positive: getInt("subasta-year2-events-positive", 3),
      neutral: getInt("subasta-year2-events-neutral", 0),
      negative: getInt("subasta-year2-events-negative", 0),
    },
    3: {
      positive: getInt("subasta-year3-events-positive", 3),
      neutral: getInt("subasta-year3-events-neutral", 0),
      negative: getInt("subasta-year3-events-negative", 0),
    },
  };

  const yearly_money = getInt("subasta-yearly-money", 1000) * 1000;
  const scheduleEl = document.getElementById("subasta-combat-schedule-mode");
  const combat_schedule_mode = scheduleEl?.value === "sequential" ? "sequential" : "parallel";

  return {
    year_event_counts,
    combat_schedule_mode,
    starting_money: yearly_money,
    yearly_money: yearly_money,
    year_starting_money_1: yearly_money,
    year_starting_money_2: yearly_money,
    year_starting_money_3: yearly_money,
    year_pools: {
      1: { normal: y1_norm, mega: y1_mega, legendary: y1_leg },
      2: { normal: y2_norm, mega: y2_mega, legendary: y2_leg },
      3: { normal: y3_norm, mega: y3_mega, legendary: y3_leg },
    },
    year1_normal: y1_norm,
    year1_mega: y1_mega,
    year1_legendary: y1_leg,
    year2_normal: y2_norm,
    year2_mega: y2_mega,
    year2_legendary: y2_leg,
    year3_normal: y3_norm,
    year3_mega: y3_mega,
    year3_legendary: y3_leg,
  };
}

export function renderAuctionView(data, sessionClient, isHost, animFlags = {}) {
  const auction = data.current_auction || {};
  const myData = data.my_data || { money: 0 };
  const hints = auction.hints || {};
  const poke = auction.pokemon || {};
  const hintThresholds = auction.hint_thresholds || {};
  const revealPrice = Number(auction.reveal_price || 0);

  const isAuctionFinished = Boolean(auction.finished);
  const isWinnerPendingSecret = auction.awaiting_secret_choice && auction.winner === sessionClient.currentUsername;
  const canWinnerPreviewPokemon = isWinnerPendingSecret && poke.name && poke.image_url;
  const isFolded = (auction.folded_players || []).includes(sessionClient.currentUsername);
  const isHighBidder = auction.high_bidder === sessionClient.currentUsername;
  const canFold = !isFolded && !isHighBidder && !isWinnerPendingSecret;
  const pokeradarTypes = (auction.pokeradar_types || []).map((pokemonType) => escapeHtml(pokemonType));
  const pokeradarTypesReminder = pokeradarTypes.length
    ? ` <span>Tipos elegidos: <strong>${pokeradarTypes.join(" / ")}</strong>.</span>`
    : "";
  const pokeradarActive = auction.pokeradar_active === true;
  const pokeradarDiscount = auction.pokeradar_discount === true;
  const pokeradarPenalty = auction.pokeradar_penalty === true;
  const noSeContarActive = auction.no_se_contar_active === true;
  const aDeudaActive = auction.a_deuda_active === true;
  const noTouchBlocked = auction.no_touch_blocked === true;
  const minimumBidIncrement = noSeContarActive ? 50000 : 5000;
  const nextBidValue = noSeContarActive
    ? (Number(auction.current_bid) || 0) + minimumBidIncrement
    : getNextBidValue(auction.current_bid || 0);
  const getEffectiveAuctionCost = (bid) => {
    let adjustedBid = bid;
    if (pokeradarDiscount) adjustedBid = Math.round(bid * 0.60);
    else if (pokeradarPenalty) adjustedBid = Math.ceil(bid * 1.15);
    return aDeudaActive ? Math.ceil(adjustedBid * 1.25) : adjustedBid;
  };
  const discountedWinningBid = pokeradarDiscount
    ? Math.round((auction.current_bid || 0) * 0.60)
    : pokeradarPenalty
      ? Math.ceil((auction.current_bid || 0) * 1.15)
      : (auction.current_bid || 0);
  const effectiveWinningBid = getEffectiveAuctionCost(auction.current_bid || 0);
  const myBalance = Number(myData.money || 0);
  const nextBidEffectiveCost = getEffectiveAuctionCost(nextBidValue);
  const buyoutRawPrice = auction.my_buyout_price ?? auction.buyout_price ?? 5000;
  const buyoutEffectiveCost = getEffectiveAuctionCost(buyoutRawPrice);
  const canAffordNextBid = myBalance >= nextBidEffectiveCost;
  const canAffordBuyout = myBalance >= buyoutEffectiveCost;
  const secretCost = Math.ceil(effectiveWinningBid * 0.1);
  const revealHoldUntil = Number(auction.reveal_hold_until || 0) * 1000;
  const revealCountdownMs = revealHoldUntil > 0 ? Math.max(0, revealHoldUntil - Date.now()) : 0;
  const revealPercent = revealHoldUntil > 0 ? Math.max(0, Math.min(100, (revealCountdownMs / 5000) * 100)) : 0;
  const isPubliclyRevealed = Boolean(auction.publicly_revealed === true || (auction.finished && !poke.is_hidden && poke.name && poke.image_url));
  const isBidRevealMet = Boolean(revealPrice > 0 && (Number(auction.current_bid) || 0) >= revealPrice);
  const isPokemonRevealed = Boolean(
    auction.early_reveal === true ||
    auction.pokemon_revealed === true ||
    isBidRevealMet ||
    (
      !auction.awaiting_secret_choice &&
      auction.finished &&
      poke &&
      poke.name &&
      poke.image_url &&
      (isPubliclyRevealed || (!auction.reveal_hold_until || revealCountdownMs <= 5000))
    )
  );

  const hintPrimaryType = hints.primary_type && !String(hints.primary_type).includes("🔒")
    ? formatTypeEs(hints.primary_type)
    : hints.primary_type || (hintThresholds.primary_type ? `🔒 Incógnito ($${formatMoneyCompact(hintThresholds.primary_type)})` : "🔒 Incógnito");

  const hintSecondaryType = hints.secondary_type && !String(hints.secondary_type).includes("🔒")
    ? (hints.secondary_type === "No tiene" ? "No tiene" : formatTypeEs(hints.secondary_type))
    : hints.secondary_type || (hintThresholds.secondary_type ? `🔒 Incógnito ($${formatMoneyCompact(hintThresholds.secondary_type)})` : "🔒 Incógnito");

  const hintAbInfo = hints.ability && !String(hints.ability).includes("🔒") ? getAbilityTextEs(hints.ability) : null;
  const hintAbility = hintAbInfo
    ? `<a href="${buildWikidexUrl(hintAbInfo.es)}" target="_blank" rel="noopener noreferrer" class="badge-link" title="${escapeHtml(hintAbInfo.desc)}">${escapeHtml(hintAbInfo.es)}</a>${hintAbInfo.desc ? `<div style="font-size:0.75rem;color:var(--text-muted);margin-top:2px;">ℹ️ ${escapeHtml(hintAbInfo.desc)}</div>` : ""}`
    : hints.ability || (hintThresholds.ability ? `🔒 Incógnito ($${formatMoneyCompact(hintThresholds.ability)})` : "🔒 Incógnito");

  const hintNature = hints.nature && !String(hints.nature).includes("🔒")
    ? formatNature(hints.nature)
    : hints.nature || (hintThresholds.nature ? `🔒 Incógnito ($${formatMoneyCompact(hintThresholds.nature)})` : "🔒 Incógnito");

  const tier = data.current_phase_tier || (auction.phase_tier || (isMegaPokemon(poke) ? "mega" : "normal"));
  const tierDisplayName = tier === "mega" ? "🟣 Pool Mega" : (tier === "legendary" ? "🟡 Pool Legendaria" : "🔵 Pool Normal");
  const myWon = data.my_phase_pokemon_won ?? 0;
  const quota = data.current_phase_quota ?? auction.phase_quota ?? 1;
  const completedRounds = data.current_phase_rounds_completed ?? 0;
  const totalRounds = data.current_phase_total_rounds ?? quota;
  const currentPhaseIdx = (data.current_pool_phase_index ?? 0) + 1;
  const totalPhases = (data.current_year_phases?.length) || 1;
  const showAuctionStats = isPokemonRevealed || canWinnerPreviewPokemon;
  const rawStats = (showAuctionStats && poke && typeof poke.stats === "object") ? poke.stats : null;
  const statDefs = [
    { label: "HP", keys: ["hp"] },
    { label: "ATK", keys: ["attack", "atk"] },
    { label: "DEF", keys: ["defense", "def", "def_"] },
    { label: "SPA", keys: ["special-attack", "spa"] },
    { label: "SPD", keys: ["special-defense", "spd"] },
    { label: "SPE", keys: ["speed", "spe"] },
  ];
  const statEntries = rawStats
    ? statDefs.map((def) => {
        const val = def.keys.reduce((acc, k) => (acc !== null ? acc : (rawStats[k] !== undefined ? Number(rawStats[k]) : null)), null);
        return { label: def.label, val: Number.isFinite(val) ? val : 0 };
      })
    : [];
  const hasRealStats = statEntries.some((s) => s.val > 0);
  const bstTotal = statEntries.reduce((sum, s) => sum + s.val, 0);
  const getStatBarColor = (v) => (v >= 115 ? "#22c55e" : v >= 85 ? "#84cc16" : v >= 60 ? "#eab308" : "#ef4444");
  const auctionStatsHtml = hasRealStats
    ? `
      <div class="auction-base-stats">
        <div class="auction-stats-head">
          <span>STATS BASE</span>
          <span class="auction-bst-total">BST ${bstTotal}</span>
        </div>
        <div class="auction-stats-rows">
          ${statEntries.map((s, idx) => {
            const pct = Math.min(100, Math.round((s.val / 180) * 100));
            const animClass = animFlags.animateStats ? " subasta-stat-animate" : "";
            return `
              <div class="auction-stat-row">
                <span class="auction-stat-label">${s.label}</span>
                <span class="auction-stat-val">${s.val}</span>
                <div class="auction-stat-track">
                  <div class="auction-stat-fill${animClass}" style="width:${pct}%; --stat-pct:${pct}%; --stat-index:${idx}; background:${getStatBarColor(s.val)};"></div>
                </div>
              </div>
            `;
          }).join("")}
        </div>
      </div>
    `
    : `
      <div class="auction-base-stats auction-base-stats--locked">
        <div class="auction-stats-head">
          <span>STATS BASE</span>
          <span class="auction-bst-total">🔒 $${formatMoneyCompact(revealPrice)}</span>
        </div>
      </div>
    `;

  const unlockedHints = animFlags.unlockedHints instanceof Set ? animFlags.unlockedHints : new Set();
  const moneyDelta = Number(animFlags.moneyDelta || 0);
  const moneyDeltaHtml = moneyDelta !== 0
    ? `<span class="subasta-money-delta ${moneyDelta > 0 ? "subasta-money-delta--gain" : "subasta-money-delta--loss"}">${moneyDelta > 0 ? "+" : "-"}$${formatMoneyCompact(Math.abs(moneyDelta))}</span>`
    : "";
  const isBuyoutWin = Boolean(isAuctionFinished && auction.buyout_triggered);
  const soldStampHtml = isAuctionFinished
    ? `<div class="subasta-sold-stamp ${isBuyoutWin ? "subasta-sold-stamp--buyout" : ""} ${animFlags.animateSold ? "is-stamping" : ""}">${isBuyoutWin ? "BUYOUT" : "VENDIDO"}</div>`
    : "";

  let html = `
    <div class="subasta-header">
      <span class="badge badge-primary">${data.stage_name}</span>
      <span class="badge badge-gold">${tierDisplayName} · F${currentPhaseIdx}/${totalPhases} · R${Math.min(completedRounds + 1, totalRounds)}/${totalRounds} · ${myWon} míos</span>
      <span class="badge badge-success subasta-balance-badge">Saldo $${formatMoneyCompact(myData.money || 0)}${moneyDeltaHtml}</span>
    </div>

    <div class="auction-grid">
      <!-- Tarjeta del Pokémon Subastado -->
      <div class="card auction-poke-card ${auction.ditto_reveal && (canWinnerPreviewPokemon || (isPokemonRevealed && isPubliclyRevealed)) ? 'auction-poke-card--ditto' : ''}">
        ${soldStampHtml}
        ${(() => {
          const dittoReveal = auction.ditto_reveal || null;
          const showDittoReveal = Boolean(dittoReveal && (canWinnerPreviewPokemon || (isPokemonRevealed && isPubliclyRevealed)));
          const showDittoMorph = Boolean(showDittoReveal && animFlags.animateDittoReveal && dittoReveal.disguised_image_url);
          const titleText = isPokemonRevealed || canWinnerPreviewPokemon
            ? `${poke.is_shiny ? '✨ ' : ''}${poke.name}${poke.is_shiny ? ' ✨' : ''}`
            : "Pokémon Incógnito";
          const wrapperClasses = [
            "poke-image-wrapper",
            (isPokemonRevealed || canWinnerPreviewPokemon) ? "poke-image-wrapper--revealed" : "",
            showDittoReveal ? "poke-image-wrapper--ditto-reveal" : "",
            showDittoMorph ? "is-ditto-morphing" : ((isPokemonRevealed || canWinnerPreviewPokemon) && animFlags.animateReveal ? "subasta-poke-reveal" : ""),
          ].filter(Boolean).join(" ");

          return `
            <h3 class="auction-pokemon-title ${canWinnerPreviewPokemon ? 'auction-pokemon-title--winner' : ''} ${showDittoReveal ? 'auction-pokemon-title--ditto' : ''}">${titleText}</h3>
            <div class="${wrapperClasses}">
              ${showDittoMorph
                ? `
                  <img src="${dittoReveal.disguised_image_url}" alt="${escapeHtml(dittoReveal.disguised_name || 'Pokémon')}" class="poke-thumb poke-thumb--ditto-disguise" />
                  <img src="${poke.image_url}" alt="${escapeHtml(poke.name || 'Ditto')}" class="poke-thumb poke-thumb--revealed poke-thumb--ditto-true" />
                `
                : (isPokemonRevealed || canWinnerPreviewPokemon
                  ? `<img src="${poke.image_url}" alt="${escapeHtml(poke.name || 'Pokémon')}" class="poke-thumb poke-thumb--revealed" />`
                  : `<div class="poke-unknown-avatar">❓</div>`)}
            </div>
            ${showDittoReveal ? `
              <div class="ditto-reveal-banner ${animFlags.animateDittoReveal ? 'is-animating' : ''}">
                <span>🟣 ¡PLOT TWIST! <strong>${escapeHtml(dittoReveal.disguised_name || "El Pokémon")}</strong> era un <strong>Ditto</strong></span>
                <small>Imposter · Timid · Nv. ${poke.level || 20}</small>
              </div>
            ` : ""}
          `;
        })()}
        ${isPokemonRevealed && auction.finished ? `<p class="base-price"><strong>Adjudicado a:</strong> ${auction.winner || "Ninguno"}</p>` : `<p class="base-price">Precio Inicial: <strong>$${formatMoneyCompact(auction.base_price || 5000)}</strong></p>`}

        ${auction.reveal_hold_until ? `
          <div class="reveal-countdown" style="margin-top: 10px;">
            <div style="display:flex; justify-content:space-between; font-size: 11px; margin-bottom: 4px; color: var(--text-muted);">
              <span>REVELANDO</span>
              <span>${Math.max(0, Math.ceil(revealCountdownMs / 1000))}s</span>
            </div>
            <div data-reveal-bar style="direction: rtl; width: 100%; height: 6px; background: var(--border-dim); overflow: hidden;">
              <div data-reveal-fill style="height: 100%; width: ${revealPercent}%; background: var(--accent-gold); transition: width 0.12s linear;"></div>
            </div>
          </div>
        ` : ""}

        <div class="hints-box hints-box--compact">
          <ul>
            <li class="${unlockedHints.has("primary_type") ? "subasta-hint-unlock" : ""}"><span>Tipo 1</span><strong>${hintPrimaryType}</strong></li>
            <li class="${unlockedHints.has("secondary_type") ? "subasta-hint-unlock" : ""}"><span>Tipo 2</span><strong>${hintSecondaryType}</strong></li>
            <li class="${unlockedHints.has("ability") ? "subasta-hint-unlock" : ""}"><span>Habilidad</span><strong>${hintAbility}</strong></li>
            <li class="${unlockedHints.has("nature") ? "subasta-hint-unlock" : ""}"><span>Naturaleza</span><strong>${hintNature}</strong></li>
          </ul>
        </div>

        ${auctionStatsHtml}
      </div>

      <!-- Panel de Puja y Estado -->
      <div class="card auction-controls-card ${animFlags.animateBid ? "subasta-bid-flash" : ""}">
        <h3>Estado de la Puja</h3>
        <p class="current-bid-display ${auction.high_bidder === sessionClient.currentUsername ? 'current-bid-display--win' : 'current-bid-display--lose'} ${animFlags.animateBid ? "subasta-bid-tick" : ""}">Puja Actual: <span>$${formatMoneyCompact(auction.current_bid || 0)}</span></p>
        <p class="high-bidder-display">Mayor Pujador: <strong class="${auction.high_bidder === sessionClient.currentUsername ? 'high-bidder-display--win' : 'high-bidder-display--lose'} ${animFlags.animateBidder ? "subasta-bidder-slide" : ""}">${auction.high_bidder || "Ninguno"}</strong></p>
        ${pokeradarDiscount ? `
          <p class="text-success">📡 Pokeradar (-40%): $${formatMoneyCompact(discountedWinningBid)}${pokeradarTypesReminder}</p>
        ` : pokeradarPenalty ? `
          <p class="text-warning">📡 Pokeradar (+15% otro tipo): $${formatMoneyCompact(discountedWinningBid)}${pokeradarTypesReminder}</p>
        ` : pokeradarActive ? `
          <p class="text-muted">📡 Pokeradar activo${pokeradarTypesReminder}: -40% si coincide, +15% si no.</p>
        ` : ""}
        ${noSeContarActive ? `
          <p class="text-warning">🧮 No Sé Contar: incremento mín. +$50K.</p>
        ` : ""}
        ${aDeudaActive ? `
          <p class="text-warning">💸 A Deuda (+25%)${auction.current_bid ? `: coste actual $${formatMoneyCompact(effectiveWinningBid)}` : ""}.</p>
        ` : ""}
        ${noTouchBlocked ? `
          <p class="text-warning">👀 Sin pujas esta ronda.</p>
        ` : ""}

        ${isAuctionFinished && !isWinnerPendingSecret ? `
          <div class="secret-choice-modal">
            ${auction.no_affordable_bidders ? `
              <h4>🏁 Subasta sin fondos disponibles</h4>
              <p>Ningún jugador tiene saldo suficiente para cubrir el precio base de esta fase.</p>
            ` : `
              <h4>🏁 Subasta terminada</h4>
              <p>Esperando confirmación de <strong>${auction.winner || "Ninguno"}</strong>.</p>
            `}
          </div>
        ` : isWinnerPendingSecret ? `
          <div class="secret-choice-modal ${auction.ditto_reveal ? 'secret-choice-modal--ditto' : ''}">
            ${auction.ditto_reveal ? `
              <h4>🟣 ¡Sorpresa! ¡${escapeHtml(auction.ditto_reveal.disguised_name || 'Este Pokémon')} resultó ser un Ditto!</h4>
              <p>Habilidad <strong>Imposter</strong> · Naturaleza <strong>Timid</strong> · Nv. <strong>${poke.level || 20}</strong>. ¿Ocultar a <strong>Ditto</strong> por <strong>$${formatMoneyCompact(secretCost)}</strong> (10%)?</p>
            ` : `
              <h4>🎉 ¡Ganaste a ${poke.name || 'este Pokémon'}!</h4>
              <p>¿Ocultar a <strong>${poke.name}</strong> por <strong>$${formatMoneyCompact(secretCost)}</strong> (10%)?</p>
            `}
            <div class="btn-group">
              <button id="btn-secret-yes" class="btn btn-primary">🔒 Ocultar · $${formatMoneyCompact(secretCost)}</button>
              <button id="btn-secret-no" class="btn btn-secondary">👁️ Mostrar gratis</button>
            </div>
          </div>
        ` : `
          <div class="bidding-actions">
            ${isHighBidder ? `
              <div class="high-bidder-winning-notice">
                <span class="high-bidder-icon">👑</span>
                <div>
                  <strong>Vas ganando — espera otra puja.</strong>
                </div>
              </div>
            ` : `
              <div class="bid-input-group">
                <input type="number" id="custom-bid-amount" value="${nextBidValue}" step="${minimumBidIncrement}" min="${nextBidValue}" max="${Math.max(nextBidValue, myBalance)}" ${!canAffordNextBid ? "disabled" : ""} />
                <button id="btn-bid-custom" class="btn btn-success" ${isFolded || auction.pokeradar_blocked || noTouchBlocked || !canAffordNextBid ? "disabled" : ""}>Pujar</button>
              </div>
              ${!canAffordNextBid && !isFolded && !noTouchBlocked ? `<p class="text-warning" style="font-size:0.82rem;margin-top:0.35rem;">Saldo insuficiente para pujar (necesitas $${formatMoneyCompact(nextBidEffectiveCost)}).</p>` : ""}
            `}

            ${!isHighBidder ? `
              <div class="btn-group">
                <button id="btn-buyout" class="btn btn-warning" title="${escapeHtml([auction.my_buyout_note, pokeradarDiscount ? "con Pokeradar" : "", aDeudaActive ? "con A Deuda" : "", !canAffordBuyout ? "Saldo insuficiente" : ""].filter(Boolean).join(" · "))}" ${isFolded || auction.pokeradar_blocked || noTouchBlocked || !canAffordBuyout ? "disabled" : ""}>Compra Directa · $${formatMoneyCompact(buyoutEffectiveCost)}</button>
                ${auction.has_master_ball ? `<button id="btn-buyout-master-ball" class="btn btn-primary" ${isFolded || auction.pokeradar_blocked || noTouchBlocked ? "disabled" : ""}>Master Ball (Gratis)</button>` : ""}
                <button id="btn-fold" class="btn btn-danger" ${!canFold ? "disabled" : ""}>${isFolded ? "Retirado" : "Retirarse"}</button>
              </div>
            ` : ""}
          </div>
        `}
        ${isHost ? `
          <div class="host-stage-bar" style="margin-top:0.75rem;">
            <button id="btn-force-next-stage" class="btn btn-secondary btn-small">⏩ Terminar Subasta y pasar a Eventos</button>
          </div>
        ` : ""}
      </div>
    </div>
  `;

  return html;
}

export function renderTurnEventsView(data, sessionClient, isHost) {
  const turnEvent = data.current_turn_event || {};
  const myData = data.my_data || {};
  const isResolved = myData.resolved_turn;

  // V2.0: Si el jugador tiene 3 opciones de evento pendientes de elegir, mostrar pantalla de selección 1-de-3
  const closedBanner = data.auction_closed_notice
    ? `<div class="alert-banner text-warning" style="margin-bottom:0.75rem;padding:0.65rem 0.9rem;border-radius:10px;background:rgba(245,158,11,0.12);border:1px solid rgba(245,158,11,0.35);">🏁 ${escapeHtml(data.auction_closed_notice)}</div>`
    : "";
  if (!isResolved && Array.isArray(data.current_turn_event_choices) && data.current_turn_event_choices.length > 0) {
    const choicesHtml = renderTurnEventChoicesView(data, sessionClient);
    const hostBar = isHost
      ? `<div class="host-stage-bar"><button id="btn-force-next-stage" class="btn btn-secondary btn-small">⏩ Avanzar Etapa</button></div>`
      : "";
    return closedBanner + choicesHtml + hostBar;
  }

  const isAwaitingResultConfirmation = turnEvent.awaiting_confirmation === true;
  const pokemonList = myData.pokemon || [];
  const natureNames = Object.keys(NATURE_EFFECTS);
  const isNatureChange = turnEvent.type === "nature_change";
  const isPokemonTraffic = turnEvent.type === "pokemon_traffic";
  const isWonderTrade = turnEvent.type === "wonder_trade";
  const isCoinflip = turnEvent.type === "coinflip";
  const isMasterDisk = turnEvent.type === "master_disk";
  const isPokeradar = turnEvent.type === "pokeradar";
  const isChampionRelic = turnEvent.type === "champion_relic";
  const isBlackMarket = turnEvent.type === "black_market_box";
  const isRiskyExpedition = turnEvent.type === "risky_expedition";
  const isSupplyLiquidation = turnEvent.type === "supply_liquidation";
  const isLabDoping = turnEvent.type === "lab_doping";
  const coinflipMaxBet = Number(turnEvent.max_bet || 100000);
  const coinflipMaxK = Math.floor(coinflipMaxBet / 1000);
  const myInventoryEntries = Object.entries(myData.items || {}).filter(([, qty]) => Number(qty) > 0);
  const playerMoney = Number(myData.money || 0);
  const eventCategory = {
    positive: "✨ Evento positivo",
    neutral: "⚖️ Evento neutral",
    negative: "⚠️ Evento negativo",
  }[turnEvent.category] || "🎲 Evento";
  const isItemReward = turnEvent.reward_is_random === true
    && (turnEvent.granted_item || turnEvent.granted_items?.length);

  return `
    <div class="card event-turn-card">
      <h2>🎲 ${data.stage_name} — Turno ${data.current_turn} de ${data.max_turns}</h2>
      <hr />

      <div class="event-details">
        <span class="badge badge-primary">${eventCategory}</span>
        <h3>${turnEvent.title || "Evento de Turno"}</h3>
        <p>${turnEvent.description || "Un evento ha ocurrido en tu trayectoria."}</p>
      </div>

      <div class="turn-action-box">
        ${isResolved ? `
          <p class="text-success">✓ Resuelto. Esperando al resto...</p>
          ${turnEvent.result_message ? `<p>${turnEvent.result_message}</p>` : ""}
          ${turnEvent.type === "wonder_trade" && turnEvent.result_pokemon ? `
            <div class="wonder-trade-result">
              <h3>🎁 Pokémon obtenido: ${turnEvent.result_pokemon.name}</h3>
              ${turnEvent.result_pokemon.image_url ? `<img src="${turnEvent.result_pokemon.image_url}" alt="${turnEvent.result_pokemon.name}" style="width: 160px; height: 160px; object-fit: contain;" />` : ""}
            </div>
          ` : ""}
        ` : isAwaitingResultConfirmation && turnEvent.type === "wonder_trade" ? `
          <p class="text-success">${turnEvent.result_message || "Intercambio realizado."}</p>
          ${turnEvent.result_pokemon ? `
            <div class="wonder-trade-result">
              <h3>🎁 Pokémon obtenido: ${turnEvent.result_pokemon.name}</h3>
              ${turnEvent.result_pokemon.image_url ? `<img src="${turnEvent.result_pokemon.image_url}" alt="${turnEvent.result_pokemon.name}" style="width: 160px; height: 160px; object-fit: contain;" />` : ""}
            </div>
          ` : ""}
          <button id="btn-confirm-event-result" class="btn btn-primary btn-large">Continuar</button>
        ` : isAwaitingResultConfirmation && turnEvent.type === "coinflip" ? `
          <p class="text-success">${turnEvent.result_message || "Confirma el resultado de la moneda."}</p>
        ` : isAwaitingResultConfirmation && (turnEvent.type === "black_market_box" || turnEvent.type === "lab_doping") ? `
          <p class="text-success">${turnEvent.result_message || "Resultado listo."}</p>
          <button id="btn-confirm-event-result" class="btn btn-primary btn-large">Continuar</button>
        ` : isNatureChange ? `
          <div class="nature-change-form">
            <label for="nature-change-pokemon">Pokémon:</label>
            <select id="nature-change-pokemon" ${pokemonList.length ? "" : "disabled"}>
              ${pokemonList.map((poke, idx) => `<option value="${idx}">${poke.name || `Pokémon ${idx + 1}`} — ${formatNature(poke.nature)}</option>`).join("")}
            </select>
            <label for="nature-change-nature">Nueva naturaleza:</label>
            <select id="nature-change-nature" ${pokemonList.length ? "" : "disabled"}>
              ${natureNames.filter((nature) => nature !== (pokemonList[0]?.nature || "")).map((nature) => `<option value="${nature}">${formatNature(nature)}</option>`).join("")}
            </select>
            <button id="btn-change-nature" class="btn btn-primary btn-large" ${pokemonList.length ? "" : "disabled"}>Cambiar naturaleza</button>
          </div>
        ` : isPokemonTraffic ? `
          <div class="pokemon-traffic-form">
            <p>Elige un Pokémon para vender:</p>
            <select id="traffic-pokemon-select" ${pokemonList.length ? "" : "disabled"}>
              ${pokemonList.map((poke, idx) => `<option value="${idx}">${poke.name || `Pokémon ${idx + 1}`}</option>`).join("")}
            </select>
            <div style="display: flex; gap: 0.75rem; margin-top: 0.75rem; flex-wrap: wrap;">
              <button id="btn-pokemon-traffic-sell" class="btn btn-primary btn-large" ${pokemonList.length ? "" : "disabled"}>💰 Vender Pokémon</button>
              <button id="btn-pokemon-traffic-skip" class="btn btn-secondary btn-large">❌ Rechazar oferta</button>
            </div>
            <p style="font-size: 0.85rem; color: #9ca3af; margin-top: 0.5rem;">Perderás el Pokémon y ganarás entre $50K y $220K</p>
          </div>
        ` : isWonderTrade ? `
          <div class="pokemon-traffic-form">
            ${pokemonList.length ? `
              <p>Elige el Pokémon que quieres intercambiar:</p>
              <select id="wonder-trade-pokemon-select">
                ${pokemonList.map((poke, idx) => `<option value="${idx}">${poke.name || `Pokémon ${idx + 1}`}</option>`).join("")}
              </select>
              <button id="btn-wonder-trade" class="btn btn-primary btn-large">🔄 Intercambiar Pokémon</button>
            ` : `
              <p>No tienes Pokémon para intercambiar.</p>
              <button id="btn-resolve-event" class="btn btn-secondary btn-large">Resolver evento</button>
            `}
          </div>
        ` : isCoinflip ? `
          <div class="pokemon-traffic-form">
            <label for="coinflip-amount">Cantidad a apostar (máximo $${coinflipMaxK}K):</label>
            <input type="number" id="coinflip-amount" min="0.001" max="${Math.min(coinflipMaxK, Math.floor(playerMoney) / 1000)}" step="0.001" value="${Math.min(coinflipMaxK, Math.floor(playerMoney) / 1000)}" ${playerMoney >= 1 ? "" : "disabled"} />
            <div style="display:flex;gap:0.75rem;margin-top:0.75rem;flex-wrap:wrap;">
              <button id="btn-coinflip-accept" class="btn btn-primary btn-large" ${playerMoney >= 1 ? "" : "disabled"}>🪙 Apostar</button>
              <button id="btn-coinflip-decline" class="btn btn-secondary btn-large">Rechazar oferta</button>
            </div>
          </div>
        ` : isMasterDisk ? `
          <div class="pokemon-traffic-form">
            <div style="display:flex;gap:0.75rem;flex-wrap:wrap;">
              <button id="btn-master-disk-accept" class="btn btn-primary btn-large" ${playerMoney >= 50000 ? "" : "disabled"}>💿 Pagar $50K</button>
              <button id="btn-master-disk-decline" class="btn btn-secondary btn-large">Rechazar oferta</button>
            </div>
            ${playerMoney < 50000 ? '<p>No tienes suficiente dinero para aceptar.</p>' : ""}
          </div>
        ` : isPokeradar ? `
          <div class="pokemon-traffic-form">
            <p>Elige 1 tipo elemental. En la próxima subasta tu primer Pokémon de ese tipo costará 40% menos; mientras no lo consigas, los de otro tipo costarán +15% extra.</p>
            <label for="pokeradar-type-one">Tipo objetivo:</label>
            <select id="pokeradar-type-one">
              ${POKEMON_TYPES.map((pokemonType) => `<option value="${pokemonType}">${pokemonType}</option>`).join("")}
            </select>
            <div style="display:flex;gap:0.75rem;margin-top:0.75rem;flex-wrap:wrap;">
              <button id="btn-pokeradar-accept" class="btn btn-primary btn-large">📡 Activar Pokeradar</button>
            </div>
          </div>
        ` : isChampionRelic ? `
          <div class="pokemon-traffic-form">
            <p>Elige tu recompensa final:</p>
            <div style="display:flex;gap:0.75rem;flex-wrap:wrap;margin-bottom:0.75rem;">
              <button id="btn-champion-relic-omni" class="btn btn-primary btn-large">✨ 1× OmniPiedra</button>
            </div>
            <label for="champion-relic-mint">O elige una Menta + $75K:</label>
            <select id="champion-relic-mint">
              ${natureNames.map((n) => `<option value="${n} Mint">${n} Mint (${formatNature(n)})</option>`).join("")}
            </select>
            <div style="display:flex;gap:0.75rem;margin-top:0.75rem;flex-wrap:wrap;">
              <button id="btn-champion-relic-mint" class="btn btn-success btn-large">🌿 Menta elegida + $75K</button>
            </div>
          </div>
        ` : isBlackMarket ? `
          <div class="pokemon-traffic-form">
            <div style="display:flex;gap:0.75rem;flex-wrap:wrap;">
              <button id="btn-black-market-accept" class="btn btn-primary btn-large" ${playerMoney >= 60000 ? "" : "disabled"}>🎰 Comprar Caja ($60K)</button>
              <button id="btn-black-market-decline" class="btn btn-secondary btn-large">Rechazar oferta</button>
            </div>
            ${playerMoney < 60000 ? '<p>No tienes suficiente dinero para aceptar.</p>' : ""}
          </div>
        ` : isRiskyExpedition ? `
          <div class="pokemon-traffic-form">
            <div style="display:flex;gap:0.75rem;flex-wrap:wrap;">
              <button id="btn-risky-expedition-accept" class="btn btn-primary btn-large">⛏️ Aceptar (Prob /2 · Premio x2)</button>
              <button id="btn-risky-expedition-decline" class="btn btn-secondary btn-large">Rechazar oferta</button>
            </div>
          </div>
        ` : isSupplyLiquidation ? `
          <div class="pokemon-traffic-form">
            ${myInventoryEntries.length ? `
              <label for="supply-liquidation-item">Elige un objeto para vender por $90K:</label>
              <select id="supply-liquidation-item">
                ${myInventoryEntries.map(([itemName, qty]) => `<option value="${escapeHtml(itemName)}">${escapeHtml(getItemTextEs(itemName).es)} (x${qty})</option>`).join("")}
              </select>
              <div style="display:flex;gap:0.75rem;margin-top:0.75rem;flex-wrap:wrap;">
                <button id="btn-supply-liquidation-accept" class="btn btn-primary btn-large">⚖️ Entregar por +$90K</button>
                <button id="btn-supply-liquidation-decline" class="btn btn-secondary btn-large">Rechazar oferta</button>
              </div>
            ` : `
              <p>No tienes objetos en tu inventario para entregar.</p>
              <button id="btn-supply-liquidation-decline" class="btn btn-secondary btn-large">Continuar</button>
            `}
          </div>
        ` : isLabDoping ? `
          <div class="pokemon-traffic-form">
            ${Number(turnEvent.doping_year || data.current_year || 2) <= 2 ? `
              ${pokemonList.length ? `
                <label for="lab-doping-pokemon">Elige el Pokémon que recibirá +100 EVs de límite:</label>
                <select id="lab-doping-pokemon">
                  ${pokemonList.map((poke, idx) => `<option value="${idx}">${escapeHtml(poke.name || `Pokémon ${idx + 1}`)}</option>`).join("")}
                </select>
                <div style="display:flex;gap:0.75rem;margin-top:0.75rem;flex-wrap:wrap;">
                  <button id="btn-lab-doping-accept" class="btn btn-primary btn-large" ${playerMoney >= 90000 ? "" : "disabled"}>💉 Pagar $90K (+100 EVs)</button>
                  <button id="btn-lab-doping-decline" class="btn btn-secondary btn-large">Rechazar oferta</button>
                </div>
                ${playerMoney < 90000 ? '<p>No tienes suficiente dinero para aceptar.</p>' : ""}
              ` : `
                <p>No tienes Pokémon disponibles.</p>
                <button id="btn-lab-doping-decline" class="btn btn-secondary btn-large">Continuar</button>
              `}
            ` : `
              <div style="display:flex;gap:0.75rem;flex-wrap:wrap;">
                <button id="btn-lab-doping-accept" class="btn btn-primary btn-large" ${playerMoney >= 90000 ? "" : "disabled"}>💉 Pagar $90K (Choice / Life Orb)</button>
                <button id="btn-lab-doping-decline" class="btn btn-secondary btn-large">Rechazar oferta</button>
              </div>
              ${playerMoney < 90000 ? '<p>No tienes suficiente dinero para aceptar.</p>' : ""}
            `}
          </div>
        ` : turnEvent.is_order_exclusive ? `
          ${renderOrderExclusiveEventControls(data, sessionClient)}
        ` : isItemReward ? `
          <button id="btn-resolve-event" class="btn btn-primary btn-large">🎰 Girar ruleta</button>
          ${data.orders?.order?.key === "pereza" ? `<button type="button" id="btn-pereza-skip-event" class="btn btn-secondary" style="margin-top:0.75rem;">${turnEvent.category === "negative" ? "💤 Saltar (Sin bono)" : "💤 Saltar (+$25K)"}</button>` : ""}
        ` : `
          <button id="btn-resolve-event" class="btn btn-primary btn-large">✨ Resolver</button>
          ${data.orders?.order?.key === "pereza" ? `<button type="button" id="btn-pereza-skip-event" class="btn btn-secondary" style="margin-top:0.75rem;">${turnEvent.category === "negative" ? "💤 Saltar (Sin bono)" : "💤 Saltar (+$25K)"}</button>` : ""}
        `}
      </div>

      ${isHost ? `
        <div class="host-stage-bar">
          <button id="btn-force-next-stage" class="btn btn-secondary btn-small">⏩ Avanzar Etapa</button>
        </div>
      ` : ""}
    </div>
  `;
}

export function renderExportView(data, sessionClient, isHost, selectedPvpIndices = null) {
  const standings = data.standings || [];
  const players = Object.keys(data.all_players || {});
  const isFinalStage = Number(data.stage) === 12;
  const myData = data.my_data || {};
  const myUsername = sessionClient?.currentUsername || "";
  const allPokemon = myData.pokemon || [];
  const pokemonForSale = allPokemon;

  const tournament = data.tournament_phase || {
    year: data.current_year || 1,
    mode: data.combat_schedule_mode || "parallel",
    status: "team_setup",
    locked_players: [],
    my_locked_team_indices: [],
    is_my_team_locked: false,
    matches: [],
    current_match_id: null,
  };

  const isSequential = tournament.mode === "sequential";
  const isMyTeamLocked = Boolean(tournament.is_my_team_locked);
  const lockedPlayers = tournament.locked_players || [];
  const matches = tournament.matches || [];
  const allMatchesCompleted = matches.length > 0 && matches.every((m) => m.status === "completed");

  // Resolver los índices que se muestran en la vista previa de alineación (máx 6)
  const requiredCount = Math.min(6, allPokemon.length);
  let draftIndices = [];
  if (isMyTeamLocked && Array.isArray(tournament.my_locked_team_indices) && tournament.my_locked_team_indices.length > 0) {
    draftIndices = tournament.my_locked_team_indices;
  } else if (Array.isArray(selectedPvpIndices) && selectedPvpIndices.length > 0) {
    draftIndices = selectedPvpIndices.filter((idx) => Boolean(allPokemon[idx])).slice(0, 6);
  }
  if (draftIndices.length === 0 && allPokemon.length > 0) {
    draftIndices = allPokemon.slice(0, 6).map((_, i) => i);
  }

  const teamPreviewSlots = Array.from({ length: 6 }, (_, slotIdx) => {
    const pokeIdx = draftIndices[slotIdx];
    const poke = pokeIdx !== undefined ? allPokemon[pokeIdx] : null;
    if (!poke) {
      return `
        <div class="pvp-lineup-slot is-empty">
          <span class="pvp-lineup-num">#${slotIdx + 1}</span>
          <span class="pvp-lineup-empty">—</span>
        </div>
      `;
    }
    return `
      <div class="pvp-lineup-slot ${slotIdx === 0 ? "is-leader" : ""}">
        <span class="pvp-lineup-num">#${slotIdx + 1}</span>
        <div class="pvp-lineup-sprite">${buildPokemonSpriteMarkup(poke, poke.name)}</div>
        <span class="pvp-lineup-name">${escapeHtml(poke.name || "Pokémon")}</span>
        <span class="pvp-lineup-lvl">Nv.${poke.level || 20}</span>
      </div>
    `;
  }).join("");

  const renderMatchCard = (m) => {
    const isMyMatch = myUsername === m.p1 || myUsername === m.p2;
    const isCurrentSeq = !isSequential || tournament.current_match_id === m.match_id;
    const isCompleted = m.status === "completed";
    const isLive = m.status === "team_preview" || m.status === "in_progress";
    const canEnter = isMyMatch && !isCompleted && isCurrentSeq && m.both_locked;
    const canSpectate = !isMyMatch && isLive && isCurrentSeq;

    let statusBadge = `<span class="badge badge-muted">⏳ Esperando equipos</span>`;
    if (isCompleted) {
      statusBadge = `<span class="badge badge-success">🏆 Ganó ${escapeHtml(m.winner)} (+3 pts)</span>`;
    } else if (m.status === "in_progress") {
      statusBadge = `<span class="badge badge-warning">⚔️ En Combate · Turno ${m.turn || 1}</span>`;
    } else if (m.status === "team_preview") {
      statusBadge = `<span class="badge badge-info">👀 Eligiendo Líder</span>`;
    } else if (!isCurrentSeq) {
      statusBadge = `<span class="badge badge-muted">🕒 En cola (Por orden)</span>`;
    } else if (m.both_locked) {
      statusBadge = `<span class="badge badge-primary">🟢 Listo para iniciar</span>`;
    }

    const p1Locked = lockedPlayers.includes(m.p1);
    const p2Locked = lockedPlayers.includes(m.p2);

    return `
      <div class="pvp-match-card ${isMyMatch ? "is-my-match" : ""} ${isCompleted ? "is-completed" : ""} ${isSequential && isCurrentSeq && !isCompleted ? "is-featured-match" : ""}">
        <div class="pvp-match-top">
          <span class="pvp-match-round">Ronda ${m.round || 1}</span>
          ${statusBadge}
        </div>
        <div class="pvp-match-versus">
          <span class="pvp-player-pill ${m.winner === m.p1 ? "is-winner" : ""}">
            ${p1Locked ? "✅" : "⏳"} ${escapeHtml(m.p1)}
          </span>
          <span class="pvp-vs-sep">VS</span>
          <span class="pvp-player-pill ${m.winner === m.p2 ? "is-winner" : ""}">
            ${p2Locked ? "✅" : "⏳"} ${escapeHtml(m.p2)}
          </span>
        </div>
        <div class="pvp-match-actions">
          ${canEnter ? `
            <button type="button" class="btn btn-primary btn-small btn-pvp-enter-match" data-match-id="${escapeHtml(m.match_id)}">
              ${isLive ? "⚔️ Volver al Combate" : "⚔️ Entrar a Combatir"}
            </button>
          ` : ""}
          ${canSpectate ? `
            <button type="button" class="btn btn-secondary btn-small btn-pvp-spectate-match" data-match-id="${escapeHtml(m.match_id)}">
              👁️ Espectar en Vivo${m.spectator_count > 0 ? ` (${m.spectator_count})` : ""}
            </button>
          ` : ""}
        </div>
      </div>
    `;
  };

  const pendingMatches = matches.filter((m) => m.status !== "completed");

  return `
    <div class="card export-card pvp-tournament-card">
      <div class="pvp-tournament-header">
        <div>
          <h2>⚔️ ${escapeHtml(data.stage_name)}</h2>
          <span class="badge badge-info">${isSequential ? "🎭 Por orden" : "⚡ Paralelo"}</span>
        </div>
        <div class="pvp-ready-counter">
          <span class="badge ${lockedPlayers.length >= players.length ? "badge-success" : "badge-info"}">
            Listos: ${lockedPlayers.length} / ${players.length}
          </span>
        </div>
      </div>

      <section class="pvp-lineup-section">
        <div class="pvp-lineup-header">
          <h3>${isMyTeamLocked ? "✅ Equipo Confirmado" : "🥊 Tu Equipo (máx. 6)"}</h3>
        </div>
        <div class="pvp-lineup-grid">${teamPreviewSlots}</div>
        ${!isMyTeamLocked ? `
          <div class="btn-group" style="margin-top: 12px; display: flex; flex-wrap: wrap; gap: 8px;">
            <button type="button" id="btn-open-pvp-team-builder" class="btn btn-secondary" ${allPokemon.length === 0 ? "disabled" : ""}>
              🧩 Editar Equipo
            </button>
            <button type="button" id="btn-lock-pvp-team" class="btn btn-primary" ${draftIndices.length < requiredCount || requiredCount === 0 ? "disabled" : ""}>
              🔒 Confirmar Equipo
            </button>
          </div>
        ` : `
          <p class="pvp-locked-note">Elegirás tu líder antes de cada duelo.</p>
        `}
      </section>

      ${false && !isMyTeamLocked ? `
        <details class="pve-practice-details" style="margin-top: 14px;">
          <summary style="cursor: pointer; font-weight: 700; color: var(--text-main);">🤖 Practicar vs IA</summary>
          <div class="pve-challenge-box" style="margin-top: 10px; padding: 12px; background: var(--bg-deep); border: 1px solid var(--border-dim); display: flex; flex-direction: column; gap: 8px;">
            <div style="display: flex; gap: 8px; flex-wrap: wrap;">
              <select id="select-pve-preset" style="flex: 1; min-width: 170px; padding: 8px 10px; background: var(--bg-input); color: var(--text-main); border: 1px solid var(--border-bright); font-size: 0.85rem;">
                <option value="brock-rock">Brock · Roca (Fácil)</option>
                <option value="cynthia-sinnoh">Cynthia · Balanceado (Difícil)</option>
                <option value="red-kanto">Red · Kanto (Difícil)</option>
              </select>
              <button type="button" id="btn-launch-pve" class="btn btn-warning" style="font-weight: 800; padding: 8px 16px; font-size: 0.9rem;">
                ⚔️ Probar vs IA
              </button>
            </div>
          </div>
        </details>
      ` : ""}

      <section class="pvp-matches-section" style="margin-top: 18px;">
        <div class="pvp-matches-header">
          <h3>🏟️ Cruces</h3>
          ${allMatchesCompleted ? `<span class="badge badge-success">✅ Completados</span>` : ""}
        </div>
        <div class="pvp-matches-grid">
          ${matches.length > 0 ? matches.map(renderMatchCard).join("") : `<p class="text-muted">Se requieren al menos 2 jugadores para generar cruces.</p>`}
        </div>
      </section>

      ${isHost ? `
        <div class="admin-match-box" style="margin-top: 18px;">
          <div style="margin-top: 12px; display: flex; flex-wrap: wrap; gap: 10px; align-items: center;">
            <button type="button" id="btn-finalize-event" class="btn ${allMatchesCompleted ? "btn-success" : "btn-primary"}">
              ${isFinalStage ? "🏁 Finalizar torneo" : "⏭️ Avanzar de Fase"}
            </button>
            ${!allMatchesCompleted && matches.length > 0 ? `<span class="text-muted" style="font-size: 0.8rem;">${pendingMatches.length} pendiente(s)</span>` : ""}
          </div>

          ${pendingMatches.length > 0 ? `
            <details style="margin-top: 12px;">
              <summary style="cursor: pointer; font-weight: 700; color: #cbd5e1;">⚖️ Adjudicar cruce (Admin)</summary>
              <div style="margin-top: 10px; display: flex; flex-wrap: wrap; gap: 8px; align-items: center;">
                <select id="admin-pvp-resolve-match" style="padding: 6px 10px; background: var(--bg-input); color: var(--text-main); border: 1px solid var(--border-bright);">
                  ${pendingMatches.map((m) => `<option value="${escapeHtml(m.match_id)}" data-p1="${escapeHtml(m.p1)}" data-p2="${escapeHtml(m.p2)}">${escapeHtml(m.p1)} vs ${escapeHtml(m.p2)} (${escapeHtml(m.status)})</option>`).join("")}
                </select>
                <select id="admin-pvp-resolve-winner" style="padding: 6px 10px; background: var(--bg-input); color: var(--text-main); border: 1px solid var(--border-bright);">
                  <option value="${escapeHtml(pendingMatches[0].p1)}">Gana ${escapeHtml(pendingMatches[0].p1)} (+3 pts)</option>
                  <option value="${escapeHtml(pendingMatches[0].p2)}">Gana ${escapeHtml(pendingMatches[0].p2)} (+3 pts)</option>
                </select>
                <button type="button" id="btn-admin-resolve-pvp-match" class="btn btn-secondary btn-small">Adjudicar Victoria</button>
              </div>
            </details>
          ` : ""}
        </div>
      ` : ""}

      <div class="standings-card" style="margin-top: 18px;">
        <h3>Clasificación acumulada</h3>
        <table class="standings-table">
          <thead><tr><th>Posición</th><th>Jugador</th><th>Puntos</th></tr></thead>
          <tbody>${standings.map((s, idx) => `
            <tr><td>#${idx + 1}</td><td><strong>${escapeHtml(s.username)}</strong></td><td>${s.points} pts</td></tr>
          `).join("")}</tbody>
        </table>
      </div>
    </div>
  `;
}

export function renderAdminAndStandingsView(data, sessionClient, isHost) {
  const standings = data.standings || [];
  const winner = standings[0];
  const coWinners = winner ? standings.filter((standing) => standing.points === winner.points) : [];
  const removedPokemon = data.removed_pokemon || [];
  const trophyPokemon = data.my_data?.pokemon || [];
  const selectedIndices = data.trophy_selection?.pokemon_indices || [];
  const canChooseTrophy = data.event_finished && data.is_trophy_winner;
  const selectedCount = selectedIndices.length;

  return `
    <div class="card standings-card">
      <h2>🏆 ${data.stage_name}</h2>
      <hr />

      ${data.event_finished && winner ? `
        <div class="secret-choice-modal">
          <h2>🏆 Evento finalizado</h2>
          <p>${coWinners.length > 1 ? "Los ganadores son" : "El ganador es"} <strong>${coWinners.map((standing) => escapeHtml(standing.username)).join(", ")}</strong> con <strong>${winner.points} pts</strong>.</p>
        </div>
      ` : ""}

      ${canChooseTrophy ? `
        <section class="trophy-selection-panel">
          <h3>🏅 Elige 6 Pokémon para tu trofeo</h3>
          <p>Seleccionados: <strong id="trophy-selection-count">${selectedCount}</strong>/6</p>
          ${trophyPokemon.length < 6 ? `<p class="error-message">Necesitas al menos 6 Pokémon.</p>` : `
            <div class="trophy-pokemon-grid">
              ${trophyPokemon.map((pokemon, index) => `
                <label class="trophy-pokemon-option">
                  <input type="checkbox" class="trophy-pokemon-checkbox" value="${index}" ${selectedIndices.includes(index) ? "checked" : ""}>
                  ${pokemon.image_url ? `<img src="${escapeHtml(pokemon.image_url)}" alt="" loading="lazy">` : ""}
                  <span>${escapeHtml(pokemon.name || "Pokémon")}</span>
                </label>
              `).join("")}
            </div>
            <button id="btn-save-trophy-selection" class="btn-primary" ${selectedCount !== 6 ? "disabled" : ""}>Guardar</button>
            ${data.trophy_selection ? `<p class="success-message">✓ Guardado</p>` : ""}
          `}
          <p>${(data.trophy_winner_statuses || []).filter((winnerStatus) => winnerStatus.username !== sessionClient.currentUsername).map((winnerStatus) => `${escapeHtml(winnerStatus.username)}: ${winnerStatus.selected ? "listo" : "esperando"}`).join(" · ")}</p>
        </section>
      ` : ""}

      ${data.event_finished && removedPokemon.length ? `
        <details class="secret-choice-modal">
          <summary><strong>Pokémon no encontrados en PokeAPI (${removedPokemon.length})</strong></summary>
          <ul>
            ${removedPokemon.map((entry) => `
              <li>
                <strong>${escapeHtml(entry.pokemon_name || "Desconocido")}</strong>
                ${entry.api_name && entry.api_name !== entry.pokemon_name ? `(${escapeHtml(entry.api_name)})` : ""}
                — Año ${escapeHtml(entry.year)}, ${escapeHtml(entry.pool || "")}
              </li>
            `).join("")}
          </ul>
        </details>
      ` : ""}

      <table class="standings-table">
        <thead>
          <tr>
            <th>Posición</th>
            <th>Jugador</th>
            <th>Puntos</th>
          </tr>
        </thead>
        <tbody>
          ${standings.map((s, idx) => `
            <tr>
              <td>#${idx + 1}</td>
              <td><strong>${s.username}</strong></td>
              <td>${s.points} pts</td>
            </tr>
          `).join("")}
        </tbody>
      </table>

    </div>
  `;
}

export function renderMyPokemonInventory(data, sessionClient, isHost, activeBoxId = null, pokemonCardColors = {}, pokemonMoveUiStates = {}, selectedPokemonIndex = null) {
  const myData = data.my_data || {};
  const pokemonList = myData.pokemon || [];
  const bagItems = normalizeItemMap(myData.items || {});
  const bagEntries = Object.entries(bagItems);
  const currentUsername = sessionClient.currentUsername;
  const tradeSession = data.trade_session;
  const preparationStage = [4, 8, 12, 13].includes(Number(data.stage || 0));
  const fusionStage = [4, 8, 12].includes(Number(data.stage || 0));
  const auctionOrEventStage = [2, 3, 6, 7, 10, 11].includes(Number(data.stage || 0));
  const tradeTargets = Object.keys(data.all_players || {}).filter((username) => username !== currentUsername);
  const levelCap = data.current_year === 1 ? 20 : (data.current_year === 2 ? 40 : 100);
  const shopVisible = preparationStage || auctionOrEventStage;
  const pokemonBoxes = Array.isArray(myData.pokemon_boxes) && myData.pokemon_boxes.length
    ? myData.pokemon_boxes
    : [{ id: "box-1", name: "Caja 1" }];
  const activeBox = pokemonBoxes.find((box) => box.id === activeBoxId) || pokemonBoxes[0];
  const activeBoxPokemon = pokemonList
    .map((poke, pokeIdx) => ({ poke, pokeIdx }))
    .filter(({ poke }) => (poke.box_id || pokemonBoxes[0].id) === activeBox.id);
  const activeBoxSlotCount = Math.max(30, activeBoxPokemon.length);
  const visibleSelectedPokemonIndex = activeBoxPokemon.some(({ pokeIdx }) => pokeIdx === selectedPokemonIndex)
    ? selectedPokemonIndex
    : (activeBoxPokemon[0]?.pokeIdx ?? null);
  const boxCounts = pokemonBoxes.map((box) => ({
    ...box,
    count: pokemonList.filter((poke) => (poke.box_id || pokemonBoxes[0].id) === box.id).length,
  }));
  const shopCatalogByYear = {
    1: [
      { name: "DNA Splicers", price: 50000, description: "Fusiona dos Pokémon durante la preparación de Showdown." },
      { name: "Caja Misteriosa I", price: 100000, isBox: true, description: "Oran Berry 75%, MT Earthquake 5%, MT Flamethrower 5%, MT Shadow Ball 5%, Cápsula Hab. 5%, Porygon + Objeto Mejora 3%, Pokémon Shiny 1%, $500K 1%" },
      { name: "Regalo del Primo jeque", price: 250000, isBox: true, description: "Galvantula 25%, Scolipede 25%, Sawk 25%, Gardevoir 25% (con Naturaleza y Habilidad aleatorias)" },
      { name: "Ruleta Inicial", price: 40000, isRoulette: true, description: "Gana un objeto inicial variado aleatorio (Muscle Band, Wise Glasses, Expert Belt, Air Balloon, Scope Lens, Wide Lens, Lum Berry o Sitrus Berry)." },
      { name: "Eviolite", price: 100000 },
      { name: "Sitrus Berry", price: 50000 },
      { name: "MT Fire Punch", price: 30000 },
      { name: "MT Thunder Punch", price: 30000 },
      { name: "MT Ice Punch", price: 30000 },
      { name: "Capsula Habilidad", price: 150000 },
      { name: "Silk Scarf", price: 50000 },
      { name: "Water Stone", price: 100000 },
      { name: "Fire Stone", price: 100000 },
      { name: "Leaf Stone", price: 100000 },
    ],
    2: [
      { name: "DNA Splicers", price: 50000, description: "Fusiona dos Pokémon durante la preparación de Showdown." },
      { name: "Ruleta de Utilidad", price: 60000, isRoulette: true, description: "Gana un objeto táctico competitivo aleatorio (Heavy-Duty Boots, Rocky Helmet, Eviolite, Focus Sash, Assault Vest, Flame Orb, Black Sludge o Weakness Policy)." },
      { name: "Ruleta MT Táctica", price: 50000, isRoulette: true, description: "Gana una MT táctica aleatoria (Will-O-Wisp, Thunder Wave, Stealth Rock, Volt Switch, Scald, Calm Mind, Swords Dance, Dragon Dance, Roost o Substitute)." },
      { name: "Ruleta Mentas", price: 30000, isRoulette: true, description: "Gana una de las 25 Mentas de naturaleza, todas con la misma probabilidad." },
      { name: "Capsula Habilidad", price: 150000 },
      { name: "Cambia Formas", price: 75000 },
      { name: "Flame Orb", price: 50000 },
      { name: "Sitrus Berry", price: 50000 },
      { name: "MT Toxic", price: 100000 },
      { name: "MT Protect", price: 20000 },
    ],
    3: [
      { name: "DNA Splicers", price: 50000, description: "Fusiona dos Pokémon durante la preparación de Showdown." },
      { name: "Life Orb", price: 100000 },
      { name: "Assault Vest", price: 100000 },
      { name: "Focus Sash", price: 100000 },
      { name: "Capsula Habilidad", price: 150000 },
      { name: "Ruleta Mentas", price: 30000, isRoulette: true, description: "Gana una de las 25 Mentas de naturaleza, todas con la misma probabilidad." },
      { name: "Leftovers", price: 200000 },
      { name: "Ruleta Choice", price: 150000, isRoulette: true, description: "Gana una Choice Scarf, Choice Band o Choice Specs, todas con la misma probabilidad." },
      { name: "Ruleta MT OP", price: 100000, isRoulette: true, description: "Gana una MT competitiva aleatoria, todas con la misma probabilidad." },
      { name: "OmniPiedra", price: 100000 },
    ],
  };
  const currentYear = Number(data.current_year || 1);
  const claimedFreeYears = (myData.free_dna_splicers_claimed_years || []).map(Number);
  const isFreeDnaAvailable = !claimedFreeYears.includes(currentYear);
  const serverShopPrices = data.my_shop_prices || {};
  const currentShopItems = (shopCatalogByYear[currentYear] || shopCatalogByYear[1]).map((item) => {
    const customPrice = Object.prototype.hasOwnProperty.call(serverShopPrices, item.name)
      ? Number(serverShopPrices[item.name])
      : null;
    if (item.name === "DNA Splicers") {
      const effectivePrice = customPrice !== null ? customPrice : (isFreeDnaAvailable ? 0 : 50000);
      return {
        ...item,
        price: effectivePrice,
        isFree: effectivePrice === 0,
        description: effectivePrice === 0
          ? "¡1 gratis por año! Fusiona dos Pokémon durante la preparación de Showdown."
          : (effectivePrice < 50000 ? "💋 Descuento de Lujuria (-50%) aplicado." : item.description),
      };
    }
    if (customPrice !== null) {
      return {
        ...item,
        price: customPrice,
        isFree: customPrice === 0,
      };
    }
    return item;
  });
  const isPriorityShopItem = (item) => Boolean(
    item.isBox ||
    item.isRoulette ||
    item.name.startsWith("Caja Misteriosa") ||
    item.name.startsWith("Regalo del Primo")
  );
  const orderedShopItems = [
    ...currentShopItems.filter(isPriorityShopItem),
    ...currentShopItems.filter((item) => !isPriorityShopItem(item)),
  ];
  const shopTitle = currentYear === 1 ? "Tienda Año 1" : currentYear === 2 ? "Tienda Año 2" : "Tienda Año 3";

  return `
    <div class="card inventory-card">
      ${preparationStage && (!tradeSession || ['completed', 'cancelled'].includes(tradeSession.status)) && bagItems["Cable Link"] && tradeTargets.length && pokemonList.length ? `
        <div class="trade-panel">
          <h4>🔗 Intercambio con Cable Link</h4>
          <select id="trade-target-player">
            ${tradeTargets.map((username) => `<option value="${username}">${username}</option>`).join("")}
          </select>
          <select id="trade-own-pokemon">
            ${pokemonList.map((poke, idx) => `<option value="${idx}">${poke.name || `Pokémon ${idx + 1}`}</option>`).join("")}
          </select>
          <button class="btn btn-small btn-primary" id="btn-start-trade">Usar Cable Link</button>
        </div>
      ` : ""}
      ${tradeSession && tradeSession.status !== 'completed' && tradeSession.status !== 'cancelled' && (tradeSession.initiator === currentUsername || tradeSession.target === currentUsername) ? `
        <div class="trade-panel">
          <h4>🔗 Intercambio: ${tradeSession.initiator} ↔ ${tradeSession.target}</h4>
          ${tradeSession.target_pokemon ? `
            <p><strong>${tradeSession.initiator_pokemon.name}</strong> ↔ <strong>${tradeSession.target_pokemon.name}</strong></p>
            <button class="btn btn-small btn-primary" id="btn-confirm-trade">Confirmar intercambio</button>
            ${tradeSession.initiator === currentUsername ? '<button class="btn btn-small btn-danger" id="btn-cancel-trade">Cancelar intercambio</button>' : ''}
            <p>${Object.keys(tradeSession.confirms || {}).length}/2 confirmaciones</p>
          ` : tradeSession.target === currentUsername ? `
            <p>Elige uno de tus Pokémon para ofrecerlo:</p>
            <select id="trade-target-pokemon">
              ${(pokemonList || []).map((poke, idx) => `<option value="${idx}">${poke.name || `Pokémon ${idx + 1}`}</option>`).join("")}
            </select>
            <button class="btn btn-small btn-primary" id="btn-select-trade-pokemon">Elegir Pokémon</button>
          ` : `
            <p>Esperando a que el otro jugador elija su Pokémon.</p>
            ${tradeSession.initiator === currentUsername ? '<button class="btn btn-small btn-danger" id="btn-cancel-trade">Cancelar solicitud</button>' : ''}
          `}
        </div>
      ` : ""}
      ${tradeSession && tradeSession.status === 'completed' && (tradeSession.initiator === currentUsername || tradeSession.target === currentUsername) ? `
        <div class="trade-panel">
          <span><strong>Intercambio realizado.</strong> Los dos Pokémon han cambiado de entrenador.</span>
          ${tradeSession.initiator === currentUsername ? '<button class="btn btn-small btn-secondary" id="btn-cancel-trade" style="margin-left: 8px;">Cerrar</button>' : ''}
        </div>
      ` : ""}
      <div class="pokemon-box-navigation">
        <span class="pokemon-boxes-label">Cajas:</span>
        <div class="pokemon-boxes" role="tablist" aria-label="Cajas de Pokémon">
          ${boxCounts.map((box, boxIndex) => {
            const boxNumber = String(box.name).match(/\d+/)?.[0] || String(boxIndex + 1);
            return `
              <button type="button" class="pokemon-box-tab ${box.id === activeBox.id ? 'is-active' : ''}" data-pokemon-box-id="${box.id}" role="tab" aria-label="Caja ${boxNumber}, ${box.count} Pokémon" title="Caja ${boxNumber}" aria-selected="${box.id === activeBox.id}">
                ${boxNumber}
              </button>
            `;
          }).join("")}
          <button type="button" class="btn btn-small btn-secondary btn-create-pokemon-box" aria-label="Crear caja" title="Crear caja">＋</button>
        </div>
      </div>
      <div class="pokemon-box-layout">
        <div class="pokemon-box-frame">
          <div class="pokemon-box-frame-header"><span>${activeBox.name}</span><span>${activeBoxPokemon.length} Pokémon</span></div>
          <div class="inventory-grid" role="grid" aria-label="Pokémon en ${activeBox.name}">
            ${Array.from({ length: activeBoxSlotCount }, (_, slotPosition) => {
              const entry = activeBoxPokemon[slotPosition];
              if (!entry) return `<div class="pokemon-box-slot is-empty" data-slot-position="${slotPosition}" aria-label="Espacio vacío"></div>`;
              const { poke, pokeIdx } = entry;
              const slotColorKey = poke.uid
                ? String(poke.uid)
                : `${poke.name || "poke"}:${poke.nature || ""}:${poke.ability || ""}:${poke.acquisition_year || ""}`;
              const slotColorId = POKEMON_CARD_COLORS[pokemonCardColors[slotColorKey]]
                ? pokemonCardColors[slotColorKey]
                : "green";
              const slotColor = POKEMON_CARD_COLORS[slotColorId];
              return `
                <button type="button" class="pokemon-box-slot${pokeIdx === visibleSelectedPokemonIndex ? " is-selected" : ""}${poke.is_shiny ? " is-shiny" : ""}" data-poke-idx="${pokeIdx}" data-slot-position="${slotPosition}" aria-label="${poke.name || `Pokémon ${pokeIdx + 1}`}" title="${poke.name || `Pokémon ${pokeIdx + 1}`} — toca para ver datos; mantén pulsado y arrastra para mover" style="--pokemon-accent: ${slotColor.hex}; --pokemon-accent-rgb: ${slotColor.rgb}">
                  ${buildPokemonSpriteMarkup(poke)}
                  ${poke.is_shiny ? '<span class="pokemon-box-shiny" aria-label="Shiny">✦</span>' : ""}
                </button>
              `;
            }).join("")}
          </div>
        </div>
        <aside class="pokemon-info-panel" aria-label="Información del Pokémon seleccionado">
          ${activeBoxPokemon.length ? "" : '<p class="text-muted">Caja vacía.</p>'}
        <div class="pokemon-info-cards" aria-live="polite">
        ${pokemonList.length ? pokemonList.map((poke, pokeIdx) => {
          if ((poke.box_id || pokemonBoxes[0].id) !== activeBox.id) return "";
          const isMega = isMegaPokemon(poke);
          const levelUpMoves = (poke.level_up_moves || []).filter((m) => m.level <= levelCap);
          const selectedMoves = poke.selected_moves || [];
          const moveUiState = pokemonMoveUiStates[pokeIdx]?.name === poke.name
            ? pokemonMoveUiStates[pokeIdx]
            : null;
          const displayedMoves = moveUiState?.selectedMoves || selectedMoves;
          const movesPanelMode = moveUiState?.mode || "closed";
          const itemName = poke.item || poke.held_item || 'Sin ítem';
          const abilityName = poke.ability || 'Desconocida';
          const natureName = formatNature(poke.nature);
          const pokemonColorKey = poke.uid
            ? String(poke.uid)
            : `${poke.name || "poke"}:${poke.nature || ""}:${poke.ability || ""}:${poke.acquisition_year || ""}`;
          const pokemonCardColorId = POKEMON_CARD_COLORS[pokemonCardColors[pokemonColorKey]]
            ? pokemonCardColors[pokemonColorKey]
            : "green";
          const pokemonCardColor = POKEMON_CARD_COLORS[pokemonCardColorId];
          const pokemonColorOptions = Object.entries(POKEMON_CARD_COLORS).map(([colorId, color]) => `
            <button
              type="button"
              class="pokemon-color-option${pokemonCardColorId === colorId ? " is-selected" : ""}"
              data-poke-idx="${pokeIdx}"
              data-color-id="${colorId}"
              aria-label="Color ${color.label}"
              title="${color.label}"
              style="--color-swatch: ${color.hex}"
            ></button>
          `).join("");
          const normalizeWikidexName = (name) => encodeURI(String(name).trim().replace(/\s+/g, "_").replace(/[()]/g, ""));
          const abilityInfo = abilityName !== 'Desconocida' ? getAbilityTextEs(abilityName) : null;
          const abilityHtml = abilityInfo
            ? `<a href="https://www.wikidex.net/wiki/${normalizeWikidexName(abilityInfo.es)}" target="_blank" rel="noopener noreferrer" class="badge-link" title="${escapeHtml(abilityInfo.desc)}">${escapeHtml(abilityInfo.es)}</a>`
            : abilityName;
          const abilityDescHtml = abilityInfo?.desc
            ? `<div class="ability-desc-box" style="font-size:0.74rem;color:var(--text-muted);margin-top:4px;line-height:1.3;">${escapeHtml(abilityInfo.desc)}</div>`
            : "";
          const itemInfo = itemName && itemName !== 'Sin ítem' && itemName !== 'Sin item' ? getItemTextEs(itemName) : null;
          const itemHtml = itemInfo
            ? `<a href="https://www.wikidex.net/wiki/${normalizeWikidexName(itemInfo.es)}" target="_blank" rel="noopener noreferrer" class="badge-link" title="${escapeHtml(itemInfo.desc)}">${escapeHtml(itemInfo.es)}</a>`
            : itemName;
          const evolutionOptions = isMega ? [] : (Array.isArray(poke.evolution_options) && poke.evolution_options.length > 0
            ? poke.evolution_options
            : (poke.evolution_target ? [{ target: poke.evolution_target, item: poke.evolution_item, level: poke.next_evolution_level, trade: poke.evolution_trade, friendship: poke.evolution_friendship }] : []));
          const hasOmniPiedra = (bagItems["OmniPiedra"] || 0) > 0;

          const validEvolutionOptions = evolutionOptions.filter((opt) => {
            const optItem = opt.item || '';
            const hasOptItem = optItem && (
              (bagItems[optItem] || 0) > 0 ||
              (optItem.replace(/\s+/g, "-") && (bagItems[optItem.replace(/\s+/g, "-")] || 0) > 0) ||
              (optItem.replace(/-/g, " ") && (bagItems[optItem.replace(/-/g, " ")] || 0) > 0) ||
              (optItem.toLowerCase().includes("grade") && ((bagItems["Up-Grade"] || 0) > 0 || (bagItems["Up Grade"] || 0) > 0 || (bagItems["Mejora"] || 0) > 0))
            );
            const currentYear = Number(data.current_year || 1);
            const currentLevel = Number(poke.level || (currentYear === 1 ? 20 : (currentYear === 2 ? 40 : 100)));

            if (optItem && !hasOptItem && !hasOmniPiedra) return false;
            if (opt.trade && !optItem && !poke.received_by_trade) return false;
            if (opt.friendship && currentYear < 2) return false;
            if (currentYear === 1 && !optItem) return false;

            const optLevel = Number(opt.level ?? 0);
            if (optLevel > 0 && currentLevel < optLevel) return false;

            return true;
          });

          const canEvolve = validEvolutionOptions.length > 0;
          let evolutionHtml = '';
          if (canEvolve) {
            if (validEvolutionOptions.length > 1) {
              evolutionHtml = `
                <div class="evolution-menu-container" style="position: relative; display: inline-block;">
                  <button type="button" class="btn btn-small btn-primary btn-toggle-evolution-menu" data-poke-idx="${pokeIdx}">
                    ✨ Evolucionar (${validEvolutionOptions.length}) ▾
                  </button>
                  <div class="evolution-menu hidden" id="evo-menu-${pokeIdx}" style="position: absolute; bottom: 100%; left: 0; z-index: 100; background: var(--bg-surface-card); border: 1px solid var(--border-bright); padding: 6px; min-width: 170px;">
                    <div style="font-size: 0.72rem; color: #9ca3af; margin-bottom: 6px; font-weight: bold; text-transform: uppercase;">Elegir evolución:</div>
                    ${validEvolutionOptions.map((opt) => {
                      const optItem = opt.item || '';
                      const itemSprite = optItem ? `<img src="${buildItemSpriteUrl(optItem)}" alt="${optItem}" style="width:16px;height:16px;margin-right:4px;vertical-align:middle;" />` : '';
                      const reqText = optItem ? ` (${optItem} o OmniPiedra)` : '';
                      return `
                        <button type="button" class="btn btn-small btn-secondary btn-evolve-target-option" data-poke-idx="${pokeIdx}" data-target-name="${opt.target}" style="width:100%; text-align:left; margin-bottom:4px; display:flex; align-items:center; justify-content:flex-start; font-size:0.8rem;">
                          ${itemSprite} <span>${opt.target}${reqText}</span>
                        </button>
                      `;
                    }).join("")}
                  </div>
                </div>
              `;
            } else {
              const singleOpt = validEvolutionOptions[0];
              const singleItem = singleOpt.item || '';
              const singleButtonContent = singleItem
                ? `<img src="${buildItemSpriteUrl(singleItem)}" alt="${singleItem}" /> Evolucionar (${singleOpt.target})`
                : `✨ Evolucionar (${singleOpt.target})`;
              evolutionHtml = `<button type="button" class="btn btn-small btn-primary btn-evolve-pokemon" data-poke-idx="${pokeIdx}" data-target-name="${singleOpt.target}" title="Evolucionar a ${singleOpt.target}">${singleButtonContent}</button>`;
            }
          }

          return `
            <div
              class="poke-inventory-item pokemon-info-card"
              data-poke-idx="${pokeIdx}"
              data-pokemon-color-key="${escapeHtml(pokemonColorKey)}"
              data-color-id="${pokemonCardColorId}"
              ${pokeIdx === visibleSelectedPokemonIndex ? "" : "hidden"}
              style="--pokemon-accent: ${pokemonCardColor.hex}; --pokemon-accent-rgb: ${pokemonCardColor.rgb}"
            >
              <div class="poke-inventory-summary">
                <span class="poke-inventory-name">${poke.name || `Pokémon ${pokeIdx + 1}`}</span>
              </div>
              <div class="poke-inventory-details">
                ${pokemonBoxes.length > 1 ? `
                  <label class="pokemon-box-move">
                    Caja:
                    <select class="pokemon-box-select" data-poke-idx="${pokeIdx}" aria-label="Mover ${poke.name || 'Pokémon'} a otra caja">
                      ${pokemonBoxes.map((box) => `<option value="${box.id}" ${(poke.box_id || pokemonBoxes[0].id) === box.id ? "selected" : ""}>${box.name}</option>`).join("")}
                    </select>
                  </label>
                ` : ""}
              <div class="poke-inv-header">
                ${poke.image_url && poke.name
                  ? `<a href="${buildWikidexUrl(poke)}" target="_blank" rel="noopener noreferrer"><img src="${poke.image_url}" class="poke-thumb" alt="${poke.name}" /></a>`
                  : (poke.image_url ? `<img src="${poke.image_url}" class="poke-thumb" />` : '')}
                <div>
                  <div class="pokemon-level-color-row">
                    <span class="badge poke-inv-level">Nv. ${poke.level || levelCap}</span>
                    <div class="pokemon-color-picker">
                      <button
                        type="button"
                        class="pokemon-color-toggle"
                        data-poke-idx="${pokeIdx}"
                        aria-label="Cambiar color de ${poke.name || `Pokémon ${pokeIdx + 1}`}"
                        aria-expanded="false"
                        title="Cambiar color"
                      ></button>
                      <div class="pokemon-color-options hidden" role="group" aria-label="Colores para ${poke.name || `Pokémon ${pokeIdx + 1}`}">
                        ${pokemonColorOptions}
                      </div>
                    </div>
                  </div>
                  ${poke.is_shiny ? '<span class="badge badge-shiny">✨ SHINY</span>' : ''}
                  <span class="badge badge-green">Habilidad: ${abilityHtml}</span>
                  <span class="badge">Naturaleza: ${natureName}</span>
                  ${abilityDescHtml}
                </div>
              </div>

              ${isMega ? '' : `
                <div class="poke-item-line">
                  <span class="badge badge-item"><strong>Ítem:</strong> ${itemHtml}
                    ${itemName !== 'Sin ítem' && itemName !== 'Sin item'
                      ? (poke.item_locked
                          ? `<span title="Objeto pegado por Objetos Pegajosos" style="margin-left:0.3rem;">🧲</span>`
                          : (myData.sticky_items_choice_lock
                              ? `<span title="No puedes desequipar mientras Objetos Pegajosos esté disponible" style="margin-left:0.3rem;">🔒</span>`
                              : `<button type="button" class="btn-remove-item" data-poke-idx="${pokeIdx}" aria-label="Quitar ${escapeHtml(getItemTextEs(itemName).es)}" title="Quitar objeto">✕</button>`))
                      : ''}
                  </span>
                  ${bagEntries.length && !(poke.item_locked && itemName !== 'Sin ítem' && itemName !== 'Sin item') && !(myData.sticky_items_choice_lock && itemName !== 'Sin ítem' && itemName !== 'Sin item') ? `
                    <div class="item-equip-box">
                      <select class="poke-item-select" data-poke-idx="${pokeIdx}">
                        <option value="">-- Cambiar item --</option>
                        ${bagEntries.map(([itemName, qty]) => `<option value="${escapeHtml(itemName)}">${escapeHtml(getItemTextEs(itemName).es)} (x${qty})</option>`).join("")}
                      </select>
                      <button class="btn btn-small btn-primary btn-equip-item" data-poke-idx="${pokeIdx}">Cambiar</button>
                    </div>
                  ` : ""}
                </div>
              `}

              ${evolutionHtml}

              <div class="moves-selector-box" data-poke-idx="${pokeIdx}" data-mode="${movesPanelMode}">
                <div class="saved-moves-list">
                  ${displayedMoves.length
                    ? displayedMoves.map((moveName) => {
                        const mvInfo = getMoveTextEs(moveName);
                        const typeBadge = mvInfo.typeEs
                          ? `<span class="move-type-badge" style="background:${mvInfo.typeColor};">${escapeHtml(mvInfo.typeEs)}</span>`
                          : "";
                        const catBadge = mvInfo.categoryEs
                          ? `<span class="move-cat-badge" style="background:${mvInfo.categoryColor};">${escapeHtml(mvInfo.categoryEs)}</span>`
                          : "";
                        return `<span class="move-pill" title="${escapeHtml(mvInfo.desc || mvInfo.en)}">${typeBadge}${catBadge}<strong>${escapeHtml(mvInfo.es)}</strong>${mvInfo.statsLabel ? `<span class="move-stats-sub">${escapeHtml(mvInfo.statsLabel)}</span>` : ""}</span>`;
                      }).join("")
                    : '<span class="text-muted">Sin movimientos seleccionados</span>'}
                </div>
                <button type="button" class="btn btn-small btn-secondary btn-open-moves" data-poke-idx="${pokeIdx}">Movimientos</button>
                <div class="moves-editor-panel">
                  <div class="move-controls move-view-actions">
                    <button type="button" class="btn btn-small btn-secondary btn-back-moves" data-poke-idx="${pokeIdx}">Volver</button>
                    <button type="button" class="btn btn-small btn-primary btn-edit-moves" data-poke-idx="${pokeIdx}">Modificar</button>
                  </div>
                  <div class="move-controls move-edit-actions">
                    <button type="button" class="btn btn-small btn-secondary btn-back-moves" data-poke-idx="${pokeIdx}">Volver</button>
                    <button type="button" class="btn btn-small btn-primary btn-save-moves" data-poke-idx="${pokeIdx}">Guardar</button>
                  </div>
                  <div class="moves-checkboxes">
                    ${levelUpMoves.map((m) => {
                      const isSelected = displayedMoves.includes(m.name);
                      const isInitiallySelected = selectedMoves.includes(m.name);
                      const mvInfo = getMoveTextEs(m.name);
                      const moveUrl = buildWikidexUrl(mvInfo.es);
                      const typeBadge = mvInfo.typeEs
                        ? `<span class="move-type-badge" style="background:${mvInfo.typeColor};">${escapeHtml(mvInfo.typeEs)}</span>`
                        : "";
                      const catBadge = mvInfo.categoryEs
                        ? `<span class="move-cat-badge" style="background:${mvInfo.categoryColor};">${escapeHtml(mvInfo.categoryEs)}</span>`
                        : "";
                      return `
                        <a href="${moveUrl}" target="_blank" rel="noopener noreferrer" class="move-link${isSelected ? " is-selected" : ""}" data-poke-idx="${pokeIdx}" data-move-name="${escapeHtml(m.name)}" data-initially-selected="${isInitiallySelected ? "true" : "false"}" title="${escapeHtml(mvInfo.desc || m.name)}"><span class="move-link-head"><strong>${escapeHtml(mvInfo.es)}</strong>${typeBadge}${catBadge}</span>${mvInfo.statsLabel ? `<span class="move-stats-sub">${escapeHtml(mvInfo.statsLabel)}</span>` : ""}</a>
                      `;
                    }).join("")}
                  </div>
                </div>
              </div>
              ${(() => {
                const rawBoxStats = (poke && typeof poke.base_stats === "object" && poke.base_stats)
                  ? poke.base_stats
                  : (poke && typeof poke.stats === "object" && poke.stats ? poke.stats : null);
                if (!rawBoxStats) return "";
                const boxStatDefs = [
                  { label: "HP", keys: ["hp"] },
                  { label: "ATK", keys: ["attack", "atk"] },
                  { label: "DEF", keys: ["defense", "def", "def_"] },
                  { label: "SPA", keys: ["special-attack", "spa"] },
                  { label: "SPD", keys: ["special-defense", "spd"] },
                  { label: "SPE", keys: ["speed", "spe"] },
                ];
                const entries = boxStatDefs.map((def) => {
                  const v = def.keys.reduce((acc, k) => (acc !== null ? acc : (rawBoxStats[k] !== undefined ? Number(rawBoxStats[k]) : null)), null);
                  return { label: def.label, val: Number.isFinite(v) ? v : 0 };
                });
                if (!entries.some((s) => s.val > 0)) return "";
                const bst = entries.reduce((sum, s) => sum + s.val, 0);
                const barColor = (v) => (v >= 115 ? "#22c55e" : v >= 85 ? "#84cc16" : v >= 60 ? "#eab308" : "#ef4444");
                return `
                  <div class="auction-base-stats" style="margin-top:0.55rem;">
                    <div class="auction-stats-head">
                      <span>STATS BASE</span>
                      <span class="auction-bst-total">BST ${bst}</span>
                    </div>
                    <div class="auction-stats-rows">
                      ${entries.map((s) => {
                        const pct = Math.min(100, Math.round((s.val / 180) * 100));
                        return `
                          <div class="auction-stat-row">
                            <span class="auction-stat-label">${s.label}</span>
                            <span class="auction-stat-val">${s.val}</span>
                            <div class="auction-stat-track">
                              <div class="auction-stat-fill" style="width:${pct}%; background:${barColor(s.val)};"></div>
                            </div>
                          </div>
                        `;
                      }).join("")}
                    </div>
                  </div>
                `;
              })()}
              </div>
            </div>
          `;
        }).join("") : '<p class="text-muted">Aún no has conseguido ningún Pokémon en las subastas.</p>'}
        </div>
        </aside>
      </div>

      <div class="inventory-actions">
        <div class="backpack-panel">
          <button type="button" class="btn btn-secondary inventory-menu-toggle" data-menu-target="backpack-menu" aria-expanded="false">Mochila</button>
        </div>
        ${shopVisible ? `
          <div class="backpack-panel">
            <button type="button" class="btn btn-secondary inventory-menu-toggle" data-menu-target="shop-menu" aria-expanded="false">Tienda</button>
          </div>
        ` : ""}
        ${fusionStage ? `
          <div class="backpack-panel">
            <button type="button" class="btn btn-secondary inventory-menu-toggle" data-menu-target="fusion-menu" aria-expanded="false">Fusión</button>
          </div>
          <div class="backpack-panel">
            <button type="button" class="btn btn-secondary inventory-menu-toggle" data-menu-target="recycler-menu" aria-expanded="false">♻️ Reciclador</button>
          </div>
        ` : ""}
      </div>

      ${fusionStage ? `
        <div class="inventory-modal-overlay" data-modal="recycler-menu" aria-hidden="true">
          <div class="backpack-menu shop-menu" data-menu="recycler-menu">
            <div class="backpack-menu-header">
              <h4>♻️ Reciclador de Objetos (3 → 1)</h4>
              <button type="button" class="btn-close-menu" aria-label="Cerrar">✕</button>
            </div>
            <p class="text-muted" style="font-size:0.82rem;margin-bottom:0.65rem;">
              <strong>Recetas exactas (3 iguales):</strong> Mentas → Menta a elección · Tablas → Tabla a elección · MTs → MT OP · Piedras → OmniPiedra · Bayas → Sitrus Berry · Objetos de Combate → Tier S.<br/>
              <strong>Mezcla libre (3 distintos):</strong> 40% Objeto Competitivo · 25–30% MT · 20% Utilidad · 10–15% Jackpot.
            </p>
            <div id="recycler-result-box" class="hidden" style="margin-bottom:0.75rem;padding:0.6rem 0.75rem;border:1px solid var(--border-neon, #22c55e);background:rgba(34,197,94,0.1);border-radius:4px;"></div>
            <div id="recycler-slots" style="display:grid;grid-template-columns:repeat(3,1fr);gap:0.5rem;margin-bottom:0.65rem;">
              <button type="button" class="btn btn-secondary recycler-slot" data-slot-idx="0" style="min-height:46px;font-size:0.8rem;">Slot 1</button>
              <button type="button" class="btn btn-secondary recycler-slot" data-slot-idx="1" style="min-height:46px;font-size:0.8rem;">Slot 2</button>
              <button type="button" class="btn btn-secondary recycler-slot" data-slot-idx="2" style="min-height:46px;font-size:0.8rem;">Slot 3</button>
            </div>
            <div id="recycler-recipe-banner" style="font-size:0.82rem;margin-bottom:0.6rem;color:#cbd5e1;">
              Selecciona 3 objetos de tu mochila para reciclar.
            </div>
            <div id="recycler-choice-wrap" class="hidden" style="margin-bottom:0.65rem;">
              <label for="recycler-choice-select" id="recycler-choice-label" style="display:block;font-size:0.82rem;margin-bottom:0.25rem;">Elige tu recompensa:</label>
              <select id="recycler-choice-select" style="width:100%;"></select>
            </div>
            <div style="display:flex;gap:0.5rem;margin-bottom:0.75rem;">
              <button type="button" id="btn-do-recycle" class="btn btn-primary" disabled style="flex:1;">♻️ Reciclar 3 ítems</button>
              <button type="button" id="btn-clear-recycle" class="btn btn-secondary">Limpiar</button>
            </div>
            <div id="recycler-bag-list" style="max-height:240px;overflow-y:auto;display:flex;flex-direction:column;gap:0.35rem;">
              ${bagEntries.filter(([name]) => name !== "Master Ball").length
                ? bagEntries.filter(([name]) => name !== "Master Ball").map(([itemName, qty]) => {
                    const labelEs = getItemTextEs(itemName).es || itemName;
                    return `
                      <div class="shop-item-row" style="display:flex;align-items:center;justify-content:space-between;padding:0.35rem 0.5rem;gap:0.5rem;">
                        <span style="font-size:0.84rem;">${escapeHtml(labelEs)} <strong class="recycler-avail-qty" data-item-name="${escapeHtml(itemName)}">(x${qty})</strong></span>
                        <button type="button" class="btn btn-small btn-secondary btn-recycler-add" data-item-name="${escapeHtml(itemName)}" data-max-qty="${qty}">+ Añadir</button>
                      </div>
                    `;
                  }).join("")
                : '<p class="text-muted">No tienes objetos reciclables en tu mochila.</p>'}
            </div>
          </div>
        </div>
      ` : ""}

      ${fusionStage ? `
        <div class="inventory-modal-overlay" data-modal="fusion-menu" aria-hidden="true">
          <div class="backpack-menu shop-menu" data-menu="fusion-menu">
            <div class="backpack-menu-header">
              <h4>Fusión Pokémon</h4>
              <button type="button" class="btn-close-menu" aria-label="Cerrar">✕</button>
            </div>
            <p>Consume 2 Pokémon y 1 DNA Splicers. (Tienes <strong>x${bagItems["DNA Splicers"] || 0}</strong>)</p>
            <div class="fusion-diagram">
              <button type="button" class="fusion-creature-slot fusion-input-slot" data-fusion-slot="one" aria-label="Elegir primer Pokémon" ${pokemonList.length < 2 ? "disabled" : ""}>
                <span class="fusion-slot-art">＋</span>
                <span class="fusion-slot-name">Primer Pokémon</span>
              </button>
              <button type="button" class="fusion-creature-slot fusion-input-slot" data-fusion-slot="two" aria-label="Elegir segundo Pokémon" ${pokemonList.length < 2 ? "disabled" : ""}>
                <span class="fusion-slot-art">＋</span>
                <span class="fusion-slot-name">Segundo Pokémon</span>
              </button>
              <svg class="fusion-connections" viewBox="0 0 100 48" preserveAspectRatio="none" aria-hidden="true">
                <path d="M25 0 L50 48 M75 0 L50 48"></path>
              </svg>
              <div class="fusion-result">
                <div class="fusion-creature-slot fusion-result-slot" id="fusion-result-slot" aria-live="polite">
                  <span class="fusion-slot-art" id="fusion-result-art">?</span>
                  <span class="fusion-slot-name" id="fusion-result-name">Resultado</span>
                </div>
                <p class="fusion-result-message" id="fusion-result-message"></p>
              </div>
            </div>
            <select id="fusion-pokemon-one" class="fusion-state-select" aria-hidden="true" tabindex="-1">
              <option value=""></option>
              ${pokemonList.map((poke, idx) => `<option value="${idx}">${escapeHtml(poke.name || `Pokémon ${idx + 1}`)}</option>`).join("")}
            </select>
            <select id="fusion-pokemon-two" class="fusion-state-select" aria-hidden="true" tabindex="-1">
              <option value=""></option>
              ${pokemonList.map((poke, idx) => `<option value="${idx}">${escapeHtml(poke.name || `Pokémon ${idx + 1}`)}</option>`).join("")}
            </select>
            <div class="fusion-picker" id="fusion-picker" hidden>
              <div class="fusion-picker-header">
                <strong id="fusion-picker-title">Elige un Pokémon</strong>
                <button type="button" class="fusion-picker-close" id="fusion-picker-close" aria-label="Cerrar selección">✕</button>
              </div>
              <div class="fusion-pokemon-grid">
                ${pokemonList.map((poke, idx) => `
                  <button type="button" class="fusion-pokemon-option" data-pokemon-index="${idx}" aria-label="${escapeHtml(poke.name || `Pokémon ${idx + 1}`)}">
                    ${buildPokemonSpriteMarkup(poke)}
                    <span>${escapeHtml(poke.name || `Pokémon ${idx + 1}`)}</span>
                    <small>${escapeHtml((poke.types || []).join(" / "))}</small>
                  </button>
                `).join("")}
              </div>
              <p class="fusion-picker-message" id="fusion-picker-message" aria-live="polite"></p>
            </div>
            <div id="fusion-preview-results" class="fusion-preview-results" aria-live="polite"><p class="text-muted">Elige 2 Pokémon para ver probabilidades.</p></div>
            <button type="button" class="btn btn-primary btn-large" id="btn-fuse-pokemon" data-has-splicers="${Boolean(bagItems["DNA Splicers"])}" data-has-combinations="false" disabled>Fusionar</button>
            ${!bagItems["DNA Splicers"] ? (isFreeDnaAvailable ? '<p class="text-muted">Sin DNA Splicers (1 gratis en tienda).</p>' : '<p class="text-muted">Sin DNA Splicers ($50K en tienda).</p>') : pokemonList.length < 2 ? '<p class="text-muted">Necesitas al menos 2 Pokémon.</p>' : ""}
          </div>
        </div>
      ` : ""}

      <div class="inventory-modal-overlay" data-modal="backpack-menu" aria-hidden="true">
        <div class="backpack-menu" data-menu="backpack-menu">
          <div class="backpack-menu-header">
            <h4>Mochila</h4>
            <button type="button" class="btn-close-menu" aria-label="Cerrar">✕</button>
          </div>
          <div class="backpack-menu-body">
            ${bagEntries.length ? bagEntries.map(([itemName, qty]) => {
              const itEs = getItemTextEs(itemName);
              return `
              <details class="bag-item-row" data-item-name="${itemName}">
                <summary class="bag-item-summary">
                  <img src="${buildItemSpriteUrl(itemName)}" class="item-sprite" alt="" onerror="this.style.display='none'" />
                  <span class="bag-item-name" title="${escapeHtml(itEs.desc || itemName)}">
                    <span>${escapeHtml(itEs.es || getItemWikiName(itemName))}</span>
                    ${itEs.statsLabel ? `<span class="move-stats-sub">${escapeHtml(itEs.statsLabel)}</span>` : ""}
                  </span>
                  <span class="bag-item-chevron" aria-hidden="true">▾</span>
                </summary>
                <div class="bag-item-actions">
                ${itEs.desc ? `<div style="width:100%;font-size:0.74rem;color:var(--text-muted);margin-bottom:4px;">ℹ️ ${escapeHtml(itEs.desc)}</div>` : ""}
                <span class="item-qty">x${qty}</span>
                ${pokemonList.length && itemName === "Capsula Habilidad" ? `<select class="ability-capsule-pokemon-select" data-item-name="${itemName}">
                  ${pokemonList.map((poke, idx) => `<option value="${idx}">${poke.name || `Pokémon ${idx + 1}`}</option>`).join("")}
                </select>
                <select class="ability-capsule-select" data-poke-idx="0">
                  ${(pokemonList[0]?.abilities || []).filter((ability) => ability !== pokemonList[0]?.ability).map((ability) => {
                    const abEs = getAbilityTextEs(ability);
                    return `<option value="${ability}">${escapeHtml(abEs.es)}${abEs.desc ? ` — ${escapeHtml(abEs.desc)}` : ""}</option>`;
                  }).join("")}
                </select>
                <button class="btn btn-small btn-secondary btn-use-ability-capsule" data-item-name="${itemName}">Usar</button>` : pokemonList.length && itemName.endsWith(" Mint") ? (() => {
                  const mintNature = itemName.slice(0, -5);
                  const canUseMint = pokemonList.some((poke) => poke.nature !== mintNature);
                  return `
                    <select class="mint-pokemon-select" data-item-name="${itemName}">
                      ${pokemonList.map((poke, idx) => `<option value="${idx}" ${poke.nature === mintNature ? "disabled" : ""}>${poke.name || `Pokémon ${idx + 1}`} — ${formatNature(poke.nature)}${poke.nature === mintNature ? " (ya tiene esta naturaleza)" : ""}</option>`).join("")}
                    </select>
                    <button class="btn btn-small btn-secondary btn-use-mint" data-item-name="${itemName}" ${canUseMint ? "" : "disabled"}>Usar</button>
                  `;
                })() : pokemonList.length && itemName === "Cambia Formas" ? (() => {
                  const selectedPoke = pokemonList[0];
                  const formOptions = Array.isArray(selectedPoke?.regional_form_options) ? selectedPoke.regional_form_options : [];
                  return `
                    <select class="form-change-pokemon-select" data-item-name="${itemName}">
                      ${pokemonList.map((poke, idx) => `<option value="${idx}">${poke.name || `Pokémon ${idx + 1}`}</option>`).join("")}
                    </select>
                    <select class="form-change-form-select" data-poke-idx="0">
                      ${formOptions.length ? formOptions.map((option) => `<option value="${option.target_name}">${option.display_name}</option>`).join("") : `<option value="">Sin formas regionales</option>`}
                    </select>
                    <button class="btn btn-small btn-secondary btn-use-form-change" data-item-name="${itemName}">Usar</button>
                  `;
                })() : pokemonList.length && itemName.startsWith("MT ") ? (() => {
                  const moveName = getTmMoveName(itemName);
                  const classified = pokemonList.map((poke, idx) => {
                    const compat = checkTmCompatibility(poke, moveName);
                    return { poke, idx, compat };
                  });

                  classified.sort((a, b) => {
                    const score = (reason) => (reason === "can_learn" ? 0 : reason === "already_learned" ? 1 : 2);
                    const diff = score(a.compat.reason) - score(b.compat.reason);
                    if (diff !== 0) return diff;
                    return a.idx - b.idx;
                  });

                  const hasCompatible = classified.some((c) => c.compat.reason === "can_learn");
                  const firstChoice = classified[0];
                  const initialCompat = hasCompatible
                    ? firstChoice.compat
                    : { reason: "incompatible", label: "❌ Sin compatibles", badgeClass: "badge-danger" };
                  const canUseInitial = hasCompatible && firstChoice.compat.canLearn;
                  const selectStateClass = !hasCompatible
                    ? "is-incompatible"
                    : canUseInitial
                    ? "is-compatible"
                    : firstChoice?.compat?.reason === "already_learned"
                    ? "is-warning"
                    : "is-incompatible";

                  const optionsHtml = classified.map(({ poke, idx, compat }) => {
                    let tag = "❌";
                    if (compat.reason === "can_learn") tag = "✅";
                    else if (compat.reason === "already_learned") tag = "⚠️";
                    return `<option value="${idx}">${tag} ${poke.name || `Pokémon ${idx + 1}`}</option>`;
                  }).join("");

                  return `
                    <div class="tm-action-group">
                      <select class="tm-pokemon-select ${selectStateClass}" data-item-name="${itemName}">
                        ${!hasCompatible ? `<option value="" disabled selected>❌ Sin compatibles</option>` : ""}
                        ${optionsHtml}
                      </select>
                      <span class="tm-compat-status badge ${initialCompat.badgeClass}">${initialCompat.label}</span>
                      <button class="btn btn-small btn-secondary btn-use-tm" data-item-name="${itemName}" ${canUseInitial ? "" : "disabled"} title="${canUseInitial ? `Enseñar ${moveName} a ${firstChoice?.poke?.name}` : 'Selecciona un Pokémon compatible'}">Usar</button>
                    </div>
                  `;
                })() : pokemonList.length ? (() => {
                  const eligiblePokes = pokemonList
                    .map((poke, idx) => ({ poke, idx }))
                    .filter(({ poke }) => !isMegaPokemon(poke));
                  if (!eligiblePokes.length) {
                    return `<span class="text-muted" style="font-size:0.75rem; margin-left:6px;">(Sin Pokémon para equipar)</span>`;
                  }
                  return `
                    <select class="bag-item-select" data-item-name="${itemName}">
                      ${eligiblePokes.map(({ poke, idx }) => `<option value="${idx}">${poke.name || `Pokémon ${idx + 1}`}</option>`).join("")}
                    </select>
                    <button class="btn btn-small btn-secondary btn-item-give" data-item-name="${itemName}">Dar</button>
                  `;
                })() : ""}
              </div>
              </details>
            `;
            }).join("") : '<p class="text-muted">No tienes items en la mochila.</p>'}
          </div>
        </div>
      </div>

      ${shopVisible ? `
        <div class="inventory-modal-overlay" data-modal="shop-menu" aria-hidden="true">
          <div class="backpack-menu shop-menu" data-menu="shop-menu">
            <div class="backpack-menu-header">
              <h4>${shopTitle}</h4>
              <button type="button" class="btn-close-menu" aria-label="Cerrar">✕</button>
            </div>
            <p class="shop-balance">Saldo: <strong>$${formatMoneyCompact(myData.money || 0)}</strong></p>
            ${auctionOrEventStage ? '<p class="text-muted">Solo consulta — compras en fase de preparación.</p>' : ""}
            <div class="backpack-menu-body shop-items">
              ${orderedShopItems.map((shopItem) => {
                const isBox = isPriorityShopItem(shopItem);
                const shopItemEs = getItemTextEs(shopItem.name);
                const displayShopName = isBox ? shopItem.name : (shopItemEs.es || getItemWikiName(shopItem.name));
                const combinedDesc = shopItem.description || shopItemEs.desc || "";
                const tooltipAttr = combinedDesc ? `title="${escapeHtml(combinedDesc)}"` : '';
                const isFree = shopItem.price === 0;
                return `
                <div class="shop-item-row ${isBox ? 'shop-item-row--box' : ''} ${isFree ? 'shop-item-row--free' : ''}">
                  <span class="shop-item-icon" aria-hidden="true">
                    <img src="${buildItemSpriteUrl(shopItem.name)}" alt="" onerror="this.parentElement.classList.add('is-fallback'); this.remove()" />
                  </span>
                  ${isBox ? `
                    <span class="badge-link shop-box-link" ${tooltipAttr} style="display:inline-flex;align-items:center;gap:4px;">
                      <span>${escapeHtml(displayShopName)}</span>
                      <button type="button" class="btn-show-box-odds" data-box-name="${shopItem.name}" title="Ver probabilidades">
                        ℹ️
                      </button>
                    </span>
                  ` : `
                    <a href="${buildWikidexUrl(displayShopName.startsWith("MT ") ? displayShopName.slice(3) : displayShopName)}" target="_blank" rel="noopener noreferrer" class="badge-link shop-item-name" ${tooltipAttr}><span>${escapeHtml(displayShopName)}</span>${shopItemEs.statsLabel ? `<span class="move-stats-sub">${escapeHtml(shopItemEs.statsLabel)}</span>` : ""}</a>
                  `}
                  <span class="shop-item-price ${isFree ? 'shop-item-price--free' : ''}">${isFree ? 'Gratis' : `$${formatMoneyCompact(shopItem.price)}`}</span>
                  ${preparationStage ? `<button class="btn btn-small btn-primary btn-buy-item" data-item-name="${shopItem.name}">Comprar</button>` : ""}
                </div>
              `;
              }).join("")}
            </div>
          </div>
        </div>
      ` : ""}
    </div>
  `;
}

export const BOX_ODDS_DATA = {
  "Ruleta Inicial": {
    title: "Ruleta Inicial",
    price: "$40K",
    note: "Al comprarla, obtienes uno de estos 8 objetos iniciales variados con la misma probabilidad (12.5% c/u):",
    items: [
      "Muscle Band", "Wise Glasses", "Expert Belt", "Air Balloon",
      "Scope Lens", "Wide Lens", "Lum Berry", "Sitrus Berry",
    ].map((name) => ({ name, rate: "12.5%", tier: "common", image: buildItemSpriteUrl(name) })),
  },
  "Ruleta de Utilidad": {
    title: "Ruleta de Utilidad",
    price: "$60K",
    note: "Al comprarla, obtienes uno de estos 8 objetos tácticos con la misma probabilidad (12.5% c/u):",
    items: [
      "Heavy-Duty Boots", "Rocky Helmet", "Eviolite", "Focus Sash",
      "Assault Vest", "Flame Orb", "Black Sludge", "Weakness Policy",
    ].map((name) => ({ name, pct: "12.5%", img: buildItemSpriteUrl(name) })),
  },
  "Ruleta MT Táctica": {
    title: "Ruleta MT Táctica",
    price: "$50K",
    note: "Al comprarla, obtienes una de estas 10 MTs tácticas con la misma probabilidad (10% c/u):",
    items: [
      "MT Will-O-Wisp", "MT Thunder Wave", "MT Stealth Rock", "MT Volt Switch", "MT Scald",
      "MT Calm Mind", "MT Swords Dance", "MT Dragon Dance", "MT Roost", "MT Substitute",
    ].map((name) => ({ name, pct: "10%", img: buildItemSpriteUrl(name) })),
  },
  "Ruleta Mentas": {
    title: "Ruleta Mentas",
    price: "$30K",
    note: "Al comprarla, obtienes una Menta aleatoria. Las 25 Mentas tienen la misma probabilidad:",
    items: [
      "Adamant Mint", "Bashful Mint", "Bold Mint", "Brave Mint", "Calm Mint",
      "Careful Mint", "Docile Mint", "Gentle Mint", "Hardy Mint", "Hasty Mint",
      "Impish Mint", "Jolly Mint", "Lax Mint", "Lonely Mint", "Mild Mint",
      "Modest Mint", "Naive Mint", "Naughty Mint", "Quiet Mint", "Quirky Mint",
      "Rash Mint", "Relaxed Mint", "Sassy Mint", "Serious Mint", "Timid Mint",
    ].map((name) => ({ name, rate: "1/25", tier: "common", image: buildItemSpriteUrl(name) }))
  },
  "Ruleta Choice": {
    title: "Ruleta Choice",
    price: "$150K",
    note: "Al comprarla, obtienes uno de estos tres objetos Choice con la misma probabilidad:",
    items: ["Choice Scarf", "Choice Band", "Choice Specs"]
      .map((name) => ({ name, rate: "1/3", tier: "rare", image: buildItemSpriteUrl(name) }))
  },
  "Ruleta MT OP": {
    title: "Ruleta MT OP",
    price: "$100K",
    note: "Al comprarla, obtienes una MT competitiva aleatoria. Todas tienen la misma probabilidad:",
    items: [
      "MT Earthquake", "MT Ice Beam", "MT Flamethrower", "MT Thunderbolt",
      "MT Shadow Ball", "MT Stone Edge", "MT U-turn", "MT Close Combat",
      "MT Energy Ball", "MT Dark Pulse", "MT Sludge Bomb", "MT Knock Off",
    ].map((name) => ({ name, rate: "1/12", tier: "rare", image: buildItemSpriteUrl(name) }))
  },
  "Ruleta Plates": {
    title: "Ruleta Plates",
    price: "$20K",
    note: "Al comprarla, obtienes una Plate aleatoria. Todas tienen la misma probabilidad:",
    items: [
      "Fist Plate", "Sky Plate", "Flame Plate", "Splash Plate", "Zap Plate",
      "Meadow Plate", "Icicle Plate", "Toxic Plate", "Earth Plate", "Mind Plate",
      "Insect Plate", "Stone Plate", "Spooky Plate", "Draco Plate", "Dread Plate",
      "Iron Plate", "Pixie Plate",
    ].map((name) => ({ name, rate: "1/17", tier: "common", image: buildItemSpriteUrl(name) }))
  },
  "Ruleta Piedras": {
    title: "Ruleta Piedras",
    price: "$20K",
    note: "Al comprarla, obtienes una piedra evolutiva aleatoria. Todas tienen la misma probabilidad:",
    items: [
      "Fire Stone", "Water Stone", "Thunder Stone", "Leaf Stone", "Moon Stone",
      "Sun Stone", "Shiny Stone", "Dusk Stone", "Dawn Stone", "Ice Stone",
    ].map((name) => ({ name, rate: "1/10", tier: "common", image: buildItemSpriteUrl(name) }))
  },
  "Caja Misteriosa I": {
    title: "Caja Misteriosa I",
    price: "$100K",
    note: "Al comprarla, la ruleta girará y obtendrás exactamente una de las siguientes recompensas según sus probabilidades:",
    items: [
      { name: "Oran Berry (x1)", rate: "75%", tier: "common", image: "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/oran-berry.png" },
      { name: "MT Earthquake", rate: "5%", tier: "rare", image: "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/tm-normal.png" },
      { name: "MT Flamethrower", rate: "5%", tier: "rare", image: "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/tm-normal.png" },
      { name: "MT Shadow Ball", rate: "5%", tier: "rare", image: "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/tm-normal.png" },
      { name: "Cápsula Habilidad", rate: "5%", tier: "rare", image: "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/ability-capsule.png" },
      { name: "Porygon (aleatorio) + Objeto Mejora (Up-Grade)", rate: "3%", tier: "epic", image: "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/137.png" },
      { name: "$500K en efectivo", rate: "1%", tier: "legendary", image: "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/big-nugget.png" },
      { name: "Pokémon Shiny aleatorio (Pool normal)", rate: "1%", tier: "legendary", image: "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items/shiny-stone.png" },
    ]
  },
  "Regalo del Primo jeque": {
    title: "Regalo del Primo jeque",
    price: "$250K",
    note: "Al comprarla, la ruleta girará entre los 4 Pokémon del jeque (todos Nv. 20, con naturaleza y habilidad aleatorias):",
    items: [
      { name: "Galvantula", rate: "25%", tier: "rare", image: "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/596.png" },
      { name: "Scolipede", rate: "25%", tier: "rare", image: "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/545.png" },
      { name: "Sawk", rate: "25%", tier: "rare", image: "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/539.png" },
      { name: "Gardevoir", rate: "25%", tier: "rare", image: "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/282.png" },
    ]
  }
};
BOX_ODDS_DATA["Caja Misteriosa 1"] = BOX_ODDS_DATA["Caja Misteriosa I"];

export function showBoxOddsModal(boxName) {
  const data = BOX_ODDS_DATA[boxName];
  if (!data) return;

  document.querySelectorAll(".box-odds-modal-overlay").forEach((el) => el.remove());

  const overlay = document.createElement("div");
  overlay.className = "box-odds-modal-overlay";
  overlay.innerHTML = `
    <div class="box-odds-modal" role="dialog" aria-modal="true" aria-labelledby="box-odds-title">
      <div class="box-odds-header">
        <h3 id="box-odds-title">🎁 ${data.title} <span style="font-size:0.85rem;color:var(--text-muted);font-weight:normal;">(${data.price})</span></h3>
        <button type="button" class="btn-close-menu btn-close-odds" aria-label="Cerrar">✕</button>
      </div>
      ${data.note ? `<p class="box-odds-note">${data.note}</p>` : ""}
      <div class="box-odds-list">
        ${data.items.map((item) => {
          const itemEs = getItemTextEs(item.name);
          const labelEs = itemEs.es || item.name;
          return `
          <div class="box-odds-item" ${itemEs.desc ? `title="${escapeHtml(itemEs.desc)}"` : ""}>
            <div class="box-odds-item-info">
              <img src="${item.image}" alt="${escapeHtml(labelEs)}" onerror="this.style.display='none'" />
              <span>${escapeHtml(labelEs)}${itemEs.statsLabel ? `<span class="move-stats-sub">${escapeHtml(itemEs.statsLabel)}</span>` : ""}</span>
            </div>
            <span class="box-odds-rate box-odds-rate--${item.tier || 'common'}">${item.rate}</span>
          </div>
        `;
        }).join("")}
      </div>
    </div>
  `;
  document.body.appendChild(overlay);

  const closeModal = () => {
    overlay.remove();
  };

  overlay.querySelectorAll(".btn-close-odds").forEach((btn) => {
    btn.addEventListener("click", closeModal);
  });
  overlay.addEventListener("click", (e) => {
    if (e.target === overlay) closeModal();
  });
}


// ==========================================
// FASE DE FARMEO (EXPEDICIONES)
// ==========================================

export const FARMING_ZONES_CONFIG = {
  minas: {
    key: "minas",
    name: "Minas",
    icon: "⛏️",
    types: ["Tierra", "Roca", "Acero"],
    rawTypes: ["ground", "rock", "steel", "tierra", "roca", "acero"],
    description: "Piedras evolutivas y minerales",
    color: "#b07d56",
  },
  bosques: {
    key: "bosques",
    name: "Bosques",
    icon: "🌲",
    types: ["Planta", "Bicho", "Hada"],
    rawTypes: ["grass", "bug", "fairy", "planta", "bicho", "hada"],
    description: "Bayas y restos naturales",
    color: "#4caf50",
  },
  ciudad: {
    key: "ciudad",
    name: "Ciudad",
    icon: "🏙️",
    types: ["Normal", "Eléctrico", "Fuego"],
    rawTypes: ["normal", "electric", "fire", "electrico", "eléctrico", "fuego"],
    description: "Tecnología y MTs potentes",
    color: "#ff9800",
  },
  templo: {
    key: "templo",
    name: "Templo",
    icon: "⛩️",
    types: ["Psíquico", "Fantasma", "Dragón"],
    rawTypes: ["psychic", "ghost", "dragon", "psiquico", "psíquico", "fantasma", "dragón"],
    description: "Tablas elementales de Arceus",
    color: "#9c27b0",
  },
  casino: {
    key: "casino",
    name: "Casino",
    icon: "🎰",
    types: ["Veneno", "Lucha", "Siniestro"],
    rawTypes: ["poison", "fighting", "dark", "veneno", "lucha", "siniestro"],
    description: "Dinero en efectivo y apuestas",
    color: "#e91e63",
  },
  montanas_nevadas: {
    key: "montanas_nevadas",
    name: "Montañas Nevadas",
    icon: "❄️",
    types: ["Agua", "Volador", "Hielo"],
    rawTypes: ["water", "flying", "ice", "agua", "volador", "hielo"],
    description: "Objetos climáticos y de montaña",
    color: "#00bcd4",
  },
};

function getOrderFarmingZoneMeta(zoneKey, baseZone, orderKey, farming, assignedCount, orders) {
  const rivalZones = Array.isArray(farming?.marked_rival_zones) ? farming.marked_rival_zones : [];
  const markedRival = orders?.marked_rival || "tu rival";

  if (orderKey === "soberbia" && zoneKey === "templo") {
    return {
      displayName: "Templo del Ego",
      isBuffed: true,
      buffBadge: "👑 +1 Afinidad",
      buffColor: "#10b981",
    };
  }
  if (orderKey === "avaricia" && zoneKey === "casino") {
    return {
      displayName: "Casino de la Codicia",
      isBuffed: true,
      buffBadge: "💰 +25% Dinero",
      buffColor: "#f59e0b",
    };
  }
  if (orderKey === "envidia" && rivalZones.includes(zoneKey)) {
    return {
      displayName: `${baseZone.name} (Espiada)`,
      isBuffed: true,
      buffBadge: `🎭 +15% Éxito (${markedRival})`,
      buffColor: "#a855f7",
    };
  }
  if (orderKey === "lujuria" && assignedCount >= 2) {
    return {
      displayName: `${baseZone.name} del Deseo`,
      isBuffed: true,
      buffBadge: "💋 +15% Éxito",
      buffColor: "#ec4899",
    };
  }
  if (orderKey === "gula" && zoneKey !== "casino") {
    return {
      displayName: `${baseZone.name} del Festín`,
      isBuffed: true,
      buffBadge: "🍔 30% Botín x2",
      buffColor: "#f97316",
    };
  }
  return {
    displayName: baseZone.name,
    isBuffed: false,
    buffBadge: "",
    buffColor: baseZone.color,
  };
}

export function getFarmingAffinity(pokemon, zoneKey, orderContext = null) {
  const zone = FARMING_ZONES_CONFIG[zoneKey];
  if (!zone || !pokemon) return { count: 0, pct: "40%", label: "40%", badgeClass: "none", isBuffed: false };
  const pokeTypes = (pokemon.types || []).map((t) => String(t).trim().toLowerCase());
  const matches = pokeTypes.filter((t) => zone.rawTypes.includes(t));
  let count = matches.length;
  let chance = count >= 2 ? 100 : count === 1 ? 75 : 40;
  let isBuffed = false;
  const buffTags = [];

  if (orderContext && orderContext.orderKey) {
    const { orderKey, zonePokeCount = 0, rivalZones = [], lostPokeNames = [], wonPokeNames = [] } = orderContext;

    // Soberbia: +1 afinidad garantizada en el Templo del Ego
    if (orderKey === "soberbia" && zoneKey === "templo") {
      const nextCount = Math.min(2, count + 1);
      if (nextCount > count) {
        count = nextCount;
        chance = count >= 2 ? 100 : 75;
        isBuffed = true;
        buffTags.push("👑 Ego +1");
      }
    }
    // Envidia: +15% si farmeas en la misma zona que tu Rival Marcado
    if (orderKey === "envidia" && rivalZones.includes(zoneKey)) {
      chance = Math.min(100, chance + 15);
      isBuffed = true;
      buffTags.push("🎭 +15%");
    }
    // Ira: +25% si participó en el último combate perdido, +10% si participó en el último ganado
    const pokeLower = String(pokemon.name || "").toLowerCase();
    if (orderKey === "ira" && lostPokeNames.includes(pokeLower)) {
      chance = Math.min(100, chance + 25);
      isBuffed = true;
      buffTags.push("💥 +25%");
    } else if (orderKey === "ira" && wonPokeNames.includes(pokeLower)) {
      chance = Math.min(100, chance + 10);
      isBuffed = true;
      buffTags.push("💥 +10%");
    }
    // Lujuria: +15% si hay 2+ Pokémon asignados en esta zona
    if (orderKey === "lujuria" && zonePokeCount >= 2) {
      chance = Math.min(100, chance + 15);
      isBuffed = true;
      buffTags.push("💋 +15%");
    }
  }

  const tagSuffix = buffTags.length ? ` · ${buffTags.join(" ")}` : "";
  const pct = `${chance}%`;
  if (chance >= 100 || count >= 2) {
    return {
      count: Math.max(count, 2),
      pct,
      label: isBuffed ? `⚡⭐⭐ (${pct}${tagSuffix})` : `⭐⭐ Doble Afinidad (${pct})`,
      badgeClass: isBuffed ? "buffed" : "double",
      isBuffed,
    };
  }
  if (count === 1 || chance >= 75) {
    return {
      count: Math.max(count, 1),
      pct,
      label: isBuffed ? `⚡⭐ Afín (${pct}${tagSuffix})` : `⭐ Afín (${pct})`,
      badgeClass: isBuffed ? "buffed" : "single",
      isBuffed,
    };
  }
  return {
    count: 0,
    pct,
    label: isBuffed ? `⚡ ${pct}${tagSuffix}` : pct,
    badgeClass: isBuffed ? "buffed" : "none",
    isBuffed,
  };
}

export function renderFarmingView(data, sessionClient, isHost) {
  const farming = data.farming_phase || {};
  const status = farming.status || "planning";
  const myData = data.my_data || {};
  const myPokemon = myData.pokemon || [];
  const myAssignments = farming.my_assignments || {};
  const isConfirmed = Boolean(farming.is_confirmed);
  const confirmedPlayers = farming.confirmed_players || [];
  const totalPlayers = Object.keys(data.all_players || {}).length || (data.connected_players || []).length || 1;
  const orders = data.orders || {};
  const orderKey = orders.confirmed && orders.order ? orders.order.key : null;
  const rivalZones = Array.isArray(farming.marked_rival_zones) ? farming.marked_rival_zones : [];
  const lostPokeNames = (orders.last_combat_lost_pokemon_names || []).map((n) => String(n).toLowerCase());
  const wonPokeNames = (orders.last_combat_won_pokemon_names || []).map((n) => String(n).toLowerCase());

  if (status === "revealing") {
    const results = farming.my_results || [];
    const nextYear = Number(farming.year || 1) + 1;

    return `
      <div class="card farming-card farming-revealing-view">
        <div class="farming-header">
          <div class="farming-header-left">
            <h2>🎁 Resultados de Expediciones</h2>
            ${orderKey === "gula" ? '<p class="text-muted">🍔 Gula: 30% de botín x2.</p>' : ""}
          </div>
          <div class="farming-header-actions">
            ${results.length ? '<button type="button" class="btn btn-warning" id="btn-reveal-all-rewards">✨ Revelar Todos</button>' : ''}
            ${isHost ? `
              <button type="button" class="btn btn-primary" id="btn-advance-farming">Avanzar al Año ${nextYear} ➔</button>
            ` : '<span class="text-muted">Esperando al host...</span>'}
          </div>
        </div>

        ${!results.length ? `
          <div class="farming-empty-results">
            <p>No enviaste Pokémon a ninguna zona en esta ronda.</p>
          </div>
        ` : `
          <div class="farming-results-table-wrapper">
            <table class="farming-results-table">
              <thead>
                <tr>
                  <th class="farming-th-poke">Poke</th>
                  <th class="farming-th-zone">Zona</th>
                  <th class="farming-th-aff">Afinidad</th>
                  <th class="farming-th-reward">Recompensa</th>
                </tr>
              </thead>
              <tbody>
                ${results.map((r, i) => {
                  const baseZone = FARMING_ZONES_CONFIG[r.zone_key] || { name: r.zone_name, icon: r.zone_key?.startsWith("siesta") ? "💤" : "📍", color: "#8b5cf6" };
                  const zoneMeta = FARMING_ZONES_CONFIG[r.zone_key]
                    ? getOrderFarmingZoneMeta(r.zone_key, baseZone, orderKey, farming, (myAssignments[r.zone_key] || []).length, orders)
                    : { displayName: r.zone_name, isBuffed: r.zone_key?.startsWith("siesta") };
                  const poke = myPokemon[r.pokemon_index] || { name: r.pokemon_name, id: r.pokemon_id, types: r.pokemon_types };
                  const hasOrderBuff = Array.isArray(r.order_notes) && r.order_notes.length > 0;
                  const affClass = hasOrderBuff ? "buffed" : r.affinity_count >= 2 ? "double" : r.affinity_count === 1 ? "single" : "none";
                  const chanceText = r.success_chance ? `${r.success_chance}%` : (r.affinity_count >= 2 ? "100%" : r.affinity_count === 1 ? "75%" : "40%");
                  const affLabel = r.affinity_count >= 2
                    ? `${hasOrderBuff ? "⚡" : ""}⭐⭐ (${chanceText})`
                    : r.affinity_count === 1
                      ? `${hasOrderBuff ? "⚡" : ""}⭐ Afín (${chanceText})`
                      : `${hasOrderBuff ? "⚡ " : ""}${chanceText}`;
                  const isItem = r.reward_category === "item";
                  const cleanItemName = r.item_name || String(r.reward || "").replace(/\s*\(x2\s*🍔\)\s*$/, "").trim();
                  const itemSprite = isItem ? buildItemSpriteUrl(cleanItemName) : "";

                  return `
                    <tr class="farming-result-row">
                      <td class="farming-td-poke">
                        <div class="farming-result-poke" title="${escapeHtml(r.pokemon_name)}">
                          ${r.pokemon_index >= 0 ? buildPokemonSpriteMarkup(poke, poke.name) : '<span style="font-size:1.6rem;">💤</span>'}
                          <div class="farming-result-poke-info">
                            <strong>${escapeHtml(r.pokemon_name)}</strong>
                            <div class="farming-mini-types">
                              ${(r.pokemon_types || []).map((t) => `<span class="farming-type-tag type-${String(t).toLowerCase()}">${escapeHtml(t)}</span>`).join("")}
                            </div>
                          </div>
                        </div>
                      </td>
                      <td class="farming-td-zone">
                        <span class="farming-zone-pill zone-${r.zone_key} ${zoneMeta.isBuffed ? "is-order-buffed-pill" : ""}" title="${escapeHtml(zoneMeta.displayName)}"><span class="farming-zone-icon">${baseZone.icon}</span><span class="farming-zone-label">${escapeHtml(zoneMeta.displayName)}</span></span>
                      </td>
                      <td class="farming-td-aff">
                        <span class="farming-badge farming-badge--${affClass}">${affLabel}</span>
                      </td>
                      <td class="farming-td-reward">
                        <div class="farming-reward-slot" data-index="${i}">
                          <button type="button" class="btn-reveal-reward"
                            data-reward-text="${escapeHtml(r.reward)}"
                            data-item-name="${escapeHtml(cleanItemName)}"
                            data-doubled="${r.doubled ? "1" : "0"}"
                            data-is-gula="${orderKey === "gula" ? "1" : "0"}"
                            data-order-notes="${escapeHtml((r.order_notes || []).join(" · "))}"
                            data-success="${r.success ? "1" : "0"}"
                            data-category="${escapeHtml(r.reward_category)}"
                            data-sprite="${escapeHtml(itemSprite)}"
                            data-unown-found="${escapeHtml(r.unown_found || "")}">
                            Recompensa
                          </button>
                        </div>
                      </td>
                    </tr>
                  `;
                }).join("")}
              </tbody>
            </table>
          </div>
        `}
      </div>
    `;
  }

  // --- PLANNING STAGE ---
  const assignedPokemonIndices = new Set();
  Object.values(myAssignments).forEach((indices) => {
    (indices || []).forEach((idx) => assignedPokemonIndices.add(idx));
  });

  // Banner informativo en vivo para Pereza (Siesta Remunerada / Pereza Total)
  let perezaBannerHtml = "";
  if (orderKey === "pereza" && myPokemon.length > 0) {
    const restingCount = Math.max(0, myPokemon.length - assignedPokemonIndices.size);
    const restCash = restingCount * 25000;
    const farmYear = Number(farming.year || data.current_year || 1);
    const totalBonus = farmYear === 1 ? 50000 : farmYear === 2 ? 100000 : 150000;
    const isTotalLaziness = assignedPokemonIndices.size === 0;
    perezaBannerHtml = `
      <div class="farming-pereza-banner ${isTotalLaziness ? "is-total-laziness" : ""}">
        <span>💤 Descansando: <strong>${restingCount}</strong> (+$${formatMoneyCompact(restCash)})</span>
        ${isTotalLaziness
          ? `<span class="farming-pereza-total-chip">🌟 Pereza Total: +$${formatMoneyCompact(totalBonus)} extra</span>`
          : `<span class="text-muted">0 asignados = +$${formatMoneyCompact(totalBonus)} extra</span>`}
      </div>
    `;
  }

  return `
    <div class="card farming-card farming-planning-view">
      <div class="farming-header">
        <div class="farming-header-left">
          <h2>🗺️ ${escapeHtml(data.stage_name || "Fase de Farmeo")}</h2>
          <p class="text-muted">Máx. 3 por zona · Afinidad: 40% / 75% / 100%</p>
        </div>
        <div class="farming-header-actions">
          <div class="farming-confirm-status">
            <span class="badge badge-info">${confirmedPlayers.length} / ${totalPlayers} listos</span>
          </div>
          ${isConfirmed ? `
            <span class="badge badge-success farming-confirmed-badge">✓ Expediciones confirmadas</span>
          ` : `
            <button type="button" class="btn btn-primary" id="btn-confirm-farming">
              Confirmar Expediciones
            </button>
          `}
          ${isHost ? `
            <button type="button" class="btn btn-secondary btn-small" id="btn-force-resolve-farming" title="Forzar resolución con los Pokémon actuales">Forzar resolución</button>
            <button type="button" class="btn btn-danger btn-small" id="btn-skip-farming" title="Saltar de emergencia">Saltar fase</button>
          ` : ""}
        </div>
      </div>

      ${perezaBannerHtml}

      ${(Number(farming.my_event_bonus || 0) !== 0 || farming.my_risky_expedition || (farming.my_closed_zones || []).length > 0) ? `
        <div class="farming-pereza-banner" style="margin-bottom:0.75rem;flex-wrap:wrap;gap:0.5rem;">
          ${Number(farming.my_event_bonus || 0) > 0 ? `<span class="badge badge-success">🧭 Brújula: +${farming.my_event_bonus}% éxito</span>` : ""}
          ${Number(farming.my_event_bonus || 0) < 0 ? `<span class="badge badge-danger">🌧️ Clima Hostil: ${farming.my_event_bonus}% éxito</span>` : ""}
          ${farming.my_risky_expedition ? `<span class="badge badge-warning">⛏️ Expedición Arriesgada: Prob /2 · Premio x2</span>` : ""}
          ${(farming.my_closed_zones || []).length > 0 ? `<span class="badge badge-danger">🚫 Clausurada: ${(farming.my_closed_zones || []).map((zk) => escapeHtml(FARMING_ZONES_CONFIG[zk]?.name || zk)).join(", ")}</span>` : ""}
        </div>
      ` : ""}

      <div class="farming-layout">
        <!-- Bandeja de Pokémon del jugador -->
        <aside class="farming-tray-panel" aria-label="Tus Pokémon disponibles">
          <div class="farming-tray-header">
            <h4>Tus Pokémon (${myPokemon.length})</h4>
            <span class="farming-tray-hint">Arrastra o toca</span>
          </div>
          <div class="farming-poke-rack" id="farming-poke-rack">
            ${myPokemon.map((poke, idx) => {
              const isAssigned = assignedPokemonIndices.has(idx);
              let assignedZoneKey = null;
              if (isAssigned) {
                for (const [zk, pList] of Object.entries(myAssignments)) {
                  if (pList.includes(idx)) {
                    assignedZoneKey = zk;
                    break;
                  }
                }
              }
              const assignedBaseZone = assignedZoneKey ? FARMING_ZONES_CONFIG[assignedZoneKey] : null;
              const assignedZoneMeta = assignedBaseZone
                ? getOrderFarmingZoneMeta(assignedZoneKey, assignedBaseZone, orderKey, farming, (myAssignments[assignedZoneKey] || []).length, orders)
                : null;
              const pokeNameLower = String(poke.name || "").toLowerCase();
              const hasIraRevenge = orderKey === "ira" && lostPokeNames.includes(pokeNameLower);
              const hasIraMomentum = orderKey === "ira" && !hasIraRevenge && wonPokeNames.includes(pokeNameLower);

              return `
                <div class="farming-poke-item${isAssigned ? " is-assigned" : ""}${hasIraRevenge || hasIraMomentum ? " is-ira-revenge" : ""}"
                  data-poke-idx="${idx}"
                  data-is-assigned="${isAssigned ? "1" : "0"}"
                  data-assigned-zone="${assignedZoneKey || ""}"
                  role="button"
                  tabindex="0"
                  aria-label="${escapeHtml(poke.name)} ${isAssigned ? `(En ${assignedZoneMeta?.displayName || ""})` : ""}"
                  title="${escapeHtml(poke.name)}: ${(poke.types || []).join("/")}">
                  <div class="farming-poke-sprite">
                    ${buildPokemonSpriteMarkup(poke, poke.name)}
                  </div>
                  <div class="farming-poke-info">
                    <span class="farming-poke-name">${escapeHtml(poke.name)}</span>
                    <div class="farming-mini-types">
                      ${(poke.types || []).map((t) => `<span class="farming-type-tag type-${String(t).toLowerCase()}">${escapeHtml(t)}</span>`).join("")}
                    </div>
                    ${hasIraRevenge ? `<span class="farming-ira-tag">💥 Revancha (+25%)</span>` : (hasIraMomentum ? `<span class="farming-ira-tag">💥 Inercia (+10%)</span>` : "")}
                    ${assignedBaseZone ? `
                      <span class="farming-assigned-tag">${assignedBaseZone.icon} ${escapeHtml(assignedZoneMeta.displayName)}</span>
                    ` : ""}
                  </div>
                </div>
              `;
            }).join("")}
          </div>
        </aside>

        <!-- El Mapa de 6 Zonas -->
        <main class="farming-map-container" aria-label="Mapa de Zonas">
          <div class="farming-map-grid">
            ${Object.entries(FARMING_ZONES_CONFIG).map(([zoneKey, zone]) => {
              const assignedToZone = myAssignments[zoneKey] || [];
              const zoneMeta = getOrderFarmingZoneMeta(zoneKey, zone, orderKey, farming, assignedToZone.length, orders);

              return `
                <div class="farming-zone-card zone-${zoneKey}${zoneMeta.isBuffed ? " is-order-buffed" : ""}" data-zone-key="${zoneKey}" style="${zoneMeta.isBuffed ? `--zone-buff-color: ${zoneMeta.buffColor};` : ""}">
                  <div class="farming-zone-header" style="border-top-color: ${zoneMeta.isBuffed ? zoneMeta.buffColor : zone.color};">
                    ${zoneMeta.isBuffed ? `<div class="farming-zone-buff-badge">${escapeHtml(zoneMeta.buffBadge)}</div>` : ""}
                    <div class="farming-zone-title-row">
                      <span class="farming-zone-icon">${zone.icon}</span>
                      <h4 class="farming-zone-name">${escapeHtml(zoneMeta.displayName)}</h4>
                      <span class="farming-zone-counter">(${assignedToZone.length}/3)</span>
                    </div>
                    <p class="farming-zone-desc">${escapeHtml(zone.description)}</p>
                    <div class="farming-zone-affinities">
                      ${zone.types.map((t) => `<span class="farming-type-tag type-${t.toLowerCase()}">${escapeHtml(t)}</span>`).join("")}
                    </div>
                  </div>

                  <div class="farming-zone-slots" data-zone-key="${zoneKey}">
                    ${[0, 1, 2].map((slotIdx) => {
                      const pokeIdx = assignedToZone[slotIdx];
                      const hasPoke = pokeIdx !== undefined && myPokemon[pokeIdx];
                      const poke = hasPoke ? myPokemon[pokeIdx] : null;
                      const affinity = hasPoke
                        ? getFarmingAffinity(poke, zoneKey, {
                            orderKey,
                            zonePokeCount: assignedToZone.length,
                            rivalZones,
                            lostPokeNames,
                            wonPokeNames,
                          })
                        : null;

                      if (!hasPoke) {
                        return `
                          <div class="farming-zone-slot is-empty"
                            data-zone-key="${zoneKey}"
                            data-slot-idx="${slotIdx}">
                            <span class="farming-slot-plus">+</span>
                          </div>
                        `;
                      }

                      return `
                        <div class="farming-zone-slot is-filled"
                          data-zone-key="${zoneKey}"
                          data-slot-idx="${slotIdx}"
                          data-poke-idx="${pokeIdx}">
                          <div class="farming-slot-thumb">
                            ${buildPokemonSpriteMarkup(poke, poke.name)}
                          </div>
                          <div class="farming-slot-details">
                            <span class="farming-slot-poke-name">${escapeHtml(poke.name)}</span>
                            <span class="farming-badge farming-badge--${affinity.badgeClass}">${affinity.label}</span>
                          </div>
                          ${!isConfirmed ? `
                            <button type="button" class="btn-remove-farming-slot" data-zone-key="${zoneKey}" data-poke-idx="${pokeIdx}" aria-label="Quitar Pokémon">✕</button>
                          ` : ""}
                        </div>
                      `;
                    }).join("")}
                  </div>
                </div>
              `;
            }).join("")}
          </div>
        </main>
      </div>
    </div>
  `;
}
