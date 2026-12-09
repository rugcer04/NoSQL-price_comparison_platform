# Testinių duomenų generatorius.
# 1 dalis: kanoninės prekės  -> data/canonical_products.csv
# 2 dalis: tinklų savaitiniai failai -> data/chains/<savaitė>/<tinklas>.csv

import csv
import random
from datetime import date, timedelta
from itertools import product
from pathlib import Path

from products import PRODUCTS, CATEGORY_NAMES

# Fiksuotas atsitiktinumas: kiekvieną kartą susidaro tie patys failai
random.seed(42)

DATA_DIR = Path(__file__).parent.parent / "data"

# Stulpeliai, kurie rašomi į failus
CANONICAL_COLUMNS = ["product_id", "name", "brand", "category", "kind", "quantity",
                     "unit", "ean", "price", "attributes"]

CHAIN_COLUMNS = ["chain", "price_date", "chain_product_code", "name", "brand", "ean",
                 "category", "quantity", "unit", "price", "promo_price",
                 "promo_from", "promo_until", "card_price", "in_stock"]


# ---------------------------------------------------------------
# 1 DALIS: KANONINĖS PREKĖS
# ---------------------------------------------------------------

def size_text(size, unit):
    """1, 'l' -> '1 l'   |   500, 'g' -> '500 g'"""
    return f"{size} {unit}"


def attribute_text(key, value):
    """Kaip atributas rodomas pavadinime: riebumas su %, kiti – tiesiog reikšmė."""
    if key == "fat_pct":
        return f"{value}%"
    return str(value)


def package_price(size, unit, price_per_unit, is_smallest):
    """Pakuotės kaina iš kainos už 1 kg arba 1 l."""
    if unit in ("g", "ml"):
        amount = size / 1000
    else:
        amount = size

    price = amount * price_per_unit

    # Didesnė pakuotė – 5 % pigesnė už vienetą
    if not is_smallest:
        price = price * 0.95

    return round(price, 2)


def make_ean(number):
    """Unikalus 13 skaitmenų EAN: '477' + numeris, papildytas nuliais."""
    return f"477{number:010d}"


def build_products():
    rows = []
    counter = 1

    for item in PRODUCTS:
        attribute_names = list(item["attributes"].keys())
        attribute_values = list(item["attributes"].values())
        smallest_size = min(item["sizes"])

        for size in item["sizes"]:
            for values in product(*attribute_values):
                attributes = dict(zip(attribute_names, values))

                # Atributai, kaip jie rodomi pavadinime, pvz. ["2.5%"] arba ["malta"]
                attribute_words = [attribute_text(k, v) for k, v in attributes.items()]

                rows.append({
                    "product_id": f"P{counter:03d}",
                    "name": " ".join([item["name"]] + attribute_words + [size_text(size, item["unit"])]),
                    "brand": item["brand"],
                    "category": item["category"],
                    "kind": item["kind"],
                    "quantity": size,
                    "unit": item["unit"],
                    "ean": make_ean(counter),
                    "price": package_price(size, item["unit"], item["price_per_unit"], size == smallest_size),
                    "attributes": ";".join(f"{k}={v}" for k, v in attributes.items()),

                    # Pagalbiniai laukai tinklų pavadinimams (į CSV nerašomi)
                    "base_name": item["name"],
                    "attribute_words": attribute_words,
                })
                counter += 1

    return rows


# ---------------------------------------------------------------
# 2 DALIS: TINKLŲ PAVADINIMŲ STILIAI
# Kiekviena funkcija gauna kanoninę prekę ir grąžina pavadinimą
# taip, kaip jį užrašo tas tinklas.
# ---------------------------------------------------------------

def rimi_name(p):
    """Prekės ženklas DIDŽIOSIOMIS: 'DVARO pienas 2.5% 1 l'"""
    base = p["base_name"]
    if base.startswith(p["brand"]):
        base = p["brand"].upper() + base[len(p["brand"]):]
    return " ".join([base] + p["attribute_words"] + [size_text(p["quantity"], p["unit"])])


def maxima_name(p):
    """Produktas pirmas, prekės ženklas po jo: 'Pienas Dvaro 2.5% 1 l'"""
    base = p["base_name"]
    if base.startswith(p["brand"]):
        rest = base[len(p["brand"]):].strip()           # 'pienas'
        base = rest[0].upper() + rest[1:] + " " + p["brand"]  # 'Pienas Dvaro'
    return " ".join([base] + p["attribute_words"] + [size_text(p["quantity"], p["unit"])])


def lidl_name(p):
    """Kiekvienas žodis iš didžiosios, kableliai tarp dalių: 'Dvaro Pienas, 2.5%, 1 l'"""
    def capitalize_words(text):
        return " ".join(word[0].upper() + word[1:] for word in text.split())

    parts = [capitalize_words(p["base_name"])]
    for word in p["attribute_words"]:
        parts.append(capitalize_words(word))
    parts.append(size_text(p["quantity"], p["unit"]))   # vienetai lieka mažosiomis
    return ", ".join(parts)


def iki_name(p):
    """Viskas mažosiomis: 'dvaro pienas 2.5% 1 l'"""
    return p["name"].lower()


# ---------------------------------------------------------------
# 3 DALIS: TINKLŲ NUSTATYMAI IR ASORTIMENTAS
# ---------------------------------------------------------------

CHAINS = {
    "rimi":   {"name": "Rimi",   "prefix": "RIMI", "price_factor": 1.05, "name_style": rimi_name},
    "maxima": {"name": "Maxima", "prefix": "MX",   "price_factor": 1.00, "name_style": maxima_name},
    "lidl":   {"name": "Lidl",   "prefix": "LIDL", "price_factor": 0.95, "name_style": lidl_name},
    "iki":    {"name": "Iki",    "prefix": "IKI",  "price_factor": 1.02, "name_style": iki_name},
}

ASSORTMENT_SHARE = 0.85   # tinklas turi ~85 % prekių
NO_EAN_SHARE = 0.20       # ~20 % prekių be EAN
CARD_SHARE = 0.15         # ~15 % prekių turi kainą su lojalumo kortele
CARD_DISCOUNT = 0.90      # kaina su kortele – 10 % pigiau


def build_chain_catalog(chain, settings, canonical):
    """Tinklo asortimentas: kas NESIKEIČIA iš savaitės į savaitę."""
    catalog = []

    # Unikalūs atsitiktiniai tinklo kodai, pvz. RIMI-48213
    codes = random.sample(range(10000, 99999), len(canonical))

    for p, code in zip(canonical, codes):
        # Ne visas prekes tinklas turi
        if random.random() > ASSORTMENT_SHARE:
            continue

        catalog.append({
            "product": p,
            "chain_product_code": f"{settings['prefix']}-{code}",
            "name": settings["name_style"](p),
            # Pradinė kaina: bazinė × tinklo koeficientas × ±3 % atsitiktinumo
            "start_price": p["price"] * settings["price_factor"] * random.uniform(0.97, 1.03),
            # Kai kurios prekės be EAN (CSV faile tuščias laukas)
            "ean": "" if random.random() < NO_EAN_SHARE else p["ean"],
            # Kai kurios prekės turi kainą su kortele
            "has_card_price": random.random() < CARD_SHARE,
        })

    return catalog


# ---------------------------------------------------------------
# 4 DALIS: SAVAITINIAI FAILAI SU AKCIJOMIS
# ---------------------------------------------------------------

FIRST_WEEK_START = date(2026, 9, 1)   # pirmos savaitės pradžia
WEEKS = 13                             # rugsėjis: 4 savaitės

INFLATION_PER_WEEK = 0.002   # kaina kyla 0,2 % per savaitę
PROMO_SHARE = 0.10           # ~10 % prekių kas savaitę turi akciją
PROMO_MIN, PROMO_MAX = 0.15, 0.40   # akcija: 15–40 % pigiau
OUT_OF_STOCK_SHARE = 0.03    # ~3 % prekių kartais nėra prekyboje


def build_week(chain, catalog, week_number, week_start):
    """Vienos savaitės tinklo failo eilutės."""
    rows = []
    week_end = week_start + timedelta(days=6)

    for item in catalog:
        # Kaina: pradinė kaina, pakilusi per infliaciją, ±0,3 % svyravimas
        price = item["start_price"] * (1 + INFLATION_PER_WEEK) ** week_number
        price = round(price * random.uniform(0.997, 1.003), 2)

        # Akcija šią savaitę?
        if random.random() < PROMO_SHARE:
            discount = random.uniform(PROMO_MIN, PROMO_MAX)
            promo_price = round(price * (1 - discount), 2)
            promo_from = week_start.isoformat()
            promo_until = week_end.isoformat()
        else:
            promo_price, promo_from, promo_until = "", "", ""

        card_price = round(price * CARD_DISCOUNT, 2) if item["has_card_price"] else ""
        in_stock = "false" if random.random() < OUT_OF_STOCK_SHARE else "true"

        p = item["product"]
        rows.append({
            "chain": chain,
            "price_date": week_start.isoformat(),   # nuo kada galioja šios eilutės kaina
            "chain_product_code": item["chain_product_code"],
            "name": item["name"],
            "brand": p["brand"],
            "ean": item["ean"],
            "category": p["category"],
            "quantity": p["quantity"],
            "unit": p["unit"],
            "price": price,
            "promo_price": promo_price,
            "promo_from": promo_from,
            "promo_until": promo_until,
            "card_price": card_price,
            "in_stock": in_stock,
        })

    return rows


# ---------------------------------------------------------------
# 5 DALIS: TINKLŲ IR KATEGORIJŲ SĄRAŠAI (MongoDB kolekcijoms)
# ---------------------------------------------------------------

def build_chains_list():
    """Tinklų sąrašas: kodas ir pavadinimas."""
    return [{"code": code, "name": settings["name"]} for code, settings in CHAINS.items()]


def build_categories_list():
    """Kategorijų sąrašas: kodas, lietuviškas pavadinimas ir atributų raktai."""
    attributes_by_category = {}

    for item in PRODUCTS:
        category = item["category"]
        if category not in attributes_by_category:
            attributes_by_category[category] = []
        # Surenkame visus šios kategorijos atributų raktus be pasikartojimų
        for key in item["attributes"]:
            if key not in attributes_by_category[category]:
                attributes_by_category[category].append(key)

    return [
        {
            "code": category,
            "name": CATEGORY_NAMES.get(category, category),   # jei pavadinimo nėra – kodas
            "attributes": ";".join(keys),
        }
        for category, keys in attributes_by_category.items()
    ]


# ---------------------------------------------------------------
# IŠSAUGOJIMAS
# ---------------------------------------------------------------

def save_csv(rows, columns, path):
    path.parent.mkdir(parents=True, exist_ok=True)   # sukuria aplankus, jei jų nėra

    with open(path, "w", newline="", encoding="utf-8") as f:
        # extrasaction="ignore" – pagalbiniai laukai į failą nerašomi
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    print(f"Išsaugota {len(rows)} eilučių -> {path}")


if __name__ == "__main__":
    canonical = build_products()
    save_csv(canonical, CANONICAL_COLUMNS, DATA_DIR / "canonical_products.csv")

    # Tinklų ir kategorijų sąrašai
    save_csv(build_chains_list(), ["code", "name"], DATA_DIR / "chains.csv")
    save_csv(build_categories_list(), ["code", "name", "attributes"], DATA_DIR / "categories.csv")

    # Kiekvieno tinklo asortimentas sudaromas vieną kartą
    catalogs = {}
    all_answers = []
    for chain, settings in CHAINS.items():
        catalogs[chain] = build_chain_catalog(chain, settings, canonical)
        for item in catalogs[chain]:
            all_answers.append({
                "chain": chain,
                "chain_product_code": item["chain_product_code"],
                "product_id": item["product"]["product_id"],
            })

    # Teisingi atsakymai: kuri tinklo prekė atitinka kurią kanoninę
    save_csv(all_answers, ["chain", "chain_product_code", "product_id"], DATA_DIR / "matching_answers.csv")

    # Savaitiniai failai, pvz. data/chains/2026-09-1_week/rimi.csv
    for week_number in range(WEEKS):
        week_start = FIRST_WEEK_START + timedelta(weeks=week_number)
        # Savaitės numeris MĖNESIO viduje (1–5): 2026-10-06 -> 2026-10-1_week.
        # Taip aplankai rikiuojasi teisinga tvarka (import_prices.py juos ima iš eilės)
        week_of_month = (week_start.day - 1) // 7 + 1
        folder = DATA_DIR / "chains" / f"{week_start:%Y-%m}-{week_of_month}_week"

        for chain in CHAINS:
            rows = build_week(chain, catalogs[chain], week_number, week_start)
            save_csv(rows, CHAIN_COLUMNS, folder / f"{chain}.csv")
