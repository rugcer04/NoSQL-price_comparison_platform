# Sugeneruoja netikrus vartotojų įvykius 90 dienų, kad ataskaitos nebūtų tuščios.
# Paleisti: python generate_fake_events.py

import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from db import mongo_db, get_clickhouse
from events import COLUMNS

random.seed(7)   # kas kartą tie patys duomenys
DAYS = 90

# Paieškos, kurios randa prekių
FOUND = ["pienas", "kava", "duona", "sviestas", "kiaušiniai", "jogurtas", "sūris",
         "bananai", "makaronai", "arbata", "sultys", "vanduo", "šokoladas",
         "jacobs", "dvaro pienas"]
# Paieškos, kurių sistemoje nėra („ko ieško, bet nėra“)
NOT_FOUND = ["avižų pienas", "migdolų pienas", "tofu", "kombučia",
             "duona be glitimo", "veganiškas sūris"]

users = [str(u["_id"]) for u in mongo_db.users.find({}, {"_id": 1})]
users += [f"demo-{i}" for i in range(1, 31)]       # papildomi „vartotojai“
products = [str(p["_id"]) for p in mongo_db.products.find({}, {"_id": 1})]
lists = [str(l["_id"]) for l in mongo_db.shopping_lists.find({}, {"_id": 1})] or ["demo-list"]

now = datetime.now(timezone.utc)
rows = []

for day in range(DAYS, 0, -1):
    date = now - timedelta(days=day)
    # Aktyvumas pamažu auga (sistema populiarėja)
    count = random.randint(20, 40) + (DAYS - day) // 3

    for _ in range(count):
        event = dict.fromkeys(COLUMNS)
        event["ts"] = date.replace(hour=random.randint(7, 22),
                                   minute=random.randint(0, 59),
                                   second=random.randint(0, 59))
        event["user_id"] = random.choice(users)
        event["event_type"] = random.choices(
            ["login", "search", "product_view", "list_compare", "optimize"],
            weights=[1, 4, 4, 2, 1],
        )[0]

        if event["event_type"] == "search":
            if random.random() < 0.15:
                event["query"] = random.choice(NOT_FOUND)
                event["results_count"] = 0
            else:
                event["query"] = random.choice(FOUND)
                event["results_count"] = random.randint(2, 25)
        elif event["event_type"] == "product_view":
            event["product_id"] = random.choice(products)
        elif event["event_type"] in ("list_compare", "optimize"):
            event["list_id"] = random.choice(lists)
            event["savings"] = Decimal(str(round(random.uniform(0.5, 9.0), 2)))

        rows.append([event[c] for c in COLUMNS])

get_clickhouse().insert("price_comparison.user_events", rows, column_names=COLUMNS)
print(f"Įrašyta {len(rows)} įvykių per {DAYS} dienų")