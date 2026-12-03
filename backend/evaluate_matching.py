# Patikrina, kaip gerai veikia susiejimas su tikrais tinklų failais.
# Nieko neįrašo į duomenų bazes. Paleisti: python evaluate_matching.py

import csv
from collections import Counter
from pathlib import Path

from db import mongo_db
from matching import find_candidates, similarity, AUTO_THRESHOLD, SUGGEST_THRESHOLD

DATA_DIR = Path(__file__).parent.parent / "data"


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# Teisingi atsakymai: (tinklas, tinklo kodas) -> kanoninės prekės EAN
p_to_ean = {r["product_id"]: r["ean"] for r in read_csv(DATA_DIR / "canonical_products.csv")}
answers = {
    (r["chain"], r["chain_product_code"]): p_to_ean[r["product_id"]]
    for r in read_csv(DATA_DIR / "matching_answers.csv")
}

# EAN -> prekės _id Mongo
ean_to_id = {p["ean"]: p["_id"] for p in mongo_db.products.find({}, {"ean": 1})}


def decide(cp):
    """Tas pats sprendimas kaip match_product, tik nieko neįrašo."""
    if cp.get("ean") and cp["ean"] in ean_to_id:
        return "ean", str(ean_to_id[cp["ean"]])

    candidates = find_candidates(cp)
    if not candidates:
        return "new", None

    best = max(candidates, key=lambda c: similarity(cp["name"], c["name"]))
    score = similarity(cp["name"], best["name"])
    if score >= AUTO_THRESHOLD:
        return "auto", best["product_id"]
    if score >= SUGGEST_THRESHOLD:
        return "suggestion", best["product_id"]
    return "new", None


first_week = sorted((DATA_DIR / "chains").iterdir())[0]
print(f"Tikrinama savaitė: {first_week.name}\n")

stats = Counter()
mistakes = []

for file in sorted(first_week.glob("*.csv")):
    for row in read_csv(file):
        cp = {
            "name": row["name"],
            "brand": row["brand"],
            "category": row["category"],
            "quantity": float(row["quantity"]),
            "unit": row["unit"],
            "ean": row["ean"] or None,
        }
        method, product_id = decide(cp)
        correct_id = str(ean_to_id[answers[(row["chain"], row["chain_product_code"])]])

        stats[method] += 1
        if product_id == correct_id:
            stats[method + "_ok"] += 1
        elif method in ("ean", "auto"):
            mistakes.append(f"{row['chain']}: {row['name']}  ({method})")

total = sum(stats[m] for m in ("ean", "auto", "suggestion", "new"))
print(f"Iš viso prekių:        {total}")
print(f"Pagal EAN:             {stats['ean']}  (teisingai {stats['ean_ok']})")
print(f"Automatiškai (ES):     {stats['auto']}  (teisingai {stats['auto_ok']})")
print(f"Administratoriui:      {stats['suggestion']}  (siūloma teisinga {stats['suggestion_ok']})")
print(f"Nauja prekė:           {stats['new']}")

if mistakes:
    print(f"\nKlaidingi susiejimai ({len(mistakes)}):")
    for m in mistakes[:15]:
        print("  ", m)