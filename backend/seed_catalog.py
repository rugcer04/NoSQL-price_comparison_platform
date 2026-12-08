# Įkelia kanoninį katalogą į duomenų bazes:
#   data/chains.csv             -> MongoDB "chains"
#   data/categories.csv         -> MongoDB "categories"
#   data/canonical_products.csv -> MongoDB "products" ir Elasticsearch "products"
#
# Paleisti iš aplanko backend:  python seed_catalog.py
# Galima paleisti kelis kartus: esami įrašai atnaujinami, o ne dubliuojami.

import csv
from pathlib import Path

from pymongo import ReturnDocument

from db import mongo_db, es
from init_mongo import init_mongo
from create_es_index import create_index, INDEX_NAME

DATA_DIR = Path(__file__).parent.parent / "data"


# ---------------------------------------------------------------
# PAGALBINĖS FUNKCIJOS
# ---------------------------------------------------------------

def read_csv(file_name):
    """Perskaito CSV failą iš data/ aplanko kaip žodynų sąrašą."""
    with open(DATA_DIR / file_name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def to_number_if_possible(value):
    """'2.5' -> 2.5   |   'malta' -> 'malta' (tekstas lieka tekstu)"""
    try:
        return float(value)
    except ValueError:
        return value


def parse_attributes(text):
    """'fat_pct=2.5;type=UHT' -> {'fat_pct': 2.5, 'type': 'UHT'}"""
    attributes = {}
    if not text:
        return attributes

    for pair in text.split(";"):
        key, value = pair.split("=", 1)
        attributes[key] = to_number_if_possible(value)

    return attributes


# ---------------------------------------------------------------
# ĮKĖLIMAS
# ---------------------------------------------------------------

def seed_chains():
    rows = read_csv("chains.csv")

    for row in rows:
        # _id yra tinklo kodas, pvz. "rimi" (schemoje chains._id – string)
        mongo_db.chains.update_one(
            {"_id": row["code"]},
            {"$set": {"name": row["name"]}},
            upsert=True,
        )

    print(f"Tinklai: {len(rows)}")


def seed_categories():
    rows = read_csv("categories.csv")

    for row in rows:
        # 'flavor;fat_pct' -> ['flavor', 'fat_pct']
        attributes = [a for a in row["attributes"].split(";") if a]

        mongo_db.categories.update_one(
            {"_id": row["code"]},
            {"$set": {"name": row["name"], "attributes": attributes}},
            upsert=True,
        )

    print(f"Kategorijos: {len(rows)}")


def seed_products():
    rows = read_csv("canonical_products.csv")

    for row in rows:
        product = {
            "name": row["name"],
            "brand": row["brand"],
            "category_id": row["category"],
            "kind": row["kind"],
            "quantity": float(row["quantity"]),
            "unit": row["unit"],
            "attributes": parse_attributes(row["attributes"]),
        }

        # MongoDB: ieškome prekės pagal EAN. Jei jos nėra – sukuriama (upsert),
        # jei yra – atnaujinama. Grąžinamas dokumentas su _id (ObjectId).
        saved = mongo_db.products.find_one_and_update(
            {"ean": row["ean"]},
            {"$set": product},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )

        # Elasticsearch: ta pati prekė, tik ID – tekstas
        product_id = str(saved["_id"])
        es.index(index=INDEX_NAME, id=product_id, document={
            "product_id": product_id,
            "name": product["name"],
            "brand": product["brand"],
            "category": product["category_id"],
            "ean": row["ean"],
            "quantity": product["quantity"],
            "unit": product["unit"],
            "attributes": product["attributes"],
        })

    # Kad visos prekės iškart būtų matomos paieškai
    es.indices.refresh(index=INDEX_NAME)

    print(f"Prekės: {len(rows)} (MongoDB ir Elasticsearch)")


if __name__ == "__main__":
    init_mongo()                         # kolekcijos ir indeksai (draugės funkcija)

    if not es.indices.exists(index=INDEX_NAME):
        create_index()                   # jei Elasticsearch indekso dar nėra

    seed_chains()
    seed_categories()
    seed_products()