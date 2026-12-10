# 7.3 Kainų ataskaitos (ClickHouse + Redis cache). Tik administratoriui.
# Endpointai prijungiami main.py faile:  app.include_router(price_reports_router)
#
# Laikotarpis skaičiuojamas nuo paskutinio importo (kaip ir kainų istorija):
#   week = paskutinė savaitė, month = 4 savaitės, quarter = 13 savaičių (3 mėn.)

import json
import math
from typing import Literal

from fastapi import APIRouter, Depends, Query

from auth import require_admin
from db import mongo_db, redis_client, get_clickhouse
from api_examples import example, CATEGORY_CHANGE_EXAMPLE

router = APIRouter(
    prefix="/api/reports/prices",
    tags=["Ataskaitos: kainos"],
    dependencies=[Depends(require_admin)],   # visi šio failo endpointai – tik administratoriui
)

CACHE_SECONDS = 3600   # ataskaitos cache galioja 1 val.
PERIOD_WEEKS = {"week": 1, "month": 4, "quarter": 13}
Period = Literal["week", "month", "quarter"]

PERIOD_QUERY = Query("month", description="Laikotarpis: week (savaitė), month (mėnuo), quarter (3 mėn.)")


# ---------------------------------------------------------------
# PAGALBINĖS FUNKCIJOS
# ---------------------------------------------------------------

def cached_report(name, period, category, build):
    """Grąžina ataskaitą iš Redis cache arba ją suskaičiuoja ir išsaugo.
    Po naujo importo price_version pasikeičia -> senas rezultatas nebenaudojamas."""
    price_version = redis_client.get("price_version") or "0"
    cache_key = f"report:{name}:{period}:{category or 'all'}:{price_version}"

    cached = redis_client.get(cache_key)
    if cached:
        return json.loads(cached)

    result = build()
    redis_client.setex(cache_key, CACHE_SECONDS, json.dumps(result))
    return result


def run_query(sql, period, category=""):
    """Vykdo ClickHouse užklausą su laikotarpio dienomis ir kategorija."""
    parameters = {"days": PERIOD_WEEKS[period] * 7, "category": category or ""}
    return get_clickhouse().query(sql, parameters=parameters).result_rows


def pct(value):
    """0.123456 -> 0.1  |  NaN (nėra duomenų) -> None"""
    return None if value is None or math.isnan(value) else round(value, 1)


def category_names():
    return {c["_id"]: c["name"] for c in mongo_db.categories.find()}


def chain_names():
    return {c["_id"]: c["name"] for c in mongo_db.chains.find()}


# ---------------------------------------------------------------
# 1. KAINŲ POKYTIS PAGAL KATEGORIJĄ
# ---------------------------------------------------------------

# Lyginama vidutinė ĮPRASTA kaina pirmą ir paskutinę laikotarpio savaitę
# (akcijos neįskaičiuojamos, kad viena akcija neiškreiptų rezultato).
CATEGORY_CHANGE_SQL = """
    WITH
        (SELECT max(ts) FROM price_comparison.price_events) AS last_ts,
        (SELECT min(ts) FROM price_comparison.price_events
         WHERE ts >= (SELECT max(ts) FROM price_comparison.price_events) - toIntervalDay({days:UInt32})
        ) AS first_ts
    SELECT
        category,
        avgIf(toFloat64(regular_price), ts = first_ts) AS avg_before,
        avgIf(toFloat64(regular_price), ts = last_ts)  AS avg_after,
        toDate(first_ts) AS date_from,
        toDate(last_ts)  AS date_to
    FROM price_comparison.price_events
    WHERE ts = first_ts OR ts = last_ts
    GROUP BY category
"""


@router.get(
    "/category-change",
    summary="Kainų pokytis pagal kategoriją",
    description="Kiek procentų pakito vidutinė įprasta kaina kiekvienoje kategorijoje "
                "per laikotarpį (pirma ir paskutinė savaitė). Rezultatas Redis cache 1 val.",
    responses=example(CATEGORY_CHANGE_EXAMPLE),
)
def category_change(period: Period = PERIOD_QUERY):
    def build():
        names = category_names()
        rows = run_query(CATEGORY_CHANGE_SQL, period)
        categories = [
            {
                "category": category,
                "category_name": names.get(category, category),
                "avg_before": round(before, 2),
                "avg_after": round(after, 2),
                "change_pct": pct((after / before - 1) * 100),
            }
            for category, before, after, _, _ in rows
        ]
        categories.sort(key=lambda c: c["change_pct"], reverse=True)   # labiausiai pabrangusios pirmos
        return {
            "period": period,
            "date_from": rows[0][3].isoformat() if rows else None,
            "date_to": rows[0][4].isoformat() if rows else None,
            "categories": categories,
        }

    return cached_report("category_change", period, None, build)


# ---------------------------------------------------------------
# 2. PIGIAUSIAS TINKLAS PAGAL KATEGORIJĄ
# ---------------------------------------------------------------

# Vidinė užklausa: kiekvienai prekei ir savaitei – kuris tinklas tą savaitę pigiausias
#   (kaina lentynoje: akcijos kaina, jei yra, kitaip įprasta; tik prekės, esančios bent 2 tinkluose).
# Išorinė užklausa: kiek kartų kiekvienas tinklas „laimėjo“ kiekvienoje kategorijoje.
CHEAPEST_CHAIN_SQL = """
    SELECT category, cheapest_chain, count() AS wins
    FROM (
        SELECT
            ts,
            product_id,
            any(category) AS category,
            argMin(chain, toFloat64(ifNull(promo_price, regular_price))) AS cheapest_chain
        FROM price_comparison.price_events
        WHERE product_id != ''
          AND ts > (SELECT max(ts) FROM price_comparison.price_events) - toIntervalDay({days:UInt32})
        GROUP BY ts, product_id
        HAVING count() >= 2
    )
    GROUP BY category, cheapest_chain
"""


@router.get(
    "/cheapest-chain",
    summary="Pigiausias tinklas pagal kategoriją",
    description="Kiekvienai prekei ir savaitei randamas pigiausias tinklas, tada "
                "skaičiuojama, kiek kartų kiekvienas tinklas buvo pigiausias kategorijoje. "
                "Rezultatas Redis cache 1 val.",
)
def cheapest_chain(period: Period = PERIOD_QUERY):
    def build():
        cat_names, ch_names = category_names(), chain_names()

        # {"coffee": {"lidl": 40, "maxima": 12, ...}, ...}
        wins = {}
        for category, chain, count in run_query(CHEAPEST_CHAIN_SQL, period):
            wins.setdefault(category, {})[chain] = count

        categories = []
        for category, by_chain in wins.items():
            total = sum(by_chain.values())
            best = max(by_chain, key=by_chain.get)
            categories.append({
                "category": category,
                "category_name": cat_names.get(category, category),
                "cheapest_chain": best,
                "cheapest_chain_name": ch_names.get(best, best),
                "share_pct": pct(by_chain[best] / total * 100),   # kiek % atvejų pigiausias
                "shares": {chain: pct(count / total * 100) for chain, count in by_chain.items()},
            })
        categories.sort(key=lambda c: c["category_name"])
        return {"period": period, "categories": categories}

    return cached_report("cheapest_chain", period, None, build)


# ---------------------------------------------------------------
# 3. AKCIJOS PAGAL TINKLĄ
# ---------------------------------------------------------------

PROMOTIONS_SQL = """
    SELECT
        chain,
        uniqExactIf(chain_product_id, promo_price IS NOT NULL)     AS promo_products,
        countIf(promo_price IS NOT NULL) / count() * 100            AS promo_share,
        avgIf((toFloat64(regular_price) - toFloat64(promo_price)) / toFloat64(regular_price) * 100,
              promo_price IS NOT NULL)                              AS avg_discount,
        maxIf((toFloat64(regular_price) - toFloat64(promo_price)) / toFloat64(regular_price) * 100,
              promo_price IS NOT NULL)                              AS max_discount
    FROM price_comparison.price_events
    WHERE ts > (SELECT max(ts) FROM price_comparison.price_events) - toIntervalDay({days:UInt32})
      AND ({category:String} = '' OR category = {category:String})
    GROUP BY chain
    ORDER BY chain
"""


@router.get(
    "/promotions",
    summary="Akcijos pagal tinklą",
    description="Kiekvienam tinklui: kiek prekių turėjo akciją, kokia dalis visų kainų "
                "buvo akcijinės, vidutinė ir didžiausia nuolaida. Galima apriboti "
                "kategorija. Rezultatas Redis cache 1 val.",
)
def promotions(
    period: Period = PERIOD_QUERY,
    category: str | None = Query(None, description="Kategorijos kodas, pvz. „coffee“"),
):
    def build():
        names = chain_names()
        return {
            "period": period,
            "category": category,
            "chains": [
                {
                    "chain": chain,
                    "chain_name": names.get(chain, chain),
                    "promo_products": promo_products,
                    "promo_share_pct": pct(share),
                    "avg_discount_pct": pct(avg_discount),
                    "max_discount_pct": pct(max_discount) if promo_products else None,
                }
                for chain, promo_products, share, avg_discount, max_discount
                in run_query(PROMOTIONS_SQL, period, category)
            ],
        }

    return cached_report("promotions", period, category, build)
