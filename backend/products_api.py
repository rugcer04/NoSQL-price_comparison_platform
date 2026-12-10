# Prekių paieška ir kategorijos.
# Endpointai prijungiami main.py faile:  app.include_router(products_router)

import json

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query

from db import mongo_db, es, redis_client, get_clickhouse
from auth import get_optional_user
from events import log_event
from api_examples import example, SEARCH_EXAMPLE, PRODUCT_EXAMPLE, HISTORY_EXAMPLE

router = APIRouter(prefix="/api", tags=["Prekės"])

INDEX_NAME = "products"
CACHE_SECONDS = 3600   # kainų istorijos cache galioja 1 val.
TOP_PRODUCTS_KEY = "top:products"   # Redis Sorted Set: prekė -> peržiūrų skaičius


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
    responses=example(SEARCH_EXAMPLE),
)
def search_products(
    q: str | None = Query(None, description="Paieškos tekstas, pvz. „kava jakobs“"),
    category: str | None = Query(None, description="Kategorijos kodas, pvz. „coffee“"),
    brand: str | None = Query(None, description="Prekės ženklas, pvz. „Jacobs“"),
    limit: int = Query(20, ge=1, le=100, description="Kiek rezultatų grąžinti"),
    user: dict | None = Depends(get_optional_user),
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

    total = response["hits"]["total"]["value"]

    if q:
        log_event("search", user_id=user["_id"] if user else None,
                  query=q, results_count=total)

    return {
        "total": total,
        "fuzzy_used": fuzzy_used,   # True – rezultatai rasti taisant klaidas
        "results": results,
    }


@router.get(
    "/products/{product_id}",
    summary="Prekės informacija ir kainos visuose tinkluose",
    description="Grąžina prekę ir jos kainas kiekviename tinkle (įprasta, akcijos, "
                "su kortele, vieneto kaina). Pigiausias tinklas – pirmas.",
    responses=example(PRODUCT_EXAMPLE),
)
def get_product(product_id: str, user: dict | None = Depends(get_optional_user)):
    if not ObjectId.is_valid(product_id):
        raise HTTPException(status_code=404, detail="Prekė nerasta")

    product = mongo_db.products.find_one({"_id": ObjectId(product_id)})
    if not product:
        raise HTTPException(status_code=404, detail="Prekė nerasta")

    # 6.4: +1 peržiūra šiai prekei (populiariausių prekių sąrašui)
    redis_client.zincrby(TOP_PRODUCTS_KEY, 1, product_id)
    log_event("product_view", user_id=user["_id"] if user else None, product_id=product_id)

    chain_names = {c["_id"]: c["name"] for c in mongo_db.chains.find()}
    category = mongo_db.categories.find_one({"_id": product.get("category_id")}) or {}

    offers = []
    for cp in mongo_db.chain_products.find({"product_id": product["_id"]}):
        offers.append({
            "chain": cp["chain_id"],
            "chain_name": chain_names.get(cp["chain_id"], cp["chain_id"]),
            "name_in_chain": cp.get("name"),
            "price": cp.get("price"),
            "promo_price": cp.get("promo_price"),
            "promo_until": cp.get("promo_until"),
            "card_price": cp.get("card_price"),
            "unit_price": cp.get("unit_price"),
            "current_price": current_price(cp),
            "in_stock": cp.get("in_stock", False),
            "updated_at": cp.get("updated_at"),
        })

    # Pirmiausia prekyboje esantys, tada pagal kainą (pigiausias – pirmas)
    offers.sort(key=lambda o: (not o["in_stock"], o["current_price"] or float("inf")))

    return {
        "product_id": str(product["_id"]),
        "name": product["name"],
        "brand": product.get("brand"),
        "category": product.get("category_id"),
        "category_name": category.get("name"),
        "quantity": product.get("quantity"),
        "unit": product.get("unit"),
        "ean": product.get("ean"),
        "attributes": product.get("attributes", {}),
        "offers": offers,
    }


@router.get(
    "/brands",
    summary="Prekės ženklų sąrašas",
    description="Visi prekės ženklai (paieškos filtrui). Galima apriboti kategorija.",
)
def list_brands(category: str | None = Query(None, description="Kategorijos kodas")):
    query = {"category_id": category} if category else {}
    return sorted(b for b in mongo_db.products.distinct("brand", query) if b)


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


# ---------------------------------------------------------------
# 6.3 KAINŲ ISTORIJA (ClickHouse)
# ---------------------------------------------------------------

HISTORY_SQL = """
    SELECT toDate(ts) AS day, chain, regular_price, promo_price, unit_price
    FROM price_comparison.price_events
    WHERE product_id = {product_id:String}
      AND ts >= (SELECT max(ts) FROM price_comparison.price_events) - toIntervalDay({days:UInt32})
    ORDER BY chain, day
"""


def to_float(value):
    """ClickHouse Decimal -> float (JSON neturi Decimal tipo)."""
    return float(value) if value is not None else None


@router.get(
    "/products/{product_id}/history",
    summary="Prekės kainų istorija",
    description="Prekės kainos kiekviename tinkle per paskutines N dienų (iš ClickHouse). "
                "Laikotarpis skaičiuojamas nuo paskutinio importo. Rezultatas laikomas "
                "Redis cache 1 val.",
    responses=example(HISTORY_EXAMPLE),
)
def price_history(
    product_id: str,
    days: int = Query(90, ge=1, le=365, description="Kiek dienų atgal"),
):
    # Cache raktas pasikeičia, kai importuojamos naujos kainos (price_version)
    price_version = redis_client.get("price_version") or "0"
    cache_key = f"history:{product_id}:{days}:{price_version}"
    cached = redis_client.get(cache_key)
    if cached:
        return json.loads(cached)

    rows = get_clickhouse().query(
        HISTORY_SQL, parameters={"product_id": product_id, "days": days}
    ).result_rows

    chain_names = {c["_id"]: c["name"] for c in mongo_db.chains.find()}
    series = {}
    for day, chain, regular_price, promo_price, unit_price in rows:
        regular, promo = to_float(regular_price), to_float(promo_price)
        line = series.setdefault(chain, {
            "chain": chain,
            "chain_name": chain_names.get(chain, chain),
            "points": [],
        })
        line["points"].append({
            "date": day.isoformat(),
            "price": promo if promo is not None else regular,   # kaina lentynoje
            "regular_price": regular,
            "promo_price": promo,
            "unit_price": to_float(unit_price),
        })

    result = {
        "product_id": product_id,
        "days": days,
        "dates": sorted({p["date"] for s in series.values() for p in s["points"]}),
        "series": list(series.values()),
    }
    redis_client.setex(cache_key, CACHE_SECONDS, json.dumps(result))
    return result


# ---------------------------------------------------------------
# 6.4 TOP SĄRAŠAI (Redis Sorted Set)
# ---------------------------------------------------------------

@router.get(
    "/top/products",
    summary="Populiariausios prekės",
    description="Dažniausiai peržiūrimos prekės (Redis Sorted Set „top:products“) "
                "su pigiausia kaina.",
)
def top_products(limit: int = Query(8, ge=1, le=50, description="Kiek prekių grąžinti")):
    # Didžiausi peržiūrų skaičiai pirmi: [("66f1...", 12.0), ("66f2...", 7.0), ...]
    top = redis_client.zrevrange(TOP_PRODUCTS_KEY, 0, limit - 1, withscores=True)
    top = [(pid, views) for pid, views in top if ObjectId.is_valid(pid)]

    ids = [ObjectId(pid) for pid, _ in top]
    names = {p["_id"]: p["name"] for p in mongo_db.products.find({"_id": {"$in": ids}}, {"name": 1})}
    prices = prices_by_product(ids)
    chain_names = {c["_id"]: c["name"] for c in mongo_db.chains.find()}

    results = []
    for pid, views in top:
        oid = ObjectId(pid)
        if oid not in names:
            continue   # prekė ištrinta iš katalogo
        cheapest = prices.get(oid, {}).get("cheapest")
        if cheapest:
            cheapest["chain_name"] = chain_names.get(cheapest["chain"], cheapest["chain"])
        results.append({
            "product_id": pid,
            "name": names[oid],
            "views": int(views),
            "cheapest": cheapest,   # {"chain": "lidl", "price": 1.14, "chain_name": "Lidl"}
        })
    return results


@router.get(
    "/top/deals",
    summary="Didžiausios akcijos",
    description="Prekės su didžiausia nuolaida procentais visuose tinkluose. "
                "Sąrašus „top:deals:<tinklas>“ užpildo import_prices.py.",
)
def top_deals(limit: int = Query(8, ge=1, le=50, description="Kiek akcijų grąžinti")):
    chain_names = {c["_id"]: c["name"] for c in mongo_db.chains.find()}

    # 1. Surenkame kiekvieno tinklo geriausias akcijas
    deals = []
    for chain in chain_names:
        key = f"top:deals:{chain}"
        for pid, discount in redis_client.zrevrange(key, 0, limit - 1, withscores=True):
            deals.append((discount, chain, pid))

    # 2. Sujungiame ir paliekame didžiausias nuolaidas
    deals.sort(reverse=True)
    deals = deals[:limit]

    # 3. Pridedame pavadinimą ir kainas iš MongoDB
    results = []
    for discount, chain, pid in deals:
        oid = ObjectId(pid)
        product = mongo_db.products.find_one({"_id": oid}, {"name": 1})
        cp = mongo_db.chain_products.find_one({"chain_id": chain, "product_id": oid})
        if not product or not cp:
            continue
        results.append({
            "product_id": pid,
            "name": product["name"],
            "chain": chain,
            "chain_name": chain_names[chain],
            "price": cp.get("price"),
            "promo_price": cp.get("promo_price"),
            "promo_until": cp.get("promo_until"),
            "discount_pct": discount,   # pvz. 35.0
        })
    return results
