from pymongo import ASCENDING
from db import mongo_db

COLLECTIONS = [
    "chains",
    "categories",
    "products",
    "chain_products",
    "match_suggestions",
    "users",
    "shopping_lists",
]


def init_mongo():
    # 1. Sukuriam kolekcijas, kurių dar nėra
    existing = mongo_db.list_collection_names()
    for name in COLLECTIONS:
        if name not in existing:
            mongo_db.create_collection(name)

    # 2. Indeksai
    # EAN unikalus, bet tik toms prekėms, kurios EAN turi
    mongo_db.products.create_index(
        "ean", unique=True, name="ean_unique",
        partialFilterExpression={"ean": {"$type": "string"}},
    )
    mongo_db.products.create_index("category_id", name="category_id")

    # Tas pats tinklo kodas viename tinkle negali kartotis
    mongo_db.chain_products.create_index(
        [("chain_id", ASCENDING), ("chain_product_code", ASCENDING)],
        unique=True, name="chain_code_unique",
    )
    mongo_db.chain_products.create_index("product_id", name="product_id")

    # Vienas el. paštas = vienas vartotojas
    mongo_db.users.create_index("email", unique=True, name="email_unique")

    mongo_db.shopping_lists.create_index("user_id", name="user_id")
    mongo_db.match_suggestions.create_index("status", name="status")


if __name__ == "__main__":
    init_mongo()
    for name in COLLECTIONS:
        print(name, "→", list(mongo_db[name].index_information().keys()))