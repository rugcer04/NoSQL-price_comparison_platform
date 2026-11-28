# Sukuria (arba sukuria iš naujo) Elasticsearch indeksą "products".
# Paleisti iš aplanko backend:  python create_es_index.py

import json
from pathlib import Path

from db import es

INDEX_NAME = "products"
SETTINGS_FILE = Path(__file__).parent / "elasticsearch" / "products_index.json"


def create_index():
    config = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))

    # Indekso kūrimas gali užtrukti ilgiau nei paprasta užklausa,
    # todėl šiam veiksmui leidžiame laukti iki 30 sekundžių
    client = es.options(request_timeout=30)

    # Jei indeksas jau yra – ištriname, kad būtų sukurtas su naujais nustatymais
    if client.indices.exists(index=INDEX_NAME):
        client.indices.delete(index=INDEX_NAME)
        print(f"Senas indeksas '{INDEX_NAME}' ištrintas")

    client.indices.create(
        index=INDEX_NAME,
        settings=config["settings"],
        mappings=config["mappings"],
    )
    print(f"Indeksas '{INDEX_NAME}' sukurtas")


if __name__ == "__main__":
    create_index()