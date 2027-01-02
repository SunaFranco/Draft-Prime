from unittest.mock import MagicMock

from backend import database
from backend.modes.subasta_pokemon import poke_api


class _FakeResponse:
    def __init__(self, data=None, count=None):
        self.data = data if data is not None else []
        self.count = count


class _FakeQuery:
    def __init__(self, table_name, store):
        self.table_name = table_name
        self.store = store
        self.filters = {}
        self.select_expr = ""
        self.range_bounds = None
        self.foreign_range_bounds = None

    def select(self, expr, count=None, head=False):
        self.select_expr = expr
        self.count_mode = count
        self.head_mode = head
        return self

    def eq(self, col, val):
        self.filters[("eq", col)] = val
        return self

    def ilike(self, col, val):
        self.filters[("ilike", col)] = str(val).lower()
        return self

    def range(self, start, end, foreign_table=None):
        if foreign_table:
            self.foreign_range_bounds = (start, end)
        else:
            self.range_bounds = (start, end)
        return self

    def execute(self):
        if self.table_name == "legendarios":
            return _FakeResponse([{"nombre": n} for n in self.store.get("legendarios", [])])

        if self.table_name == "mega_pokemon":
            megas = self.store.get("mega_pokemon", [])
            if getattr(self, "head_mode", False):
                return _FakeResponse([], count=len(megas))
            if self.range_bounds:
                start, end = self.range_bounds
                return _FakeResponse([{"name": n} for n in megas[start : end + 1]])
            return _FakeResponse([{"name": n} for n in megas])

        if self.table_name == "pokemon_pools":
            pools = list(self.store.get("pokemon_pools", []))
            if ("eq", "id") in self.filters:
                pools = [p for p in pools if p["id"] == self.filters[("eq", "id")]]
            if ("eq", "year") in self.filters:
                pools = [p for p in pools if p["year"] == self.filters[("eq", "year")]]
            if ("ilike", "auction_type") in self.filters:
                target = self.filters[("ilike", "auction_type")]
                pools = [p for p in pools if p["auction_type"].lower() == target]

            if "pokemon_pool_cards(count)" in self.select_expr:
                return _FakeResponse([
                    {"id": p["id"], "pokemon_pool_cards": [{"count": len(p["cards"])}]}
                    for p in pools
                ])

            result = []
            for p in pools:
                cards = [{"pokemon_name": c, "qty": 1} for c in p["cards"]]
                if self.foreign_range_bounds:
                    start, end = self.foreign_range_bounds
                    cards = cards[start : end + 1]
                result.append({
                    "id": p["id"],
                    "year": p["year"],
                    "auction_type": p["auction_type"],
                    "pokemon_pool_cards": cards,
                })
            return _FakeResponse(result)

        return _FakeResponse([])


class _FakeSupabase:
    def __init__(self, store):
        self.store = store

    def table(self, name):
        return _FakeQuery(name, self.store)


def test_yearly_pools_db_resolution(monkeypatch):
    fake_store = {
        "pokemon_pools": [
            {"id": "p1", "year": 1, "auction_type": "normal", "cards": ["Charmander", "Butterfree"]},
            {"id": "p2", "year": 2, "auction_type": "normal", "cards": ["Charmeleon", "Lapras"]},
            {"id": "p3", "year": 3, "auction_type": "normal", "cards": ["Charizard", "Garchomp"]},
            {"id": "m2", "year": 2, "auction_type": "mega", "cards": ["beedrill-mega", "pidgeot-mega"]},
            {"id": "m3", "year": 3, "auction_type": "mega", "cards": ["gengar-mega", "salamence-mega"]},
        ],
        "mega_pokemon": ["legacy-mega"],
        "legendarios": ["Mewtwo", "Arceus"],
    }
    monkeypatch.setattr(database, "supabase_client", _FakeSupabase(fake_store))

    assert database.get_pokemon_pools_from_db(year=1, auction_type="normal") == ["Charmander", "Butterfree"]
    assert database.get_pokemon_pools_from_db(year=2, auction_type="normal") == ["Charmeleon", "Lapras"]
    assert database.get_pokemon_pools_from_db(year=3, auction_type="normal") == ["Charizard", "Garchomp"]

    # Mega por año prioriza pokemon_pools sobre la tabla legada mega_pokemon
    assert database.get_pokemon_pools_from_db(year=2, auction_type="mega") == ["beedrill-mega", "pidgeot-mega"]
    assert database.get_pokemon_pools_from_db(year=3, auction_type="mega") == ["gengar-mega", "salamence-mega"]
    # Año 1 con mega personalizada cae en Mega Año 2 (estándar)
    assert database.get_pokemon_pools_from_db(year=1, auction_type="mega") == ["beedrill-mega", "pidgeot-mega"]

    # Random también respeta año y tier
    assert database.get_random_pokemon_from_db(year=1, auction_type="normal") in {"Charmander", "Butterfree"}
    assert database.get_random_pokemon_from_db(year=2, auction_type="mega") in {"beedrill-mega", "pidgeot-mega"}
    assert database.get_random_pokemon_from_db(year=3, auction_type="mega") in {"gengar-mega", "salamence-mega"}
    assert database.get_random_pokemon_from_db(year=1, auction_type="mega") in {"beedrill-mega", "pidgeot-mega"}
    assert database.get_random_pokemon_from_db(year=3, auction_type="legendary") in {"Mewtwo", "Arceus"}


def test_mega_falls_back_to_legacy_table_when_no_yearly_mega_pools(monkeypatch):
    fake_store = {
        "pokemon_pools": [
            {"id": "p1", "year": 1, "auction_type": "normal", "cards": ["Charmander"]},
        ],
        "mega_pokemon": ["legacy-mega"],
        "legendarios": [],
    }
    monkeypatch.setattr(database, "supabase_client", _FakeSupabase(fake_store))

    assert database.get_pokemon_pools_from_db(year=2, auction_type="mega") == ["legacy-mega"]
    assert database.get_random_pokemon_from_db(year=2, auction_type="mega") == "legacy-mega"


def test_local_sample_pools_by_year():
    y1 = poke_api.get_local_sample_pool("normal", 1)
    y2 = poke_api.get_local_sample_pool("normal", 2)
    y3 = poke_api.get_local_sample_pool("normal", 3)
    assert "charmander" in y1
    assert "charmeleon" in y2
    assert "charizard" in y3

    m2 = poke_api.get_local_sample_pool("mega", 2)
    m3 = poke_api.get_local_sample_pool("mega", 3)
    m1 = poke_api.get_local_sample_pool("mega", 1)
    assert m1 == m2
    assert "beedrill-mega" in m2
    assert "gengar-mega" in m3


def test_gendered_slugs_resolution():
    assert poke_api.get_male_pokemon_slug("Frillish") == "frillish-male"
    assert poke_api.get_male_pokemon_slug("Basculegion") == "basculegion-male"
    assert poke_api.get_male_pokemon_slug("Pyroar") == "pyroar-male"


def test_auction_no_repeat_pokemon_and_exhaustion_fallback(monkeypatch):
    fake_store = {
        "pokemon_pools": [
            {"id": "p1", "year": 1, "auction_type": "normal", "cards": ["Vulpix", "Charmander"]},
            {"id": "m3", "year": 3, "auction_type": "mega", "cards": ["charizard-mega-x", "charizard-mega-y"]},
        ],
        "mega_pokemon": [],
        "legendarios": [],
    }
    monkeypatch.setattr(database, "supabase_client", _FakeSupabase(fake_store))
    monkeypatch.setattr(poke_api, "get_random_pokemon_form_choice", lambda name: name)
    monkeypatch.setattr(
        poke_api,
        "fetch_pokemon_data",
        lambda name, level_cap=20: {
            "name": name,
            "base_species": name,
            "is_mega": "-mega" in name.lower(),
            "types": ["Fire"],
            "primary_type": "Fire",
            "ability": "Blaze",
            "nature": "Hardy",
            "level": level_cap,
        },
    )

    # Excluir "Vulpix Alola" también excluye la entrada base "Vulpix"
    picked = poke_api.get_random_pokemon_from_tier(
        tier="normal", year=1, level_cap=20, excluded_names=["Vulpix Alola"]
    )
    assert picked["name"] == "Charmander"

    # En megas, excluir Charizard Mega X deja salir Charizard Mega Y
    picked_mega = poke_api.get_random_pokemon_from_tier(
        tier="mega", year=3, level_cap=100, excluded_names=["Charizard Mega X"]
    )
    assert picked_mega["name"] == "charizard-mega-y"

    # Si se agota toda la pool, rehabilita en lugar de lanzar error
    picked_exhausted = poke_api.get_random_pokemon_from_tier(
        tier="normal", year=1, level_cap=20, excluded_names=["Vulpix", "Charmander"]
    )
    assert picked_exhausted["name"] in {"Vulpix", "Charmander"}


def test_fusion_preview_respects_year_and_lists_future_years():
    from backend.modes.subasta_pokemon.handler import build_fusion_preview

    candidates = [
        {"name": "Gible", "type1": "Dragon", "type2": "Ground", "tier": "normal", "year": 1},
        {"name": "Gabite", "type1": "Dragon", "type2": "Ground", "tier": "normal", "year": 2},
        {"name": "Garchomp", "type1": "Dragon", "type2": "Ground", "tier": "normal", "year": 3},
        {"name": "Zygarde", "type1": "Dragon", "type2": "Ground", "tier": "legendary", "year": None},
    ]
    poke_a = {"types": ["Dragon"], "acquisition_tier": "normal"}
    poke_b = {"types": ["Ground"], "acquisition_tier": "normal"}

    p1 = build_fusion_preview(poke_a, poke_b, candidates, current_year=1)
    assert [e["name"] for e in p1["pokemon"]] == ["Gible", "Zygarde"]
    assert [(e["name"], e["year"]) for e in p1["future_pokemon"]] == [("Gabite", 2), ("Garchomp", 3)]

    p2 = build_fusion_preview(poke_a, poke_b, candidates, current_year=2)
    assert [e["name"] for e in p2["pokemon"]] == ["Gabite", "Zygarde"]
    assert [(e["name"], e["year"]) for e in p2["future_pokemon"]] == [("Garchomp", 3)]

    p3 = build_fusion_preview(poke_a, poke_b, candidates, current_year=3)
    assert [e["name"] for e in p3["pokemon"]] == ["Garchomp", "Zygarde"]
    assert p3["future_pokemon"] == []


