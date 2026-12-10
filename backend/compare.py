# Krepšelio palyginimas.
#   GET /api/lists/{list_id}/compare
# Kiekvienam tinklui suskaičiuoja, kiek kainuotų visas pirkinių sąrašas.

import json

from fastapi import APIRouter, Depends

from auth import get_current_user
from db import mongo_db, redis_client
from lists import generic_query, get_own_list, full_list
from events import log_event
from api_examples import example, COMPARE_EXAMPLE

router = APIRouter(prefix="/api/lists", tags=["Palyginimas"])

CACHE_SECONDS = 3600   # rezultatas cache'e galioja 1 val.


# ---------------------------------------------------------------
# KAINOS VARTOTOJUI
# ---------------------------------------------------------------

def package_amount(product):
    """Kiek kg, l arba vnt. yra pakuotėje: 500 g -> 0.5, 2 l -> 2."""
    if product["unit"] in ("g", "ml"):
        return product["quantity"] / 1000
    return product["quantity"]


def user_price(offer, user_cards):
    """Kaina, kurią mokėtų šis vartotojas.
    Grąžina (kaina, ar akcija, ar kortelės kaina)."""
    price, is_promo, is_card = offer["price"], False, False

    # Akcija, jei ji pigesnė už įprastą kainą
    if offer.get("promo_price") is not None and offer["promo_price"] < price:
        price, is_promo = offer["promo_price"], True

    # Kortelės kaina – tik jei vartotojas turi to tinklo kortelę
    if (offer["chain_id"] in user_cards
            and offer.get("card_price") is not None
            and offer["card_price"] < price):
        price, is_promo, is_card = offer["card_price"], False, True

    return price, is_promo, is_card


# ---------------------------------------------------------------
# 5.2 PIGIAUSIO VARIANTO PARINKIMAS
# ---------------------------------------------------------------

def cheapest_offer(offers, products, user_cards):
    """Iš kelių tinkančių pasiūlymų parenka pigiausią PAGAL VIENETO KAINĄ (€/kg, €/l),
    nes didesnė pakuotė ne visada pigesnė. Grąžina (pasiūlymas, kaina, akcija, kortelė)."""
    best = None
    for offer in offers:
        price, is_promo, is_card = user_price(offer, user_cards)
        unit_price = price / package_amount(products[offer["product_id"]])
        if best is None or unit_price < best[0]:
            best = (unit_price, offer, price, is_promo, is_card)
    return best[1:] if best else None


# ---------------------------------------------------------------
# 5.3 PALYGINIMAS
# ---------------------------------------------------------------

def build_comparison(shopping_list, user):
    user_cards = user.get("loyalty_cards", [])
    items = shopping_list.get("items", [])

    # Prekių pavadinimai sąraše (kad sutaptų su „Mano sąrašai“)
    titles = {i["item_id"]: i["title"] for i in full_list(shopping_list)["items"]}

    # 1. Kiekvienai sąrašo prekei: kurios katalogo prekės tinka ir kokia kategorija
    specific_ids = [i["product_id"] for i in items if i["type"] == "specific"]
    specific_products = {p["_id"]: p for p in mongo_db.products.find({"_id": {"$in": specific_ids}})}

    needs = []   # [(sąrašo prekė, tinkančių prekių ID, kategorija, prekė)]
    for item in items:
        if item["type"] == "specific":
            product = specific_products.get(item["product_id"])
            candidates = [item["product_id"]] if product else []
            category = product["category_id"] if product else None
            kind = product.get("kind") if product else None
        else:
            # 5.2: bendrai prekei tinka visos prekės pagal kategoriją ir filtrus
            query = generic_query(item["category_id"], item.get("filters", {}))
            candidates = [p["_id"] for p in mongo_db.products.find(query, {"_id": 1})]
            category = item["category_id"]
            kind = item.get("filters", {}).get("kind")
        needs.append((item, candidates, category, kind))

    # 2. Visos susijusių kategorijų prekės ir jų pasiūlymai tinkluose – DVI užklausos
    categories = {category for _, _, category, _ in needs if category}
    products = {p["_id"]: p for p in mongo_db.products.find({"category_id": {"$in": list(categories)}})}
    offers = list(mongo_db.chain_products.find({
        "product_id": {"$in": list(products)},
        "in_stock": True,
    }))

    # Pasiūlymai sugrupuoti: (tinklas, prekė) -> pasiūlymas
    offer_by_chain_product = {(o["chain_id"], o["product_id"]): o for o in offers}

    # 3. Kiekvienam tinklui
    chains = []
    for chain in mongo_db.chains.find():
        chain_id = chain["_id"]
        chain_items, missing, total = [], [], 0.0

        for item, candidates, category, kind in needs:
            item_id = str(item["item_id"])
            title = titles.get(item_id, "")

            # a) Tinkančios prekės šiame tinkle
            matching = [offer_by_chain_product[(chain_id, pid)]
                        for pid in candidates if (chain_id, pid) in offer_by_chain_product]
            is_substitute = False

            # b) Jei nėra – pakaitalas: ta pati prekė (pvz. kitos firmos bulvės),
            #    o ne bet kas iš kategorijos (ne svogūnai vietoj bulvių) (FR6)
            if not matching and category:
                matching = [o for o in offers
                            if o["chain_id"] == chain_id
                            and products[o["product_id"]]["category_id"] == category
                            and (kind is None or products[o["product_id"]].get("kind") == kind)]
                is_substitute = True

            chosen = cheapest_offer(matching, products, user_cards)
            if chosen is None:
                missing.append({"item_id": item_id, "title": title})
                continue

            offer, price, is_promo, is_card = chosen
            line_total = round(price * item["qty"], 2)
            total += line_total
            chain_items.append({
                "item_id": item_id,
                "title": title,
                "product_name": offer["name"],          # kaip prekė vadinasi tinkle
                "qty": item["qty"],
                "price": price,
                "line_total": line_total,
                "is_promo": is_promo,
                "is_card_price": is_card,
                "is_substitute": is_substitute,
            })

        chains.append({
            "chain_id": chain_id,
            "chain_name": chain["name"],
            "total": round(total, 2),
            "items": chain_items,
            "missing": missing,
        })

    # 4. Pirmiausia tinklai, kuriuose yra viskas, tada – pagal sumą
    chains.sort(key=lambda c: (len(c["missing"]), c["total"]))

    return {
        "cheapest_chain_id": chains[0]["chain_id"] if items and chains else None,
        "chains": chains if items else [],
    }


# ---------------------------------------------------------------
# ENDPOINTAS SU REDIS CACHE
# ---------------------------------------------------------------

def comparison_savings(result: dict) -> float | None:
    """Kiek sutaupoma, renkantis pigiausią tinklą vietoj brangiausio
    (tik tinklai, kuriuose yra visos prekės)."""
    complete = [c["total"] for c in result["chains"] if not c["missing"]]
    if len(complete) < 2:
        return None
    return round(max(complete) - min(complete), 2)

@router.get(
    "/{list_id}/compare",
    summary="Krepšelio palyginimas",
    description="Kiekvienam tinklui suskaičiuoja visos sąrašo kainą. Bendrai prekei "
                "parenkamas pigiausias variantas pagal vieneto kainą, kortelės kaina "
                "taikoma tik jei vartotojas turi tą kortelę, trūkstamoms prekėms "
                "siūlomas pakaitalas - ta pati prekė kito gamintojo. Rezultatas laikomas "
                "Redis cache 1 val.",
    responses=example(COMPARE_EXAMPLE),
)
def compare_list(list_id: str, user: dict = Depends(get_current_user)):
    shopping_list = get_own_list(list_id, user)

    # Cache raktas pasikeičia, jei pasikeitė sąrašas (version), kainos (price_version)
    # arba vartotojo kortelės – tada senas rezultatas tiesiog nebenaudojamas
    price_version = redis_client.get("price_version") or "0"
    cards = ",".join(sorted(user.get("loyalty_cards", [])))
    cache_key = f"compare:{list_id}:{shopping_list['version']}:{price_version}:{cards}"

    cached = redis_client.get(cache_key)
    if cached:
        result = json.loads(cached)
    else:
        result = build_comparison(shopping_list, user)
        redis_client.setex(cache_key, CACHE_SECONDS, json.dumps(result))

    log_event("list_compare", user_id=user["_id"], list_id=list_id,
              savings=comparison_savings(result))
    return result
