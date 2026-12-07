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
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from pymongo import ReturnDocument

from db import mongo_db, redis_client, get_clickhouse
from matching import match_product

CHAINS_DIR = Path(__file__).parent.parent / "data" / "chains"
LOCK_SECONDS = 300   # užraktas pats dingsta po 5 min., jei importas „nulūžtų“

PRICE_EVENTS_TABLE = "price_comparison.price_events"
PRICE_EVENT_COLUMNS = ["ts", "chain", "chain_product_id", "product_id", "category",
                       "regular_price", "promo_price", "promo_until", "card_price",
                       "unit_price"]


# ---------------------------------------------------------------
# 1. DUOMENŲ PARUOŠIMAS (normalizavimas)
# ---------------------------------------------------------------

def to_number(value):
    """'1.29' -> 1.29   |   '' -> None"""
    return float(value) if value else None


def to_date(value):
    """'2026-09-08' -> datetime (UTC)   |   '' -> None"""
    if not value:
        return None
    return datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=timezone.utc)


def calc_unit_price(price, quantity, unit):
    """Kaina už 1 kg, 1 l arba 1 vnt.:  2.31 € už 2 l -> 1.155 €/l"""
    if price is None or not quantity:
        return None

    # Gramus ir mililitrus paverčiame kilogramais ir litrais
    if unit in ("g", "ml"):
        amount = quantity / 1000
    else:
        amount = quantity

    return round(price / amount, 4)


def parse_row(row):
    """CSV eilutė (visi laukai – tekstas) -> tvarkingi tipai."""
    r = {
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
    r["unit_price"] = calc_unit_price(r["price"], r["quantity"], r["unit"])
    return r


# ---------------------------------------------------------------
# 2. ĮRAŠYMAS Į chain_products
# ---------------------------------------------------------------

def save_chain_product(r):
    """Atnaujina tinklo prekę arba ją sukuria. Grąžina išsaugotą dokumentą."""
    return mongo_db.chain_products.find_one_and_update(
        # Ieškome pagal tinklą ir tinklo prekės kodą (unikalus indeksas)
        {"chain_id": r["chain_id"], "chain_product_code": r["chain_product_code"]},
        {"$set": {
            "name": r["name"],
            "price": r["price"],
            "promo_price": r["promo_price"],
            "promo_from": r["promo_from"],
            "promo_until": r["promo_until"],
            "card_price": r["card_price"],
            "unit_price": r["unit_price"],
            "in_stock": r["in_stock"],
            "updated_at": r["price_date"],
        }},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )


# ---------------------------------------------------------------
# 3. SUSIEJIMAS SU KATALOGU (match_product)
# ---------------------------------------------------------------

def link_to_catalog(doc, r):
    """Jei tinklo prekė dar nesusieta – susieja.
    Grąžina (kaip susieta, product_id)."""
    if doc.get("product_id"):
        return "already_linked", doc["product_id"]   # susieta ankstesnėse savaitėse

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

    return result["method"], result["product_id"]


# ---------------------------------------------------------------
# 3.2 KAINŲ ĮVYKIAI Į CLICKHOUSE
# ---------------------------------------------------------------

def to_decimal(value, places):
    """1.155 -> Decimal('1.16')   |   None -> None  (ClickHouse Decimal tipui)"""
    return None if value is None else Decimal(str(round(value, places)))


def price_event(doc, r, product_id):
    """Viena price_events eilutė (stulpelių tvarka – PRICE_EVENT_COLUMNS)."""
    return [
        r["price_date"],                              # ts
        r["chain_id"],                                # chain
        str(doc["_id"]),                              # chain_product_id (tekstu)
        str(product_id) if product_id else "",        # product_id ("" – dar nesusieta)
        r["category"],                                # category
        to_decimal(r["price"], 2),                    # regular_price
        to_decimal(r["promo_price"], 2),              # promo_price
        r["promo_until"].date() if r["promo_until"] else None,   # promo_until
        to_decimal(r["card_price"], 2),               # card_price
        to_decimal(r["unit_price"], 4),               # unit_price
    ]


def save_price_events(chain_id, price_date, events):
    """Įrašo savaitės kainas į ClickHouse.
    Pirmiausia ištrina tos savaitės ir tinklo įrašus, kad pakartotinis
    importas nesukurtų dublikatų."""
    clickhouse = get_clickhouse()
    clickhouse.command(
        f"DELETE FROM {PRICE_EVENTS_TABLE} WHERE chain = {{chain:String}} AND ts = {{ts:DateTime}}",
        parameters={"chain": chain_id, "ts": price_date},
    )
    clickhouse.insert(PRICE_EVENTS_TABLE, events, column_names=PRICE_EVENT_COLUMNS)



# ---------------------------------------------------------------
# IDŽIAUSIOS AKCIJOS Į REDIS
# ---------------------------------------------------------------

def save_top_deals(chain_id, rows, events):
    """Tinklo akcijos į Redis Sorted Set „top:deals:<tinklas>“.
    Reikšmė – prekės ID, balas – nuolaida procentais."""
    deals = {}
    for r, event in zip(rows, events):
        product_id = event[3]   # product_id stulpelis ("" – nesusieta)
        if product_id and r["promo_price"] is not None and r["price"]:
            deals[product_id] = round((r["price"] - r["promo_price"]) / r["price"] * 100, 1)

    key = f"top:deals:{chain_id}"
    redis_client.delete(key)       # senos savaitės akcijos nebegalioja
    if deals:
        redis_client.zadd(key, deals)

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
        events = []
        for r in rows:
            doc = save_chain_product(r)
            method, product_id = link_to_catalog(doc, r)
            stats[method] += 1
            events.append(price_event(doc, r, product_id))

        # Kainų istorija į ClickHouse (visa savaitė vienu kartu)
        save_price_events(chain_id, rows[0]["price_date"], events)
        
        # šios savaitės akcijos -> Redis
        save_top_deals(chain_id, rows, events)

        # Kainos pasikeitė -> krepšelio palyginimo cache tampa pasenęs
        redis_client.incr("price_version")

        print(f"  {chain_id}: {len(rows)} eilučių {dict(stats)}")

    finally:
        # Užraktas atlaisvinamas net jei įvyko klaida
        redis_client.delete(lock_key)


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
