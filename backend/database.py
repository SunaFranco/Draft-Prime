"""
database.py - Conexión a Supabase (PostgreSQL)

Maneja la inicialización del cliente de Supabase usando variables de entorno.
Si no hay credenciales configuradas (desarrollo local sin .env), opera en modo
fallback usando datos en memoria para no romper el flujo de trabajo.
"""

import os
import random
from typing import Optional, Dict, List
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
SUPABASE_PUBLIC_KEY: str = (
    os.getenv("SUPABASE_PUBLISHABLE_KEY", "")
    or os.getenv("SUPABASE_ANON_KEY", "")
    or os.getenv("SUPABASE_KEY", "")
)
SUPABASE_SERVICE_KEY: str = (
    os.getenv("SUPABASE_SECRET_KEY", "")
    or os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
)
# Database writes must use a server-only key once RLS is enabled. Keep the
# legacy key as a development fallback until deployment config is updated.
SUPABASE_KEY: str = SUPABASE_SERVICE_KEY or SUPABASE_PUBLIC_KEY

supabase_client = None

if SUPABASE_URL and SUPABASE_KEY:
    try:
        from supabase import create_client, Client
        supabase_client: Optional[Client] = create_client(SUPABASE_URL, SUPABASE_KEY)
        print("[OK] Conexion con Supabase inicializada correctamente.")
    except Exception as e:
        print(f"[WARNING] Error al conectar con Supabase: {e}. Se usara el almacenamiento local en memoria.")
else:
    print("[INFO] No se detectaron SUPABASE_URL y SUPABASE_KEY. Operando en modo fallback (Memoria Local).")


def _fetch_all_cube_cards(cube_id: str) -> List[str]:
    """Obtiene todas las cartas de un cubo desde Supabase paginando para soportar cubos grandes (>1000 cartas)."""
    if not supabase_client:
        return []

    cards: List[str] = []
    batch_size = 1000
    start = 0
    while True:
        res = (
            supabase_client.table("cube_cards")
            .select("card_name, qty")
            .eq("cube_id", cube_id)
            .range(start, start + batch_size - 1)
            .execute()
        )
        data = res.data or []
        for card in data:
            qty = card.get("qty", 1) or 1
            cards.extend([card["card_name"]] * qty)
        if len(data) < batch_size:
            break
        start += batch_size

    return cards


def get_all_cubes() -> List[dict]:
    """Obtiene todos los cubes desde Supabase."""
    if not supabase_client:
        return []

    try:
        res = supabase_client.table("cubes").select("*, cube_cards(card_name, qty)").execute()
        if res.data:
            processed = []
            for item in res.data:
                cid = str(item["id"])
                embedded = item.get("cube_cards", [])
                if len(embedded) >= 1000:
                    cards = _fetch_all_cube_cards(cid)
                else:
                    cards = []
                    for card in embedded:
                        cards.extend([card["card_name"]] * (card.get("qty", 1) or 1))
                processed.append({
                    "id": cid,
                    "title": item["title"],
                    "description": item.get("description", ""),
                    "author": item.get("author", "Anon"),
                    "is_public": item.get("is_public", True),
                    "cards": cards
                })
            return processed
    except Exception as e:
        print(f"[WARNING] Error consultando Supabase: {e}")

    return []


def get_cube_by_id(cube_id: str) -> Optional[dict]:
    """Obtiene un cube por su ID o título desde Supabase."""
    if not supabase_client:
        return None

    import uuid
    is_uuid = False
    try:
        uuid.UUID(str(cube_id))
        is_uuid = True
    except (ValueError, AttributeError):
        is_uuid = False

    try:
        if is_uuid:
            res = supabase_client.table("cubes").select("*, cube_cards(card_name, qty)").eq("id", cube_id).execute()
        else:
            res = supabase_client.table("cubes").select("*, cube_cards(card_name, qty)").ilike("title", str(cube_id)).execute()

        if res.data and len(res.data) > 0:
            item = res.data[0]
            cid = str(item["id"])
            embedded = item.get("cube_cards", [])
            if len(embedded) >= 1000:
                cards = _fetch_all_cube_cards(cid)
            else:
                cards = []
                for card in embedded:
                    cards.extend([card["card_name"]] * (card.get("qty", 1) or 1))

            return {
                "id": cid,
                "title": item["title"],
                "description": item.get("description", ""),
                "author": item.get("author", "Anon"),
                "is_public": item.get("is_public", True),
                "cards": cards
            }
    except Exception as e:
        print(f"[WARNING] Error al obtener Cube {cube_id} de Supabase: {e}")

    return None


def get_cube_packs_by_cube_id(cube_id: str) -> List[dict]:
    """Obtiene los sobres temáticos asociados a un Cube desde Supabase."""
    if not supabase_client or not cube_id:
        return []

    import uuid
    try:
        uuid.UUID(str(cube_id))
    except (ValueError, AttributeError):
        return []

    try:
        res = (
            supabase_client.table("cube_packs")
            .select("id, slug, name, description, cover_card, accent_color, sort_order, cube_pack_cards(card_name)")
            .eq("cube_id", str(cube_id))
            .order("sort_order")
            .execute()
        )
        packs: List[dict] = []
        for item in res.data or []:
            cards = [
                row["card_name"]
                for row in (item.get("cube_pack_cards") or [])
                if row.get("card_name")
            ]
            packs.append({
                "id": str(item["id"]),
                "slug": item.get("slug") or str(item["id"]),
                "name": item["name"],
                "description": item.get("description", ""),
                "cover_card": item.get("cover_card", ""),
                "accent_color": item.get("accent_color") or "#f59e0b",
                "sort_order": item.get("sort_order", 0) or 0,
                "cards": cards,
            })
        return packs
    except Exception as e:
        print(f"[INFO] No se pudieron cargar sobres temáticos de Supabase para cube {cube_id}: {e}")
        return []


def create_new_cube(title: str, description: str, cards: List[str], author: str = "Anon") -> dict:
    """Crea un nuevo cube en Supabase."""
    if not supabase_client:
        raise RuntimeError("No hay cliente de Supabase inicializado.")

    try:
        cube_res = supabase_client.table("cubes").insert({
            "title": title,
            "description": description,
            "author": author
        }).execute()

        if cube_res.data and len(cube_res.data) > 0:
            created_cube = cube_res.data[0]
            new_id = created_cube["id"]

            card_counts: Dict[str, int] = {}
            for card in cards:
                card_counts[card] = card_counts.get(card, 0) + 1

            cards_to_insert = [
                {"cube_id": new_id, "card_name": card_name, "qty": qty}
                for card_name, qty in card_counts.items()
            ]

            if cards_to_insert:
                supabase_client.table("cube_cards").insert(cards_to_insert).execute()

            return {
                "id": str(new_id),
                "title": title,
                "description": description,
                "author": author,
                "cards": cards
            }
    except Exception as e:
        raise RuntimeError(f"Error guardando Cube en Supabase: {e}") from e

    raise RuntimeError("No se pudo crear el cube en Supabase.")


from collections import OrderedDict

MAX_MEMORY_SESSIONS = 50
MEMORY_GAME_SESSIONS: OrderedDict[str, dict] = OrderedDict()


def save_full_session(session: dict) -> None:
    """Guarda la estructura completa de una sesión en Supabase y caché local."""
    session_id = session.get("id")
    if not session_id:
        return

    mode = session.get("mode") or "lobby"

    # Preparar copia sin referencias de sockets
    clean_players = [
        {
            "username": p["username"],
            "display_name": p.get("display_name", p["username"]),
            "avatar_key": p.get("avatar_key", "avatar_01"),
            "user_id": p.get("user_id"),
            "is_admin": p.get("is_admin", False),
            "ready": p.get("ready", False),
            "connected": False,  # Al persistir, el socket se reconectará después
        }
        for p in session.get("players", [])
    ]

    session_payload = {
        "id": session_id,
        "name": session.get("name"),
        "host": session.get("host"),
        "created_by": session.get("created_by"),
        "status": session.get("status", "active"),
        "finish_type": session.get("finish_type"),
        "finished_at": session.get("finished_at"),
        "players": clean_players,
        "max_players": session.get("max_players", 4),
        "started": session.get("started", False),
        "created_at": session.get("created_at"),
        "created_ts": session.get("created_ts"),
        "last_activity": session.get("last_activity"),
        "mode": mode,
        "mode_config": session.get("mode_config"),
    }

    if "subasta" in session:
        session_payload["subasta"] = session["subasta"]
    if "draft" in session:
        session_payload["draft"] = session["draft"]

    if session_id in MEMORY_GAME_SESSIONS:
        MEMORY_GAME_SESSIONS.move_to_end(session_id)
    elif len(MEMORY_GAME_SESSIONS) >= MAX_MEMORY_SESSIONS:
        MEMORY_GAME_SESSIONS.popitem(last=False)

    MEMORY_GAME_SESSIONS[session_id] = session_payload

    if supabase_client:
        try:
            supabase_client.table("game_sessions").upsert({
                "session_id": session_id,
                "mode": mode,
                "state_data": session_payload,
                "created_by": session.get("created_by"),
                "status": session.get("status", "active"),
                "finish_type": session.get("finish_type"),
                "finished_at": session.get("finished_at"),
            }).execute()
        except Exception as e:
            print(f"[WARNING] Error guardando sesión {session_id} en Supabase: {e}")


def get_full_session(session_id: str) -> Optional[dict]:
    """Recupera la sesión completa desde Supabase o memoria local."""
    raw_data = None
    if session_id in MEMORY_GAME_SESSIONS:
        MEMORY_GAME_SESSIONS.move_to_end(session_id)
        raw_data = MEMORY_GAME_SESSIONS[session_id]

    if not raw_data and supabase_client:
        try:
            res = supabase_client.table("game_sessions").select("mode, state_data").eq("session_id", session_id).execute()
            if res.data and len(res.data) > 0:
                row = res.data[0]
                raw_data = row.get("state_data")
                mode = row.get("mode")
                if raw_data:
                    # Soporte retrocompatible si solo se guardó subasta_state
                    if "players" not in raw_data and isinstance(raw_data, dict) and "player_order" in raw_data:
                        order = raw_data.get("player_order", [])
                        raw_data = {
                            "id": session_id,
                            "host": order[0] if order else "Host",
                            "players": [{"username": u, "ready": True, "connected": False} for u in order],
                            "max_players": 4,
                            "started": True,
                            "mode": mode or "subasta_pokemon",
                            "subasta": raw_data,
                        }
                    if len(MEMORY_GAME_SESSIONS) >= MAX_MEMORY_SESSIONS:
                        MEMORY_GAME_SESSIONS.popitem(last=False)
                    MEMORY_GAME_SESSIONS[session_id] = raw_data
        except Exception as e:
            print(f"[WARNING] Error recuperando sesión {session_id} desde Supabase: {e}")

    if raw_data and isinstance(raw_data, dict):
        return dict(raw_data)

    return None


def save_game_session(session_id: str, mode: str, state_data: dict) -> None:
    """Guarda o actualiza el estado de una partida en Supabase o en memoria local."""
    try:
        from backend.services.session_manager import sessions
        session = sessions.get(session_id)
        if session:
            if mode == "subasta_pokemon":
                session["subasta"] = state_data
            elif mode == "cube_draft_yugioh":
                session["draft"] = state_data
            else:
                session[mode] = state_data
            save_full_session(session)
            return
    except Exception:
        pass

    if session_id in MEMORY_GAME_SESSIONS:
        MEMORY_GAME_SESSIONS.move_to_end(session_id)
    elif len(MEMORY_GAME_SESSIONS) >= MAX_MEMORY_SESSIONS:
        MEMORY_GAME_SESSIONS.popitem(last=False)

    MEMORY_GAME_SESSIONS[session_id] = state_data

    if supabase_client:
        try:
            supabase_client.table("game_sessions").upsert({
                "session_id": session_id,
                "mode": mode,
                "state_data": state_data
            }).execute()
        except Exception as e:
            print(f"[WARNING] Error guardando estado de partida {session_id} en Supabase: {e}")


def get_game_session(session_id: str) -> Optional[dict]:
    """Obtiene el estado guardado de una partida desde Supabase o memoria local."""
    if session_id in MEMORY_GAME_SESSIONS:
        MEMORY_GAME_SESSIONS.move_to_end(session_id)
        return MEMORY_GAME_SESSIONS[session_id]

    if supabase_client:
        try:
            res = supabase_client.table("game_sessions").select("state_data").eq("session_id", session_id).execute()
            if res.data and len(res.data) > 0:
                data = res.data[0].get("state_data")
                if data:
                    if len(MEMORY_GAME_SESSIONS) >= MAX_MEMORY_SESSIONS:
                        MEMORY_GAME_SESSIONS.popitem(last=False)
                    MEMORY_GAME_SESSIONS[session_id] = data
                    return data
        except Exception as e:
            print(f"[WARNING] Error cargando partida {session_id} desde Supabase: {e}")

    return None


def delete_game_session(session_id: str) -> None:
    """Elimina una sesión de la memoria local."""
    MEMORY_GAME_SESSIONS.pop(session_id, None)


def get_legendary_pokemon_from_db() -> List[str]:
    """Obtiene los nombres de Pokémon legendarios desde la tabla dedicada de Supabase."""
    if not supabase_client:
        return []

    try:
        res = supabase_client.table("legendarios").select("nombre").execute()
        names = [row["nombre"] for row in res.data or [] if row.get("nombre")]
        if names:
            print(f"[OK] [SUPABASE] Se obtuvieron {len(names)} Pokémon desde la tabla 'legendarios'.")
        return names
    except Exception as e:
        print(f"[WARNING] Error consultando la tabla 'legendarios' en Supabase: {e}")
        return []


def get_pokemon_pools_from_db(year: Optional[int] = None, auction_type: Optional[str] = None) -> List[str]:
    """Obtiene la lista de nombres de Pokémon desde la base de datos filtrada por año y tipo de subasta."""
    if not supabase_client:
        print("[INFO] [SUPABASE] Sin cliente de Supabase (sin SUPABASE_URL / KEY). Usando pool local.")
        return []

    clean_type = auction_type.strip().lower() if auction_type else None

    if clean_type == "legendary":
        names = get_legendary_pokemon_from_db()
        if names:
            return names

    def _fetch_from_pokemon_pools(pool_year: Optional[int]) -> List[str]:
        query = supabase_client.table("pokemon_pools").select("id, year, auction_type, pokemon_pool_cards(pokemon_name, qty)")
        if pool_year is not None:
            query = query.eq("year", pool_year)
        if clean_type:
            query = query.ilike("auction_type", clean_type)

        res = query.execute()
        names: List[str] = []
        for pool_item in res.data or []:
            for card in pool_item.get("pokemon_pool_cards", []):
                if card.get("pokemon_name"):
                    names.extend([card["pokemon_name"]] * (card.get("qty", 1) or 1))
        return names

    try:
        names = _fetch_from_pokemon_pools(year)
        if names:
            print(f"[OK] [SUPABASE] Se obtuvieron {len(names)} Pokémon de la DB (Año={year}, Tipo='{clean_type}').")
            return names

        # Si se piden Megas en Año 1 (config personalizada), preferir la pool estándar de Año 2
        if clean_type == "mega" and year == 1:
            names_y2 = _fetch_from_pokemon_pools(2)
            if names_y2:
                print(f"[OK] [SUPABASE FALLBACK] Obtenidos {len(names_y2)} Megas del Año 2 para Año 1.")
                return names_y2

        # Fallback general dentro de pokemon_pools respetando el auction_type
        if clean_type and year is not None:
            names_fallback = _fetch_from_pokemon_pools(None)
            if names_fallback:
                print(f"[OK] [SUPABASE FALLBACK] Obtenidos {len(names_fallback)} Pokémon de tipo '{clean_type}' en la DB.")
                return names_fallback

    except Exception as e:
        print(f"[WARNING] Error consultando pokemon_pools en Supabase: {e}")

    # Fallback legado para megas si aún no existen pools de megas por año en pokemon_pools
    if clean_type == "mega":
        try:
            res_mega = supabase_client.table("mega_pokemon").select("name").execute()
            if res_mega.data and len(res_mega.data) > 0:
                names = [row["name"] for row in res_mega.data if row.get("name")]
                if names:
                    print(f"[OK] [SUPABASE FALLBACK] Se obtuvieron {len(names)} Megas desde la tabla 'mega_pokemon'.")
                    return names
        except Exception:
            pass

    return []


def get_fusion_pokemon_from_db(year: Optional[int] = None) -> List[dict]:
    """Lista Pokémon de pools normales (con su año) y legendarias con sus tipos persistidos."""
    if not supabase_client:
        return []

    candidates: List[dict] = []
    try:
        query = (
            supabase_client.table("pokemon_pools")
            .select("year, auction_type, pokemon_pool_cards(pokemon_name, qty, type1, type2)")
        )
        if year is not None:
            query = query.eq("year", int(year))
        pools = query.execute()
        for pool in pools.data or []:
            tier = str(pool.get("auction_type", "")).strip().lower()
            if tier not in ("normal", "legendary"):
                continue
            pool_year = int(pool["year"]) if pool.get("year") is not None else None
            for card in pool.get("pokemon_pool_cards", []) or []:
                if card.get("pokemon_name"):
                    candidates.append({
                        "name": card["pokemon_name"],
                        "type1": card.get("type1"),
                        "type2": card.get("type2"),
                        "tier": tier,
                        "year": pool_year,
                    })
    except Exception as error:
        print(f"[WARNING] No se pudieron consultar tipos de pokemon_pool_cards: {error}")

    try:
        legendary = supabase_client.table("legendarios").select("nombre, type1, type2").execute()
        candidates.extend({
            "name": row["nombre"],
            "type1": row.get("type1"),
            "type2": row.get("type2"),
            "tier": "legendary",
            "year": None,
        } for row in legendary.data or [] if row.get("nombre"))
    except Exception as error:
        print(f"[WARNING] No se pudieron consultar tipos de legendarios: {error}")

    # Conservar una entrada por (especie, año) — legendarios prevalecen sobre duplicados.
    unique = {}
    for candidate in candidates:
        key = (str(candidate["name"]).casefold(), candidate.get("year"))
        previous = unique.get(key)
        if previous is None or candidate["tier"] == "legendary":
            unique[key] = candidate
    return list(unique.values())


def remove_pokemon_from_db(
    pokemon_name: str, year: Optional[int] = None, auction_type: Optional[str] = None
) -> bool:
    """Elimina una carta Pokémon inválida del pool de subasta correspondiente."""
    if not supabase_client:
        return False

    clean_type = auction_type.strip().lower() if auction_type else None
    if clean_type == "legendary":
        try:
            response = (
                supabase_client.table("legendarios")
                .delete(returning="representation")
                .eq("nombre", pokemon_name)
                .execute()
            )
            if response.data:
                return True
        except Exception as error:
            print(f"[WARNING] No se pudo eliminar '{pokemon_name}' de 'legendarios': {error}")

    deleted = False
    try:
        query = (
            supabase_client.table("pokemon_pools")
            .select("id, year, auction_type, pokemon_pool_cards(id, pokemon_name)")
        )
        if year is not None:
            query = query.eq("year", year)
        if clean_type:
            query = query.ilike("auction_type", clean_type)

        pools = query.execute().data or []
        if not pools and year is not None:
            fallback_query = (
                supabase_client.table("pokemon_pools")
                .select("id, year, auction_type, pokemon_pool_cards(id, pokemon_name)")
            )
            if clean_type:
                fallback_query = fallback_query.ilike("auction_type", clean_type)
            pools = fallback_query.execute().data or []

        for pool in pools:
            for card in pool.get("pokemon_pool_cards") or []:
                card_name = card.get("pokemon_name")
                if not card_name or card_name.casefold() != pokemon_name.casefold():
                    continue
                response = (
                    supabase_client.table("pokemon_pool_cards")
                    .delete(returning="representation")
                    .eq("id", card["id"])
                    .execute()
                )
                deleted = deleted or bool(response.data)
    except Exception as error:
        print(f"[WARNING] No se pudo eliminar '{pokemon_name}' de 'pokemon_pools': {error}")

    if clean_type == "mega" and not deleted:
        try:
            response = (
                supabase_client.table("mega_pokemon")
                .delete(returning="representation")
                .eq("name", pokemon_name)
                .execute()
            )
            if response.data:
                return True
        except Exception:
            pass

    return deleted


def get_random_pokemon_from_db(year: Optional[int] = None, auction_type: Optional[str] = None) -> Optional[str]:
    """Obtiene un único Pokémon aleatorio sin cargar completa la pool en memoria."""
    if not supabase_client:
        return None

    clean_type = auction_type.strip().lower() if auction_type else None

    if clean_type == "legendary":
        names = get_legendary_pokemon_from_db()
        if names:
            return random.choice(names)

    def choose_from_pools(pool_year: Optional[int]) -> Optional[str]:
        query = supabase_client.table("pokemon_pools").select("id, pokemon_pool_cards(count)")
        if pool_year is not None:
            query = query.eq("year", pool_year)
        if clean_type:
            query = query.ilike("auction_type", clean_type)

        pool_res = query.execute()
        pool_sizes = []
        for pool in pool_res.data or []:
            counts = pool.get("pokemon_pool_cards") or []
            card_count = counts[0].get("count", 0) if counts else 0
            if card_count:
                pool_sizes.append((pool["id"], card_count))

        total_cards = sum(size for _, size in pool_sizes)
        if not total_cards:
            return None

        selected_index = random.randrange(total_cards)
        for pool_id, card_count in pool_sizes:
            if selected_index < card_count:
                card_res = (
                    supabase_client.table("pokemon_pools")
                    .select("pokemon_pool_cards(pokemon_name)")
                    .eq("id", pool_id)
                    .range(0, 0)
                    .range(selected_index, selected_index, foreign_table="pokemon_pool_cards")
                    .execute()
                )
                if card_res.data:
                    cards = card_res.data[0].get("pokemon_pool_cards") or []
                    if cards:
                        return cards[0].get("pokemon_name")
                return None
            selected_index -= card_count
        return None

    try:
        chosen = choose_from_pools(year)
        if chosen:
            return chosen
        if clean_type == "mega" and year == 1:
            chosen_y2 = choose_from_pools(2)
            if chosen_y2:
                return chosen_y2
        if clean_type and year is not None:
            chosen_any = choose_from_pools(None)
            if chosen_any:
                return chosen_any
    except Exception as e:
        print(f"[WARNING] Error eligiendo Pokémon aleatorio desde Supabase: {e}")

    # Fallback legado para megas si pokemon_pools aún no tiene pools de mega por año
    if clean_type == "mega":
        try:
            count_res = supabase_client.table("mega_pokemon").select("name", count="exact", head=True).execute()
            if count_res.count:
                index = random.randrange(count_res.count)
                res = supabase_client.table("mega_pokemon").select("name").range(index, index).execute()
                if res.data:
                    return res.data[0].get("name")
        except Exception:
            pass

    return None


def get_items_by_zone_from_db(zone: str) -> List[str]:
    """Obtiene los nombres de items asociados a una zona directamente desde Supabase."""
    if not supabase_client:
        return []

    try:
        res = supabase_client.table("items").select("name").eq("zone", zone).execute()
        return [row["name"] for row in (res.data or []) if row.get("name")]
    except Exception as e:
        print(f"[WARNING] Error consultando items de la zona '{zone}' en Supabase: {e}")
        return []


# ==============================================================================
# MÓDULO PVE: Persistencia de Batallas en Supabase (con fallback local)
# ==============================================================================

PVE_BATTLES_LOCAL: Dict[str, dict] = {}


def create_pve_battle(battle_id: str, user_id: Optional[str], preset_id: str, state: dict) -> dict:
    """Crea una nueva partida PVE en Supabase (tabla 'pve_battles') o memoria local."""
    record = {
        "id": battle_id,
        "user_id": user_id,
        "preset_id": preset_id,
        "status": "in_progress",
        "turn_number": 1,
        "state": state,
    }

    if supabase_client:
        try:
            res = supabase_client.table("pve_battles").insert(record).execute()
            if res.data:
                return res.data[0]
        except Exception as e:
            print(f"[PVE SUPABASE] Tabla 'pve_battles' no encontrada o error al insertar ({e}). Usando fallback en memoria.")

    PVE_BATTLES_LOCAL[battle_id] = record
    return record


def get_pve_battle(battle_id: str) -> Optional[dict]:
    """Obtiene el estado de una batalla PVE por su ID."""
    if supabase_client:
        try:
            res = supabase_client.table("pve_battles").select("*").eq("id", battle_id).execute()
            if res.data:
                return res.data[0]
        except Exception as e:
            print(f"[PVE SUPABASE] Error consultando 'pve_battles' ({e}). Usando fallback en memoria.")

    return PVE_BATTLES_LOCAL.get(battle_id)


def update_pve_battle(battle_id: str, state: dict, status: str, turn_number: int) -> bool:
    """Actualiza el estado JSONB y turno de una batalla PVE."""
    update_data = {
        "state": state,
        "status": status,
        "turn_number": turn_number,
    }

    if supabase_client:
        try:
            res = supabase_client.table("pve_battles").update(update_data).eq("id", battle_id).execute()
            if res.data:
                return True
        except Exception as e:
            print(f"[PVE SUPABASE] Error actualizando 'pve_battles' ({e}). Usando fallback en memoria.")

    if battle_id in PVE_BATTLES_LOCAL:
        PVE_BATTLES_LOCAL[battle_id].update(update_data)
        return True

    return False


# ==============================================================================
# CATÁLOGO DINÁMICO DE MOVIMIENTOS: Tabla 'pokemon_moves' en Supabase
# ==============================================================================

POKEMON_MOVES_LOCAL: Dict[str, dict] = {}
MAX_MOVES_LOCAL_CACHE = 400


def get_pokemon_move_from_db(slug: str) -> Optional[dict]:
    """
    Verifica si un movimiento ya existe en la tabla 'pokemon_moves' de Supabase
    (usando caché ligera en memoria para evitar consultas repetidas).
    """
    clean_slug = slug.strip().lower()
    if clean_slug in POKEMON_MOVES_LOCAL:
        return POKEMON_MOVES_LOCAL[clean_slug]

    if supabase_client:
        try:
            res = supabase_client.table("pokemon_moves").select("*").eq("slug", clean_slug).limit(1).execute()
            if res.data:
                record = res.data[0]
                if len(POKEMON_MOVES_LOCAL) >= MAX_MOVES_LOCAL_CACHE:
                    POKEMON_MOVES_LOCAL.pop(next(iter(POKEMON_MOVES_LOCAL)), None)
                POKEMON_MOVES_LOCAL[clean_slug] = record
                return record
        except Exception as e:
            print(f"[MOVES DB] Error consultando 'pokemon_moves' para '{clean_slug}': {e}")

    return None


def save_pokemon_move_to_db(move_data: dict) -> dict:
    """
    Agrega un movimiento con sus datos de combate a la tabla 'pokemon_moves' en Supabase
    si no existía previamente.
    """
    clean_slug = str(move_data.get("slug") or move_data.get("id") or "").strip().lower()
    effect_keys = (
        "never_miss", "heal_fraction", "crit_ratio", "multi_hit",
        "boosts", "self_boosts", "target_status", "volatile_status",
        "secondary", "weather", "terrain", "pseudo_weather",
        "side_condition", "hazard_clear", "self_switch", "force_switch",
        "override_defensive_stat", "override_offensive_stat",
        "must_recharge", "makes_contact", "name_es", "desc_es",
    )
    effect_data = move_data.get("effect_data") if isinstance(move_data.get("effect_data"), dict) else {}
    for k in effect_keys:
        if k in move_data and move_data[k] not in (None, False, 0, 0.0, 1):
            effect_data[k] = move_data[k]
        elif k == "crit_ratio" and move_data.get("crit_ratio", 1) > 1:
            effect_data[k] = move_data["crit_ratio"]

    base_record = {
        "slug": clean_slug,
        "name": str(move_data.get("name", clean_slug.replace("-", " ").title())),
        "type": str(move_data.get("type", "Normal")).capitalize(),
        "category": str(move_data.get("category", "physical")).lower(),
        "base_power": int(move_data.get("base_power", 0) or 0),
        "accuracy": float(move_data.get("accuracy", 1.0) if move_data.get("accuracy") is not None else 1.0),
        "priority": int(move_data.get("priority", 0) or 0),
        "pp": int(move_data.get("pp", 15) or 15),
        "drain_percent": float(move_data.get("drain_percent", 0.0) or 0.0),
        "recoil_percent": float(move_data.get("recoil_percent", 0.0) or 0.0),
    }
    full_record = {**base_record, "effect_data": effect_data}

    if supabase_client:
        try:
            res = supabase_client.table("pokemon_moves").upsert(full_record, on_conflict="slug").execute()
            if res.data:
                full_record = {**full_record, **res.data[0]}
        except Exception:
            try:
                res = supabase_client.table("pokemon_moves").upsert(base_record, on_conflict="slug").execute()
                if res.data:
                    full_record = {**res.data[0], "effect_data": effect_data}
            except Exception as e:
                print(f"[MOVES DB] Tabla 'pokemon_moves' no disponible o error al insertar '{clean_slug}': {e}")

    if len(POKEMON_MOVES_LOCAL) >= MAX_MOVES_LOCAL_CACHE:
        POKEMON_MOVES_LOCAL.pop(next(iter(POKEMON_MOVES_LOCAL)), None)
    POKEMON_MOVES_LOCAL[clean_slug] = full_record
    return full_record


