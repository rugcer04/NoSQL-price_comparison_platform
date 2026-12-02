from db import mongo_db, es
import re
import unicodedata
from datetime import datetime, timezone
from bson import ObjectId

# Panašumo ribos
AUTO_THRESHOLD = 0.85      # nuo šios ribos susiejama automatiškai
SUGGEST_THRESHOLD = 0.5    # tarp ribų siunčiama administratoriui


def match_product(chain_product: dict) -> dict:
    """
    Suranda, kuriai kanoninei prekei priklauso tinklo prekė.
    Grąžina: {"product_id": ..., "score": 0–1, "method": "ean" | "auto" | "suggestion" | "new"}
    """

    # 1. Pagal EAN: jei sutampa, tai tikrai ta pati prekė
    ean = chain_product.get("ean")
    if ean:
        product = mongo_db.products.find_one({"ean": ean}, {"_id": 1})
        if product:
            return {"product_id": product["_id"], "score": 1.0, "method": "ean"}

    # 2. Elasticsearch: keli panašiausi kandidatai
    candidates = find_candidates(chain_product)
    if not candidates:
        new_id = create_product_from_chain(chain_product)
        return {"product_id": new_id, "score": 0.0, "method": "new"}

    # 3. Iš kandidatų išrenkam panašiausią pagal žodžius
    best = max(candidates, key=lambda c: similarity(chain_product["name"], c["name"]))
    score = round(similarity(chain_product["name"], best["name"]), 2)
    best_id = ObjectId(best["product_id"])

    # 4. Sprendimas pagal panašumą
    if score >= AUTO_THRESHOLD:
        return {"product_id": best_id, "score": score, "method": "auto"}

    if score >= SUGGEST_THRESHOLD:
        create_suggestion(chain_product, best_id, score)
        return {"product_id": None, "score": score, "method": "suggestion",
                "suggested_product_id": best_id}

    new_id = create_product_from_chain(chain_product)
    return {"product_id": new_id, "score": score, "method": "new"}


def find_candidates(chain_product: dict, size: int = 3) -> list:
    """Suranda kelias panašiausias kanonines prekes Elasticsearch indekse."""

    # Filtrai: ieškom tik tarp prekių su ta pačia kategorija, kiekiu ir vienetu
    filters = []
    if chain_product.get("category"):
        filters.append({"term": {"category": chain_product["category"]}})
    if chain_product.get("quantity") is not None:
        filters.append({"term": {"quantity": chain_product["quantity"]}})
    if chain_product.get("unit"):
        filters.append({"term": {"unit": chain_product["unit"]}})

    # Prekės ženklas padidina balą, jei sutampa
    should = []
    if chain_product.get("brand"):
        should.append({"match": {"brand": chain_product["brand"]}})

    query = {
        "bool": {
            "filter": filters,
            "must": [{"match": {"name": chain_product["name"]}}],
            "should": should,
        }
    }

    result = es.search(index="products", query=query, size=size)

    return [
        {
            "product_id": hit["_id"],
            "name": hit["_source"]["name"],
            "es_score": hit["_score"],
        }
        for hit in result["hits"]["hits"]
    ]

def tokens(text: str) -> set:
    """Pavadinimą paverčia žodžių aibe: mažosios raidės, be lietuviškų raidžių, be skyrybos."""
    text = text.lower()
    # ž -> z, ū -> u ir t.t.
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    # 2,5 -> 2.5 (kablelis skaičiuje tampa tašku)
    text = re.sub(r"(\d),(\d)", r"\1.\2", text)
    # Paimam tik žodžius ir skaičius (su dešimtainiu tašku)
    return set(re.findall(r"\d+(?:\.\d+)?|[a-z]+", text))


def similarity(name_a: str, name_b: str) -> float:
    """Kokia dalis žodžių sutampa: 0.0 (nieko) – 1.0 (visi)."""
    a, b = tokens(name_a), tokens(name_b)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)

def create_suggestion(chain_product: dict, suggested_product_id: str, score: float):
    """Įrašo neaiškų susiejimą administratoriui (jei toks dar nelaukia)."""
    mongo_db.match_suggestions.update_one(
        {"chain_product_id": chain_product["_id"], "status": "pending"},
        {
            "$set": {"suggested_product_id": suggested_product_id, "score": score},
            "$setOnInsert": {"created_at": datetime.now(timezone.utc)},
        },
        upsert=True,
    )

def create_product_from_chain(chain_product: dict) -> ObjectId:
    """Iš tinklo prekės sukuria naują kanoninę prekę Mongo ir Elasticsearch."""
    product_id = ObjectId()

    product = {
        "_id": product_id,
        "name": chain_product["name"],
        "brand": chain_product.get("brand"),
        "category_id": chain_product.get("category"),
        "quantity": chain_product.get("quantity"),
        "unit": chain_product.get("unit"),
        "attributes": {},
    }
    if chain_product.get("ean"):
        product["ean"] = chain_product["ean"]

    mongo_db.products.insert_one(product)

    es.index(index="products", id=str(product_id), document={
        "product_id": str(product_id),
        "name": product["name"],
        "brand": product["brand"],
        "category": product["category_id"],
        "quantity": product["quantity"],
        "unit": product["unit"],
        "ean": product.get("ean"),
        "attributes": {},
    })
    es.indices.refresh(index="products")   # kad kitas tinklas iškart ją rastų

    return product_id