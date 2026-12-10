# Demo duomenys: išvalo VISAS duomenų bazes ir įkelia viską iš naujo.
# Paleisti iš aplanko backend:  python reset_demo.py
#
# Po paleidimo:
#   administratorius:  admin@pvz.lt / admin123
#   vartotoja:         ona@pvz.lt   / slaptas123  (Rimi ir Lidl kortelės, sąrašas „Savaitės pirkiniai“)

import re
import runpy
from datetime import datetime, timezone
from pathlib import Path

from bson import ObjectId

from auth import hash_password
from create_es_index import create_index
from db import es, get_clickhouse, mongo_db, redis_client
from import_prices import CHAINS_DIR, import_week
from init_mongo import init_mongo
from matching import match_product
from seed_catalog import seed_categories, seed_chains, seed_products


def step(text):
    print(f"\n=== {text} ===")


INIT_SQL = Path(__file__).parent.parent / "clickhouse" / "init.sql"


def create_clickhouse_tables(ch):
    """Įvykdo clickhouse/init.sql: duomenų bazė ir lentelės (jei jų dar nėra)."""
    sql = INIT_SQL.read_text(encoding="utf-8")
    for statement in sql.split(";"):
        if statement.strip():
            ch.command(statement)


# ---------------------------------------------------------------
# 1. VALYMAS
# ---------------------------------------------------------------

def clear_all():
    step("1. Valomos visos duomenų bazės")
    mongo_db.client.drop_database(mongo_db.name)        # MongoDB
    redis_client.flushdb()                              # Redis (sesijos, cache, užraktai, top)
    ch = get_clickhouse()                               # ClickHouse
    create_clickhouse_tables(ch)                        # jei paleista nuo nulio
    ch.command("TRUNCATE TABLE IF EXISTS price_comparison.price_events")
    ch.command("TRUNCATE TABLE IF EXISTS price_comparison.user_events")

    init_mongo()        # kolekcijos ir indeksai
    create_index()      # Elasticsearch indeksas (senas ištrinamas)


# ---------------------------------------------------------------
# 2. KATALOGAS IR KAINOS
# ---------------------------------------------------------------

def load_catalog_and_prices():
    step("2. Katalogas")
    seed_chains()
    seed_categories()
    seed_products()

    step("3. Kainos (visos savaitės)")
    for week_dir in sorted(CHAINS_DIR.iterdir()):
        if week_dir.is_dir():
            import_week(week_dir)


# ---------------------------------------------------------------
# 3. VARTOTOJAI IR SĄRAŠAS
# ---------------------------------------------------------------

def create_user(first_name, last_name, email, password, role="user", cards=()):
    return mongo_db.users.insert_one({
        "first_name": first_name,
        "last_name": last_name,
        "email": email,
        "password_hash": hash_password(password),
        "role": role,
        "loyalty_cards": list(cards),
    }).inserted_id


def find_product(name_start):
    """Pirma prekė, kurios pavadinimas prasideda nurodytu tekstu."""
    pattern = "^" + re.escape(name_start)
    return mongo_db.products.find_one({"name": {"$regex": pattern, "$options": "i"}})


def specific(name_start, qty=1):
    product = find_product(name_start)
    if not product:
        print(f"  (nerasta prekė: {name_start})")
        return None
    return {"item_id": ObjectId(), "type": "specific", "product_id": product["_id"], "qty": qty}


def generic(category_id, attributes, qty=1):
    """Bendra prekė: kategorija + atributai (+ prekės rūšis kind, jei ji yra)."""
    query = {"category_id": category_id}
    query.update({f"attributes.{k}": v for k, v in attributes.items()})
    product = mongo_db.products.find_one(query)
    if not product:
        print(f"  (nerasta bendra prekė: {category_id} {attributes})")
        return None

    filters = dict(attributes)
    if product.get("kind"):
        filters = {"kind": product["kind"], **filters}
    return {"item_id": ObjectId(), "type": "generic", "category_id": category_id,
            "filters": filters, "qty": qty}


def create_users_and_list():
    step("4. Vartotojai ir pirkinių sąrašas")
    create_user("Admin", "Adminas", "admin@pvz.lt", "admin123", role="admin")
    ona_id = create_user("Ona", "Onaitė", "ona@pvz.lt", "slaptas123", cards=["rimi", "lidl"])

    items = [
        specific("Dvaro pienas 2.5% 1 l", 2),
        specific("Vilniaus Bočių duona"),
        specific("Rokiškio sviestas"),
        specific("Vilniaus paukštynas kiaušiniai"),
        specific("Jacobs Krönung kava malta"),
        specific("Chiquita bananai"),
        specific("Barilla makaronai", 2),
        specific("Cido sultys"),
        specific("Milka pieninis šokoladas", 2),
        specific("Neptūnas mineralinis vanduo", 3),
        generic("yogurt", {"flavor": "braškių"}, 2),
        generic("cheese", {"type": "gouda"}),
    ]
    items = [i for i in items if i]

    mongo_db.shopping_lists.insert_one({
        "user_id": ona_id,
        "name": "Savaitės pirkiniai",
        "max_chains": 2,
        "is_favorite": True,
        "version": 1,
        "items": items,
        "created_at": datetime.now(timezone.utc),
    })
    print(f"  Ona: sąrašas „Savaitės pirkiniai“ ({len(items)} prekių)")


# ---------------------------------------------------------------
# 4. NEAIŠKŪS SUSIEJIMAI ADMINISTRATORIUI
# ---------------------------------------------------------------

# Tinklų prekės, kurių kataloge NĖRA, bet kurios panašios į esamas.
# Jas susieja tikrasis algoritmas (match_product), o ne ranka.
DEMO_CHAIN_PRODUCTS = [
    {"chain_id": "rimi", "chain_product_code": "RIMI-DEMO-1",
     "name": "DVARO pienas be laktozės 2.5% 1 l", "brand": "Dvaro",
     "category": "milk", "quantity": 1.0, "unit": "l", "price": 1.59},
    {"chain_id": "maxima", "chain_product_code": "MX-DEMO-2",
     "name": "Jogurtas Activia braškių be cukraus 140 g", "brand": "Activia",
     "category": "yogurt", "quantity": 140.0, "unit": "g", "price": 0.99},
    {"chain_id": "iki", "chain_product_code": "IKI-DEMO-3",
     "name": "rokiškio sūris su česnaku 250 g", "brand": "Rokiškio",
     "category": "cheese", "quantity": 250.0, "unit": "g", "price": 2.89},
]


def create_demo_suggestions():
    step("5. Neaiškūs susiejimai administratoriui")
    for row in DEMO_CHAIN_PRODUCTS:
        doc = {
            "chain_id": row["chain_id"],
            "chain_product_code": row["chain_product_code"],
            "name": row["name"],
            "brand": row["brand"],
            "price": row["price"],
            "promo_price": None,
            "card_price": None,
            "in_stock": True,
            "updated_at": datetime.now(timezone.utc),
        }
        doc["_id"] = mongo_db.chain_products.insert_one(doc).inserted_id

        result = match_product({
            "_id": doc["_id"], "name": row["name"], "brand": row["brand"],
            "category": row["category"], "quantity": row["quantity"], "unit": row["unit"],
        })
        if result["product_id"] is not None:
            mongo_db.chain_products.update_one({"_id": doc["_id"]},
                                               {"$set": {"product_id": result["product_id"]}})
        print(f"  {row['name']}  ->  {result['method']} ({result['score']})")


# ---------------------------------------------------------------
# 5. VARTOTOJŲ ĮVYKIAI ATASKAITOMS
# ---------------------------------------------------------------

def create_fake_events():
    step("6. Vartotojų įvykiai (90 dienų)")
    runpy.run_path(str(Path(__file__).parent / "generate_fake_events.py"))


if __name__ == "__main__":
    clear_all()
    load_catalog_and_prices()
    create_users_and_list()
    create_demo_suggestions()
    create_fake_events()

    print("\nParuošta! Prisijungimai:")
    print("  admin@pvz.lt / admin123")
    print("  ona@pvz.lt   / slaptas123")