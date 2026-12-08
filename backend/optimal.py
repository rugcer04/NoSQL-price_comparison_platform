# Optimalus krepšelis:
#   GET /api/lists/{list_id}/optimal?max_chains=2
# Padalina pirkinius tarp kelių tinklų taip, kad bendra suma būtų mažiausia.

import json
from itertools import combinations

from fastapi import APIRouter, Depends, Query

from auth import get_current_user
from compare import build_comparison
from db import redis_client
from lists import get_own_list
from events import log_event

router = APIRouter(prefix="/api/lists", tags=["Palyginimas"])

CACHE_SECONDS = 3600


def best_split(comparison: dict, max_chains: int) -> dict:
    chains = comparison["chains"]
    if not chains:
        return {"max_chains": max_chains, "total": 0, "stores": [], "missing": [],
                "best_single": None, "savings": None}

    names = {c["chain_id"]: c["chain_name"] for c in chains}

    # Kiekvienai sąrašo prekei: kiek ji kainuoja kiekviename tinkle
    titles = {}   # item_id -> pavadinimas
    offers = {}   # item_id -> {chain_id: prekės eilutė iš palyginimo}
    for chain in chains:
        for item in chain["items"]:
            titles[item["item_id"]] = item["title"]
            offers.setdefault(item["item_id"], {})[chain["chain_id"]] = item
        for item in chain["missing"]:
            titles[item["item_id"]] = item["title"]

    # Perrenkam visus tinklų rinkinius nuo 1 iki max_chains dydžio
    best = None
    for size in range(1, min(max_chains, len(chains)) + 1):
        for combo in combinations(names, size):
            plan = {chain_id: [] for chain_id in combo}
            missing, total = [], 0.0

            for item_id, title in titles.items():
                options = [(cid, offers.get(item_id, {}).get(cid)) for cid in combo]
                options = [(cid, offer) for cid, offer in options if offer]
                if not options:
                    missing.append({"item_id": item_id, "title": title})
                    continue
                # Pirmenybė tikrai prekei, o ne pakaitalui; tada pigiausia
                cid, offer = min(options, key=lambda o: (o[1]["is_substitute"], o[1]["line_total"]))
                plan[cid].append(offer)
                total += offer["line_total"]

            # Geriausias: mažiausiai trūkstamų, tada mažiausia suma
            score = (len(missing), round(total, 2))
            if best is None or score < best[0]:
                best = (score, plan, missing)

    (_, total), plan, missing = best

    stores = [
        {
            "chain_id": cid,
            "chain_name": names[cid],
            "total": round(sum(i["line_total"] for i in items), 2),
            "items": items,
        }
        for cid, items in plan.items() if items     # tinklų, kuriuose nieko nepirksi, nerodom
    ]
    stores.sort(key=lambda s: s["total"], reverse=True)

    # Palyginimas su geriausiu vienu tinklu (draugės palyginimo pirmas)
    single = chains[0]
    best_single = {
        "chain_id": single["chain_id"],
        "chain_name": single["chain_name"],
        "total": single["total"],
        "missing_count": len(single["missing"]),
    }
    savings = None
    if len(missing) <= len(single["missing"]):
        savings = round(single["total"] - total, 2)

    return {
        "max_chains": max_chains,
        "total": total,
        "stores": stores,
        "missing": missing,
        "best_single": best_single,
        "savings": savings,
    }


@router.get(
    "/{list_id}/optimal",
    summary="Optimalus krepšelis",
    description="Padalina sąrašo prekes tarp ne daugiau kaip max_chains tinklų taip, "
                "kad bendra suma būtų mažiausia. Jei max_chains nenurodytas, imamas "
                "iš sąrašo nustatymų. Rezultatas laikomas Redis cache 1 val.",
)
def optimal(
    list_id: str,
    max_chains: int | None = Query(default=None, ge=1),
    user: dict = Depends(get_current_user),
):
    shopping_list = get_own_list(list_id, user)
    k = max_chains or shopping_list["max_chains"]

    # Tas pats principas kaip palyginime + tinklų skaičius
    price_version = redis_client.get("price_version") or "0"
    cards = ",".join(sorted(user.get("loyalty_cards", [])))
    cache_key = f"optimal:{list_id}:{shopping_list['version']}:{price_version}:{cards}:{k}"

    cached = redis_client.get(cache_key)
    if cached:
        result = json.loads(cached)
    else:
        result = best_split(build_comparison(shopping_list, user), k)
        redis_client.setex(cache_key, CACHE_SECONDS, json.dumps(result))

    log_event("optimize", user_id=user["_id"], list_id=list_id, savings=result["savings"])
    return result