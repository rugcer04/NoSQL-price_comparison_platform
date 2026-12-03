# Importuoja tinklų savaitinius kainų failus į MongoDB "chain_products"
# ir susieja tinklų prekes su kanoniniu katalogu.
#
# Prieš tai turi būti įkeltas katalogas:  python seed_catalog.py
#
# Paleisti iš aplanko backend:
#   python import_prices.py                  -> visos savaitės iš eilės
#   python import_prices.py 2026-09-2_week   -> tik viena savaitė

import csv
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

from pymongo import ReturnDocument

from db import mongo_db, redis_client
from matching import match_product

CHAINS_DIR = Path(__file__).parent.parent / "data" / "chains"
LOCK_SECONDS = 300   # užraktas pats dingsta po 5 min., jei importas „nulūžtų“


# ---------------------------------------------------------------
# 1. DUOMENŲ PARUOŠIMAS (normalizavimas)
# ---------------------------------------------------------------

def to_number(value):
    """'1.29' -> 1.29   |   '' -> None"""
    return float(value) if value else None


def to_date(value):
    """'2026-09-08' -> datetime   |   '' -> None"""
    return datetime.strptime(value, "%Y-%m-%d") if value else None


def parse_row(row):
    """CSV eilutė (visi laukai – tekstas) -> tvarkingi tipai."""
    return {
        "chain_id": row["chain"],
        "chain_product_code": row["chain_product_code"],
        "price_date": to_date(row["price_date"]),
        "name": row["name"],
        "brand": row["brand"],
        "ean": row["ean"] or None,            # tuščias EAN -> None
        "category": row["category"],
        "quantity": to_number(row["quantity"]),
        "unit": row["unit"],
        "price": to_number(row["price"]),
        "promo_price": to_number(row["promo_price"]),
        "promo_from": to_date(row["promo_from"]),
        "promo_until": to_date(row["promo_until"]),
        "card_price": to_number(row["card_price"]),
        "in_stock": row["in_stock"] == "true",
    }


# ---------------------------------------------------------------
# 2. ĮRAŠYMAS Į chain_products
# ---------------------------------------------------------------

def save_chain_product(r):
    """Atnaujina tinklo prekę arba ją sukuria. Grąžina išsaugotą dokumentą."""
    return mongo_db.chain_products.find_one_and_update(
        # Ieškome pagal tinklą ir tinklo prekės kodą (draugės unikalus indeksas)
        {"chain_id": r["chain_id"], "chain_product_code": r["chain_product_code"]},
        {"$set": {
            "name": r["name"],
            "price": r["price"],
            "promo_price": r["promo_price"],
            "promo_from": r["promo_from"],
            "promo_until": r["promo_until"],
            "card_price": r["card_price"],
            "in_stock": r["in_stock"],
            "updated_at": r["price_date"],
        }},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )


# ---------------------------------------------------------------
# 3. SUSIEJIMAS SU KATALOGU (draugės match_product)
# ---------------------------------------------------------------

def link_to_catalog(doc, r):
    """Jei tinklo prekė dar nesusieta – susieja. Grąžina, kaip buvo susieta."""
    if doc.get("product_id"):
        return "already_linked"   # susieta ankstesnėse savaitėse

    result = match_product({
        "_id": doc["_id"],
        "name": r["name"],
        "brand": r["brand"],
        "ean": r["ean"],
        "category": r["category"],
        "quantity": r["quantity"],
        "unit": r["unit"],
    })

    # "suggestion" atveju product_id lieka tuščias – sprendžia administratorius
    if result["product_id"] is not None:
        mongo_db.chain_products.update_one(
            {"_id": doc["_id"]},
            {"$set": {"product_id": result["product_id"]}},
        )

    return result["method"]


# ---------------------------------------------------------------
# 4. VIENO FAILO IMPORTAS SU REDIS UŽRAKTU
# ---------------------------------------------------------------

def import_file(path):
    chain_id = path.stem                     # 'rimi.csv' -> 'rimi'
    lock_key = f"lock:import:{chain_id}"

    # Užraktas: nx=True – įrašoma, tik jei rakto dar nėra
    if not redis_client.set(lock_key, "1", nx=True, ex=LOCK_SECONDS):
        print(f"  {chain_id}: importas jau vyksta, praleidžiama")
        return

    try:
        with open(path, encoding="utf-8", newline="") as f:
            rows = [parse_row(row) for row in csv.DictReader(f)]

        stats = Counter()
        for r in rows:
            doc = save_chain_product(r)
            stats[link_to_catalog(doc, r)] += 1

            # 3.2: čia bus vieneto kaina ir kainos įvykis į ClickHouse

        print(f"  {chain_id}: {len(rows)} eilučių {dict(stats)}")

    finally:
        # Užraktas atlaisvinamas net jei įvyko klaida
        redis_client.delete(lock_key)

    # 3.2: čia bus Redis price_version padidinimas


# ---------------------------------------------------------------
# 5. PALEIDIMAS
# ---------------------------------------------------------------

def import_week(week_dir):
    print(f"Savaitė {week_dir.name}")
    for path in sorted(week_dir.glob("*.csv")):
        import_file(path)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Viena nurodyta savaitė
        import_week(CHAINS_DIR / sys.argv[1])
    else:
        # Visos savaitės nuo seniausios
        for week_dir in sorted(CHAINS_DIR.iterdir()):
            if week_dir.is_dir():
                import_week(week_dir)