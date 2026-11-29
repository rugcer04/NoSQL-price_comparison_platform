from bson import ObjectId
from db import mongo_db, es
from matching import match_product

TEST_PRODUCT = {"_id": "TEST1", "name": "Dvaro pienas 2.5% 1 l", "brand": "Dvaro",
                "category": "milk", "ean": "4779999999991", "quantity": 1, "unit": "l"}

mongo_db.products.insert_one(dict(TEST_PRODUCT))
doc = {k: v for k, v in TEST_PRODUCT.items() if k != "_id"}
doc["product_id"] = TEST_PRODUCT["_id"]
es.index(index="products", id="TEST1", document=doc)
es.indices.refresh(index="products")

created_products = []    # ką sukūrė testas, kad galėtume ištrinti
chain_product_ids = []

try:
    # 1. Auto
    lidl = {"_id": ObjectId(), "name": "Dvaro Pienas, 2.5%, 1 l", "brand": "Dvaro",
            "category": "milk", "quantity": 1, "unit": "l"}
    print("Lidl:", match_product(lidl))

    # 2. Suggestion: turi atsirasti įrašas match_suggestions
    rimi = {"_id": ObjectId(), "name": "DVARO pienas 3.2% 1 l", "brand": "Dvaro",
            "category": "milk", "quantity": 1, "unit": "l"}
    chain_product_ids.append(rimi["_id"])
    print("\nRimi:", match_product(rimi))
    print("   match_suggestions:",
          mongo_db.match_suggestions.find_one({"chain_product_id": rimi["_id"]}, {"_id": 0}))

    # Ta pati prekė antrą kartą (pvz., kitos savaitės importas): neturi atsirasti dublikato
    match_product(rimi)
    print("   pasiūlymų po antro karto:",
          mongo_db.match_suggestions.count_documents({"chain_product_id": rimi["_id"]}))

    # 3. New: turi atsirasti nauja prekė
    iki = {"_id": ObjectId(), "name": "rokiškio naminis pienas 3.5% 1 l", "brand": "Rokiškio",
           "category": "milk", "quantity": 1, "unit": "l"}
    result = match_product(iki)
    created_products.append(result["product_id"])
    print("\nIki:", result)
    print("   nauja prekė:", mongo_db.products.find_one({"_id": result["product_id"]}))

    # 4. Kitas tinklas su ta pačia nauja preke: turi rasti ją automatiškai
    maxima = {"_id": ObjectId(), "name": "Naminis pienas Rokiškio 3.5% 1 l", "brand": "Rokiškio",
              "category": "milk", "quantity": 1, "unit": "l"}
    print("\nMaxima:", match_product(maxima))

finally:
    # Išvalom viską, ką sukūrė testas
    for pid in ["TEST1"] + created_products:
        mongo_db.products.delete_one({"_id": pid})
        es.options(ignore_status=404).delete(index="products", id=pid)
    mongo_db.match_suggestions.delete_many({"chain_product_id": {"$in": chain_product_ids}})