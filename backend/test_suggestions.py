import sys
from datetime import datetime, timezone

from bson import ObjectId
from db import mongo_db, es


def create():
    # Viena kanoninė prekė
    product_id = ObjectId()
    mongo_db.products.insert_one({
        "_id": product_id, "name": "Dvaro pienas 2.5% 1 l", "brand": "Dvaro",
        "category_id": "milk", "quantity": 1, "unit": "l", "attributes": {}, "test": True,
    })

    # Dvi tinklų prekės ir po pasiūlymą kiekvienai
    for name, chain in [("DVARO pienas 3.2% 1 l", "rimi"), ("dvaro kefyras 2.5% 1 l", "iki")]:
        cp_id = ObjectId()
        mongo_db.chain_products.insert_one({
            "_id": cp_id, "chain_id": chain, "chain_product_code": f"TEST-{cp_id}",
            "name": name, "brand": "Dvaro", "category": "milk",
            "quantity": 1, "unit": "l", "test": True,
        })
        mongo_db.match_suggestions.insert_one({
            "chain_product_id": cp_id, "suggested_product_id": product_id,
            "score": 0.67, "status": "pending",
            "created_at": datetime.now(timezone.utc), "test": True,
        })
    print("Sukurta: 1 prekė, 2 tinklų prekės, 2 pasiūlymai")


def clean():
    # Prekės, sukurtos testui, ir prekės, kurias sukūrė „Atmesti“
    ids = {p["_id"] for p in mongo_db.products.find({"test": True}, {"_id": 1})}
    for cp in mongo_db.chain_products.find({"test": True}, {"product_id": 1}):
        if cp.get("product_id"):
            ids.add(cp["product_id"])

    for pid in ids:
        mongo_db.products.delete_one({"_id": pid})
        es.options(ignore_status=404).delete(index="products", id=str(pid))
    mongo_db.chain_products.delete_many({"test": True})
    mongo_db.match_suggestions.delete_many({"test": True})
    print("Išvalyta")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "clean":
        clean()
    else:
        create()