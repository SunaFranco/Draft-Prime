"""
scripts/sync_yearly_pokemon_pools.py

Genera, valida y sincroniza en Supabase las pools de Pokémon por año:
  - Año 1 Normal (Nv. 20): Etapas base (BST < 460), single-stage <= 445 BST y evoluciones finales débiles <= 450 BST.
  - Año 2 Normal (Nv. 40): Evoluciones intermedias, bases fuertes (BST >= 460), single-stage 446-540 BST y evoluciones finales 451-499 BST.
  - Año 3 Normal (Nv. 100): Evoluciones finales fuertes (BST >= 500), pseudo-legendarios y single-stage > 540 BST.
  - Año 2 Mega: Megas estándar / balanceadas (40).
  - Año 3 Mega: Megas top tier / pseudo-legendarias / broken (37).

Reglas:
  - Incluye líneas que pueden megaevolucionar en las pools normales.
  - Excluye Legendarios, Míticos, Ultraentes y Pokémon Paradox de las pools normales.
  - La tabla `legendarios` (solo Año 3) se mantiene intacta.

Uso:
  python scripts/sync_yearly_pokemon_pools.py --dry-run
  python scripts/sync_yearly_pokemon_pools.py --apply
"""

from __future__ import annotations

import argparse
import json
import os
import ssl
import sys
import urllib.request
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend import database
from backend.modes.subasta_pokemon import poke_api

POKEAPI_GRAPHQL_URL = "https://graphql.pokeapi.co/v1beta2"

ULTRA_BEASTS = {
    "nihilego",
    "buzzwole",
    "pheromosa",
    "xurkitree",
    "celesteela",
    "kartana",
    "guzzlord",
    "poipole",
    "naganadel",
    "stakataka",
    "blacephalon",
}

PARADOX_POKEMON = {
    "great-tusk",
    "scream-tail",
    "brute-bonnet",
    "flutter-mane",
    "slither-wing",
    "sandy-shocks",
    "roaring-moon",
    "walking-wake",
    "gouging-fire",
    "raging-bolt",
    "iron-treads",
    "iron-bundle",
    "iron-hands",
    "iron-jugulis",
    "iron-moth",
    "iron-thorns",
    "iron-valiant",
    "iron-leaves",
    "iron-boulder",
    "iron-crown",
}

# Evoluciones finales con BST engañosamente bajo por habilidad (Huge Power / Pure Power / etc.)
FORCE_YEAR_2_FINAL = {
    "azumarill",
    "medicham",
    "diggersby",
    "wobbuffet",
    "shedinja",
    "smeargle",
    "pelipper",
    "torkoal",
}

# Pools Mega divididas por Año 2 (estándar) y Año 3 (top tier)
MEGA_YEAR_2 = [
    "abomasnow-mega",
    "absol-mega",
    "aggron-mega",
    "altaria-mega",
    "ampharos-mega",
    "audino-mega",
    "banette-mega",
    "barbaracle-mega",
    "beedrill-mega",
    "camerupt-mega",
    "chesnaught-mega",
    "chimecho-mega",
    "crabominable-mega",
    "delphox-mega",
    "dragalge-mega",
    "drampa-mega",
    "eelektross-mega",
    "emboar-mega",
    "falinks-mega",
    "feraligatr-mega",
    "froslass-mega",
    "glalie-mega",
    "golisopod-mega",
    "golurk-mega",
    "hawlucha-mega",
    "houndoom-mega",
    "malamar-mega",
    "manectric-mega",
    "meganium-mega",
    "meowstic-mega",
    "pidgeot-mega",
    "raichu-mega-x",
    "raichu-mega-y",
    "sceptile-mega",
    "scolipede-mega",
    "scovillain-mega",
    "scrafty-mega",
    "sharpedo-mega",
    "steelix-mega",
    "victreebel-mega",
]

MEGA_YEAR_3 = [
    "aerodactyl-mega",
    "alakazam-mega",
    "baxcalibur-mega",
    "blastoise-mega",
    "blaziken-mega",
    "chandelure-mega",
    "charizard-mega-x",
    "charizard-mega-y",
    "clefable-mega",
    "dragonite-mega",
    "excadrill-mega",
    "gallade-mega",
    "garchomp-mega",
    "garchomp-mega-z",
    "gardevoir-mega",
    "gengar-mega",
    "greninja-mega",
    "gyarados-mega",
    "heracross-mega",
    "kangaskhan-mega",
    "lopunny-mega",
    "lucario-mega",
    "lucario-mega-z",
    "mawile-mega",
    "medicham-mega",
    "metagross-mega",
    "pinsir-mega",
    "sableye-mega",
    "salamence-mega",
    "scizor-mega",
    "skarmory-mega",
    "slowbro-mega",
    "staraptor-mega",
    "starmie-mega",
    "swampert-mega",
    "tyranitar-mega",
    "venusaur-mega",
]

POOL_METADATA = {
    (1, "normal"): (
        "Pool Subasta Año 1 Normal",
        "Pool oficial Año 1 (Nv. 20): etapas base, single-stage bajos y evoluciones tempranas (Gen 1-9).",
    ),
    (2, "normal"): (
        "Pool Subasta Año 2 Normal",
        "Pool oficial Año 2 (Nv. 40): evoluciones intermedias, single-stage sólidos y finales de poder medio (Gen 1-9).",
    ),
    (3, "normal"): (
        "Pool Subasta Año 3 Normal",
        "Pool oficial Año 3 (Nv. 100): evoluciones finales fuertes y pseudo-legendarios (Gen 1-9, sin Paradox/Ultraentes).",
    ),
    (2, "mega"): (
        "Pool Subasta Año 2 Mega",
        "Pool oficial Año 2 Mega: Megaevoluciones estándar y balanceadas.",
    ),
    (3, "mega"): (
        "Pool Subasta Año 3 Mega",
        "Pool oficial Año 3 Mega: Megaevoluciones top tier, pseudo-legendarias y de alto impacto.",
    ),
}


def fetch_all_species_from_graphql() -> List[dict]:
    query = """
    {
      pokemonspecies(where: {id: {_lte: 1025}}, order_by: {id: asc}) {
        id
        name
        is_legendary
        is_mythical
        is_baby
        evolves_from_species_id
        evolution_chain_id
        pokemons(where: {is_default: {_eq: true}}) {
          name
          pokemonstats {
            base_stat
          }
          pokemontypes(order_by: {slot: asc}) {
            type {
              name
            }
          }
        }
      }
    }
    """
    req = urllib.request.Request(
        POKEAPI_GRAPHQL_URL,
        data=json.dumps({"query": query}).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "DraftPrimeApp/1.0"},
    )
    with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if payload.get("errors"):
        raise RuntimeError(f"Error en PokeAPI GraphQL: {payload['errors']}")
    return payload["data"]["pokemonspecies"]


def fetch_mega_types_from_graphql() -> Dict[str, Tuple[Optional[str], Optional[str]]]:
    query = """
    {
      pokemon(where: {name: {_ilike: "%-mega%"}}) {
        name
        pokemontypes(order_by: {slot: asc}) {
          type {
            name
          }
        }
      }
    }
    """
    req = urllib.request.Request(
        POKEAPI_GRAPHQL_URL,
        data=json.dumps({"query": query}).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "DraftPrimeApp/1.0"},
    )
    with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if payload.get("errors"):
        return {}
    result: Dict[str, Tuple[Optional[str], Optional[str]]] = {}
    for row in payload["data"]["pokemon"]:
        types = [t["type"]["name"].capitalize() for t in row.get("pokemontypes", [])]
        result[row["name"].lower()] = (
            types[0] if len(types) >= 1 else None,
            types[1] if len(types) >= 2 else None,
        )
    return result


def format_display_name(species_slug: str, default_pokemon_slug: str) -> str:
    """Devuelve un nombre legible y 100% compatible con poke_api.clean_poke_api_name()."""
    # Si el slug por defecto en PokeAPI difiere del nombre de especie (ej. meowstic-male, indeedee-male,
    # mimikyu-disguised, aegislash-shield), comprobar que poke_api lo resuelve; si no, usar default_pokemon_slug.
    resolved_from_species = poke_api.get_male_pokemon_slug(species_slug)
    if resolved_from_species == default_pokemon_slug:
        base = species_slug
    else:
        base = default_pokemon_slug
    return base.replace("-", " ").title()


def build_normal_pools(
    species_list: List[dict],
    db_legendaries: set[str],
) -> Dict[int, List[dict]]:
    children_map: Dict[int, List[int]] = defaultdict(list)
    for sp in species_list:
        parent_id = sp.get("evolves_from_species_id")
        if parent_id is not None:
            children_map[int(parent_id)].append(int(sp["id"]))

    pools: Dict[int, List[dict]] = {1: [], 2: [], 3: []}

    for sp in species_list:
        slug = sp["name"].lower()
        if sp.get("is_legendary") or sp.get("is_mythical"):
            continue
        if slug in ULTRA_BEASTS or slug in PARADOX_POKEMON:
            continue
        if slug in db_legendaries or poke_api.clean_poke_api_name(slug) in db_legendaries:
            continue

        default_pokes = sp.get("pokemons") or []
        if not default_pokes:
            continue
        default_poke = default_pokes[0]
        default_slug = default_poke["name"].lower()
        bst = sum(int(s["base_stat"]) for s in default_poke.get("pokemonstats", []))
        types = [t["type"]["name"].capitalize() for t in default_poke.get("pokemontypes", [])]
        type1 = types[0] if len(types) >= 1 else None
        type2 = types[1] if len(types) >= 2 else None

        has_prev = sp.get("evolves_from_species_id") is not None
        has_next = len(children_map.get(int(sp["id"]), [])) > 0

        if not has_prev and has_next:
            # Etapa base que evoluciona
            year = 2 if bst >= 460 else 1
        elif has_prev and has_next:
            # Etapa intermedia (líneas de 3 fases)
            year = 2
        elif not has_prev and not has_next:
            # Single-stage
            if bst <= 445:
                year = 1
            elif bst <= 540:
                year = 2
            else:
                year = 3
        else:
            # Etapa final (has_prev and not has_next)
            if slug in FORCE_YEAR_2_FINAL:
                year = 2
            elif bst <= 450:
                year = 1
            elif bst < 500:
                year = 2
            else:
                year = 3

        display_name = format_display_name(slug, default_slug)
        pools[year].append({
            "pokemon_name": display_name,
            "slug": default_slug,
            "bst": bst,
            "type1": type1,
            "type2": type2,
        })

    for y in (1, 2, 3):
        pools[y].sort(key=lambda item: item["pokemon_name"].casefold())
    return pools


def build_mega_pools(
    species_list: List[dict],
    mega_types: Dict[str, Tuple[Optional[str], Optional[str]]],
) -> Dict[int, List[dict]]:
    base_types_by_slug: Dict[str, Tuple[Optional[str], Optional[str]]] = {}
    for sp in species_list:
        default_pokes = sp.get("pokemons") or []
        if not default_pokes:
            continue
        types = [t["type"]["name"].capitalize() for t in default_pokes[0].get("pokemontypes", [])]
        base_types_by_slug[sp["name"].lower()] = (
            types[0] if len(types) >= 1 else None,
            types[1] if len(types) >= 2 else None,
        )

    def _hydrate(mega_slugs: List[str]) -> List[dict]:
        rows = []
        for slug in sorted(set(mega_slugs)):
            t1, t2 = mega_types.get(slug, (None, None))
            if not t1:
                info = poke_api.get_mega_info(slug)
                if info:
                    base_slug = poke_api.clean_poke_api_name(info["base_name"])
                    t1, t2 = base_types_by_slug.get(base_slug, (None, None))
            rows.append({
                "pokemon_name": slug,
                "slug": slug,
                "type1": t1,
                "type2": t2,
            })
        return rows

    return {
        2: _hydrate(MEGA_YEAR_2),
        3: _hydrate(MEGA_YEAR_3),
    }


def upsert_pool_in_supabase(year: int, auction_type: str, entries: List[dict]) -> str:
    if not database.supabase_client:
        raise RuntimeError("No hay conexión activa a Supabase.")

    title, description = POOL_METADATA[(year, auction_type)]
    existing = (
        database.supabase_client.table("pokemon_pools")
        .select("id")
        .eq("year", year)
        .ilike("auction_type", auction_type)
        .execute()
        .data
        or []
    )

    if existing:
        pool_id = existing[0]["id"]
        database.supabase_client.table("pokemon_pools").update({
            "title": title,
            "description": description,
            "year": year,
            "auction_type": auction_type,
        }).eq("id", pool_id).execute()
        # Eliminar cartas previas para sincronización idempotente
        database.supabase_client.table("pokemon_pool_cards").delete().eq("pool_id", pool_id).execute()
    else:
        inserted = (
            database.supabase_client.table("pokemon_pools")
            .insert({
                "title": title,
                "description": description,
                "year": year,
                "auction_type": auction_type,
            })
            .execute()
            .data
        )
        pool_id = inserted[0]["id"]

    rows = [
        {
            "pool_id": pool_id,
            "pokemon_name": entry["pokemon_name"],
            "qty": 1,
            "type1": entry.get("type1"),
            "type2": entry.get("type2"),
        }
        for entry in entries
    ]

    batch_size = 200
    for i in range(0, len(rows), batch_size):
        database.supabase_client.table("pokemon_pool_cards").insert(rows[i : i + batch_size]).execute()

    return str(pool_id)


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera y sincroniza las pools por año en Supabase.")
    parser.add_argument("--apply", action="store_true", help="Escribe los cambios en Supabase.")
    parser.add_argument("--dry-run", action="store_true", help="Solo muestra el resumen sin escribir en DB.")
    args = parser.parse_args()

    print("[INFO] Consultando especies Gen 1-9 desde PokeAPI GraphQL...")
    species_list = fetch_all_species_from_graphql()
    mega_types = fetch_mega_types_from_graphql()

    db_legendaries = {
        poke_api.clean_poke_api_name(name)
        for name in database.get_legendary_pokemon_from_db()
    }
    print(f"[INFO] Especies cargadas: {len(species_list)} | Legendarios en DB: {len(db_legendaries)}")

    normal_pools = build_normal_pools(species_list, db_legendaries)
    mega_pools = build_mega_pools(species_list, mega_types)

    print("\n=== RESUMEN DE POOLS GENERADAS ===")
    for year in (1, 2, 3):
        entries = normal_pools[year]
        sample = [e["pokemon_name"] for e in entries[:15]]
        print(f"  Año {year} Normal: {len(entries)} Pokémon | Ejemplos: {', '.join(sample)}")
    for year in (2, 3):
        entries = mega_pools[year]
        sample = [e["pokemon_name"] for e in entries[:10]]
        print(f"  Año {year} Mega:   {len(entries)} Megas   | Ejemplos: {', '.join(sample)}")

    # Verificar que no haya solapamiento entre Mega Año 2 y Año 3
    overlap = set(MEGA_YEAR_2) & set(MEGA_YEAR_3)
    if overlap:
        raise RuntimeError(f"Solapamiento detectado entre Mega Año 2 y Año 3: {overlap}")

    if not args.apply:
        print("\n[DRY-RUN] No se realizaron cambios en Supabase. Ejecuta con --apply para sincronizar.")
        return

    print("\n[INFO] Sincronizando pools en Supabase...")
    for year in (1, 2, 3):
        pid = upsert_pool_in_supabase(year, "normal", normal_pools[year])
        print(f"  [OK] Año {year} Normal ({len(normal_pools[year])} cartas) -> pool_id={pid}")
    for year in (2, 3):
        pid = upsert_pool_in_supabase(year, "mega", mega_pools[year])
        print(f"  [OK] Año {year} Mega   ({len(mega_pools[year])} cartas) -> pool_id={pid}")

    print("\n[OK] Sincronización completada exitosamente.")


if __name__ == "__main__":
    main()
