# Patikrina, ar indeksas "products" ieško taip, kaip norime.
# Paleisti iš aplanko backend:  python test_es_index.py

from db import es
from create_es_index import create_index, INDEX_NAME

# Kelios bandomosios prekės
TEST_PRODUCTS = [
    {"product_id": "T1", "name": "Džiugas kietasis sūris 12 mėn. 180 g", "brand": "Džiugas", "category": "cheese"},
    {"product_id": "T2", "name": "Dvaro varškė 9% 200 g", "brand": "Dvaro", "category": "cheese"},
    {"product_id": "T3", "name": "Dvaro pienas 2.5% 1 l", "brand": "Dvaro", "category": "milk"},
    {"product_id": "T4", "name": "Mr.Check spraginti kukurūzai su druska 150 g", "brand": "Mr.Check", "category": "snacks"},
]

# Ko ieškosime ir ką tikimės rasti
TEST_QUERIES = [
    "suris",          # be lietuviškų raidžių -> turi rasti „sūris“
    "varske",         # be raidžių + sinonimas -> turi rasti varškę
    "DVARO",          # didžiosiomis -> turi rasti Dvaro prekes
    "spragėsiai",     # sinonimas -> turi rasti spragintus kukurūzus
]


def main():
    create_index()

    for p in TEST_PRODUCTS:
        es.index(index=INDEX_NAME, id=p["product_id"], document=p)
    es.indices.refresh(index=INDEX_NAME)   # kad prekės iškart būtų matomos paieškai

    for q in TEST_QUERIES:
        result = es.search(
            index=INDEX_NAME,
            query={"multi_match": {"query": q, "fields": ["name", "brand"]}},
        )
        names = [hit["_source"]["name"] for hit in result["hits"]["hits"]]
        print(f"'{q}' -> {names}")

    # Išvalome bandomąsias prekes: sukuriame tuščią indeksą iš naujo
    create_index()


if __name__ == "__main__":
    main()