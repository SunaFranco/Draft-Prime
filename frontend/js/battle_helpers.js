/**
 * frontend/js/battle_helpers.js
 * Utilidades compartidas de combate (PVE y PvP):
 * - Resolución de sprites (incluyendo formas Mega y Primigenias)
 * - Cálculo de efectividad de tipos Gen 9 para el inspector de movimientos
 */

export const TYPE_CHART_GEN9 = {
  Normal: { Rock: 0.5, Ghost: 0, Steel: 0.5 },
  Fire: { Fire: 0.5, Water: 0.5, Grass: 2, Ice: 2, Bug: 2, Rock: 0.5, Dragon: 0.5, Steel: 2 },
  Water: { Fire: 2, Water: 0.5, Grass: 0.5, Ground: 2, Rock: 2, Dragon: 0.5 },
  Grass: { Fire: 0.5, Water: 2, Grass: 0.5, Poison: 0.5, Ground: 2, Flying: 0.5, Bug: 0.5, Rock: 2, Dragon: 0.5, Steel: 0.5 },
  Electric: { Water: 2, Grass: 0.5, Electric: 0.5, Ground: 0, Flying: 2, Dragon: 0.5 },
  Ice: { Fire: 0.5, Water: 0.5, Grass: 2, Ice: 0.5, Ground: 2, Flying: 2, Dragon: 2, Steel: 0.5 },
  Fighting: { Normal: 2, Ice: 2, Poison: 0.5, Flying: 0.5, Psychic: 0.5, Bug: 0.5, Rock: 2, Ghost: 0, Dark: 2, Steel: 2, Fairy: 0.5 },
  Poison: { Grass: 2, Poison: 0.5, Ground: 0.5, Rock: 0.5, Ghost: 0.5, Steel: 0, Fairy: 2 },
  Ground: { Fire: 2, Grass: 0.5, Electric: 2, Poison: 2, Flying: 0, Bug: 0.5, Rock: 2, Steel: 2 },
  Flying: { Grass: 2, Electric: 0.5, Fighting: 2, Bug: 2, Rock: 0.5, Steel: 0.5 },
  Psychic: { Fighting: 2, Poison: 2, Psychic: 0.5, Steel: 0.5, Dark: 0 },
  Bug: { Fire: 0.5, Grass: 2, Fighting: 0.5, Poison: 0.5, Flying: 0.5, Psychic: 2, Ghost: 0.5, Steel: 0.5, Fairy: 0.5 },
  Rock: { Fire: 2, Ice: 2, Fighting: 0.5, Ground: 0.5, Flying: 2, Bug: 2, Steel: 0.5 },
  Ghost: { Normal: 0, Psychic: 2, Ghost: 2, Dark: 0.5 },
  Dragon: { Dragon: 2, Steel: 0.5, Fairy: 0 },
  Steel: { Fire: 0.5, Water: 0.5, Electric: 0.5, Ice: 2, Rock: 2, Steel: 0.5, Fairy: 2 },
  Dark: { Fighting: 0.5, Psychic: 2, Ghost: 2, Dark: 0.5, Fairy: 0.5 },
  Fairy: { Fire: 0.5, Fighting: 2, Poison: 0.5, Dragon: 2, Dark: 2, Steel: 0.5 },
};

function normalizeType(t) {
  const s = String(t || "").trim().toLowerCase();
  return s ? s.charAt(0).toUpperCase() + s.slice(1) : "";
}

export function getTypeEffectiveness(moveType, defenderTypes) {
  const atk = normalizeType(moveType);
  const chart = TYPE_CHART_GEN9[atk] || {};
  let mult = 1;
  for (const rawDef of defenderTypes || []) {
    const def = normalizeType(rawDef);
    if (!def) continue;
    const factor = chart[def] !== undefined ? chart[def] : 1;
    mult *= factor;
  }
  return mult;
}

export function getMoveEffectivenessInfo(move, defenderPoke) {
  if (!move || !defenderPoke) return null;
  if (String(move.category || "").toLowerCase() === "status") return null;
  const defTypes = Array.isArray(defenderPoke.types) ? defenderPoke.types : [];
  if (!defTypes.length) return null;

  const mult = getTypeEffectiveness(move.type, defTypes);
  const targetName = defenderPoke.species || "el rival";

  if (mult === 0) {
    return { mult, label: `⛔ Inmune (×0) vs ${targetName}`, cls: "eff-immune" };
  }
  if (mult <= 0.25) {
    return { mult, label: `🛡️ Muy poco eficaz (×¼) vs ${targetName}`, cls: "eff-very-weak" };
  }
  if (mult < 1) {
    return { mult, label: `🛡️ Poco eficaz (×½) vs ${targetName}`, cls: "eff-weak" };
  }
  if (mult >= 4) {
    return { mult, label: `💥 Súper eficaz (×4) vs ${targetName}`, cls: "eff-super-4" };
  }
  if (mult > 1) {
    return { mult, label: `🔥 Súper eficaz (×2) vs ${targetName}`, cls: "eff-super" };
  }
  return { mult, label: `⚪ Eficaz (×1) vs ${targetName}`, cls: "eff-neutral" };
}

export function getShowdownSlug(nameOrPoke) {
  const rawName = (nameOrPoke && typeof nameOrPoke === "object")
    ? (nameOrPoke.species || nameOrPoke.name || "")
    : String(nameOrPoke || "");
  const raw = rawName.trim().toLowerCase();
  if (!raw) return "pikachu";

  if (raw.startsWith("mega ")) {
    const rest = raw.slice(5).trim();
    if (rest.endsWith(" x")) return `${rest.slice(0, -2).trim().replace(/\s+/g, "")}-megax`;
    if (rest.endsWith(" y")) return `${rest.slice(0, -2).trim().replace(/\s+/g, "")}-megay`;
    return `${rest.replace(/\s+/g, "")}-mega`;
  }
  if (raw.startsWith("primal ")) {
    return `${raw.slice(7).trim().replace(/\s+/g, "")}-primal`;
  }
  return raw
    .replace(/-mega-x$/i, "-megax")
    .replace(/-mega-y$/i, "-megay")
    .replace(/\s+/g, "-");
}

export function resolveBattleSpriteUrl(poke) {
  if (poke && typeof poke === "object") {
    if (poke.image_url) return poke.image_url;
  }
  const slug = getShowdownSlug(poke);
  return `https://play.pokemonshowdown.com/sprites/gen5/${slug}.png`;
}

export function resolveBattleSpriteFallbackUrl(poke) {
  const slug = getShowdownSlug(poke);
  return `https://play.pokemonshowdown.com/sprites/dex/${slug}.png`;
}
