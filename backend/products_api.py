# Prekių paieška ir kategorijos (4.3 uždavinys).
# Endpointai prijungiami main.py faile:  app.include_router(products_router)

from bson import ObjectId
from fastapi import APIRouter, Query

from db import mongo_db, es

router = APIRouter(prefix="/api", tags=["Products"])

INDEX_NAME = "products"


# ---------------------------------------------------------------
# PAGALBINĖS FUNKCIJOS
# ---------------------------------------------------------------

def build_search_query(q, category, brand, fuzzy=False):
    """Sudaro Elasticsearch užklausą.
    fuzzy=False – tikslūs žodžiai ir sinonimai,
    fuzzy=True  – leidžiamos rašybos klaidos („jakobs“ -> „jacobs“)."""
    filters = []
    if category:
        filters.append({"term": {"category": category}})
    if brand:
        filters.append({"term": {"brand.keyword": brand}})

    if not q:
        # Be paieškos žodžio – tiesiog visos prekės pagal filtrus
        return {"bool": {"filter": filters}}

    match = {"query": q, "fields": ["name", "brand"], "operator": "and"}
    if fuzzy:
        match["fuzziness"] = "AUTO"
        match["analyzer"] = "lt_index"   # klaidų taisymas be sinonimų

    return {"bool": {"filter": filters, "must": [{"multi_match": match}]}}


def current_price(chain_product):
    """Akcijos kaina, jei ji yra, kitaip – įprasta kaina."""
    return chain_product.get("promo_price") or chain_product.get("price")


def prices_by_product(product_ids):
    """Kiekvienai prekei: pigiausias tinklas ir kiek tinklų ją turi."""
    result = {}
    cursor = mongo_db.chain_products.find(
        {"product_id": {"$in": product_ids}, "in_stock": True},
        {"product_id": 1, "chain_id": 1, "price": 1, "promo_price": 1},
    )
    for cp in cursor:
        pid = cp["product_id"]
        price = current_price(cp)
        info = result.setdefault(pid, {"cheapest": None, "chains_count": 0})
        info["chains_count"] += 1
        if info["cheapest"] is None or price < info["cheapest"]["price"]:
            info["cheapest"] = {"chain": cp["chain_id"], "price": price}
    return result


# ---------------------------------------------------------------
# ENDPOINTAI
# ---------------------------------------------------------------

@router.get(
    "/products/search",
    summary="Prekių paieška",
    description="Ieško prekių pagal pavadinimą ir prekės ženklą. Toleruoja rašybos "
                "klaidas, lietuviškų raidžių nebuvimą ir sinonimus. Prie kiekvienos "
                "prekės grąžina pigiausią tinklą ir kainą.",
)
def search_products(
    q: str | None = Query(None, description="Paieškos tekstas, pvz. „kava jakobs“"),
    category: str | None = Query(None, description="Kategorijos kodas, pvz. „coffee“"),
    brand: str | None = Query(None, description="Prekės ženklas, pvz. „Jacobs“"),
    limit: int = Query(20, ge=1, le=100, description="Kiek rezultatų grąžinti"),
):
    # 1. Tiksli paieška (su sinonimais)
    response = es.search(
        index=INDEX_NAME,
        query=build_search_query(q, category, brand),
        size=limit,
    )
    fuzzy_used = False

    # 2. Jei nieko nerasta – bandome dar kartą, leisdami rašybos klaidas
    if q and response["hits"]["total"]["value"] == 0:
        response = es.search(
            index=INDEX_NAME,
            query=build_search_query(q, category, brand, fuzzy=True),
            size=limit,
        )
        fuzzy_used = True

    hits = response["hits"]["hits"]

    # Kainos iš MongoDB: Elasticsearch ID (tekstas) -> ObjectId
    product_ids = [ObjectId(hit["_id"]) for hit in hits]
    prices = prices_by_product(product_ids)

    results = []
    for hit, pid in zip(hits, product_ids):
        source = hit["_source"]
        price_info = prices.get(pid, {"cheapest": None, "chains_count": 0})
        results.append({
            "product_id": str(pid),
            "name": source["name"],
            "brand": source["brand"],
            "category": source["category"],
            "quantity": source["quantity"],
            "unit": source["unit"],
            "cheapest": price_info["cheapest"],          # {"chain": "lidl", "price": 1.13}
            "chains_count": price_info["chains_count"],  # keliuose tinkluose parduodama
        })

    return {
        "total": response["hits"]["total"]["value"],
        "fuzzy_used": fuzzy_used,
        "results": results,
    }


@router.get(
    "/categories",
    summary="Kategorijų sąrašas",
    description="Visos kategorijos su lietuviškais pavadinimais (paieškos filtrui).",
)
def list_categories():
    return [
        {"code": c["_id"], "name": c["name"], "attributes": c.get("attributes", [])}
        for c in mongo_db.categories.find().sort("name", 1)
    ]