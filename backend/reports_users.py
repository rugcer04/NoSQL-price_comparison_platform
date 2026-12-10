# Vartotojų ataskaitos iš ClickHouse (user_events). Tik administratoriui.
#   GET /api/reports/searches?days=30
#   GET /api/reports/savings?period=week&days=90

import json
from datetime import timedelta

from fastapi import APIRouter, Depends, Query

from auth import get_current_user, require_admin
from db import get_clickhouse, mongo_db, redis_client
from lists import full_list, generic_query, get_own_list

router = APIRouter(prefix="/api/reports", tags=["Ataskaitos: vartotojai"],
                   dependencies=[Depends(require_admin)])

CACHE_SECONDS = 600   # ataskaitos cache'e 10 min.


def cached(key: str, compute):
    """Jei ataskaita yra Redis'e, grąžina ją; jei ne, apskaičiuoja ir išsaugo."""
    value = redis_client.get(key)
    if value:
        return json.loads(value)
    result = compute()
    redis_client.setex(key, CACHE_SECONDS, json.dumps(result))
    return result


# ---------- 1. Paieškos ----------

SEARCHES_SQL = """
    SELECT lower(query) AS q, count() AS cnt
    FROM price_comparison.user_events
    WHERE event_type = 'search'
      AND ts >= now() - toIntervalDay({{days:UInt32}})
      {extra}
    GROUP BY q
    ORDER BY cnt DESC
    LIMIT 10
"""


@router.get("/searches", summary="Populiariausios paieškos ir paieškos be rezultatų")
def searches(days: int = Query(30, ge=1, le=365)):
    def compute():
        ch = get_clickhouse()
        top = ch.query(SEARCHES_SQL.format(extra=""), parameters={"days": days}).result_rows
        not_found = ch.query(SEARCHES_SQL.format(extra="AND results_count = 0"),
                             parameters={"days": days}).result_rows
        return {
            "days": days,
            "top": [{"query": q, "count": c} for q, c in top],
            "not_found": [{"query": q, "count": c} for q, c in not_found],
        }
    return cached(f"report:searches:{days}", compute)


# ---------- 2. Sutaupymai ----------

# Leidžiamos ClickHouse funkcijos laikotarpiui (tik iš šio sąrašo!)
PERIODS = {"day": "toDate", "week": "toStartOfWeek", "month": "toStartOfMonth"}

SAVINGS_SQL = """
    SELECT {fn}(ts) AS period,
           count() AS comparisons,
           uniqExact(user_id) AS users,
           sum(savings) AS total_savings
    FROM price_comparison.user_events
    WHERE event_type = 'list_compare'
      AND savings IS NOT NULL
      AND ts >= now() - toIntervalDay({{days:UInt32}})
    GROUP BY period
    ORDER BY period
"""


@router.get("/savings", summary="Kiek vartotojai sutaupė per laikotarpį")
def savings(
    period: str = Query("week", pattern="^(day|week|month)$"),
    days: int = Query(90, ge=1, le=365),
):
    def compute():
        sql = SAVINGS_SQL.format(fn=PERIODS[period])
        rows = get_clickhouse().query(sql, parameters={"days": days}).result_rows
        data = [
            {"period": p.isoformat(), "comparisons": c, "users": u,
             "total_savings": float(s or 0)}
            for p, c, u, s in rows
        ]
        return {
            "period": period,
            "days": days,
            "rows": data,
            "total_savings": round(sum(r["total_savings"] for r in data), 2),
        }
    return cached(f"report:savings:{period}:{days}", compute)

# ---------- 3. Asmeninė infliacija (vartotojui) ----------

inflation_router = APIRouter(prefix="/api/lists", tags=["Ataskaitos: vartotojai"])

# Kiekvienai prekei: pigiausia kaina tarp tinklų nurodytą dieną.
# argMax(kaina, ts) = kaina iš paskutinio įrašo iki tos dienos.
PRICES_AT_SQL = """
    SELECT product_id, min(price)
    FROM (
        SELECT product_id, chain,
                argMax(regular_price, ts) AS price
        FROM price_comparison.price_events
        WHERE product_id IN {ids:Array(String)}
          AND ts <= {at:DateTime}
        GROUP BY product_id, chain
    )
    GROUP BY product_id
"""


def prices_at(ch, ids, at):
    rows = ch.query(PRICES_AT_SQL, parameters={"ids": ids, "at": at}).result_rows
    return {pid: float(price) for pid, price in rows}


@inflation_router.get("/{list_id}/inflation", summary="Asmeninė infliacija: kiek sąrašas pabrango")
def list_inflation(
    list_id: str,
    days: int = Query(90, ge=7, le=365),
    user: dict = Depends(get_current_user),
):
    shopping_list = get_own_list(list_id, user)

    def compute():
        titles = {i["item_id"]: i["title"] for i in full_list(shopping_list)["items"]}

        # Kiekvienai sąrašo prekei: kurios katalogo prekės tinka
        candidates = {}
        for item in shopping_list.get("items", []):
            if item["type"] == "specific":
                ids = [str(item["product_id"])]
            else:
                query = generic_query(item["category_id"], item.get("filters", {}))
                ids = [str(p["_id"]) for p in mongo_db.products.find(query, {"_id": 1})]
            candidates[str(item["item_id"])] = (ids, item["qty"])

        all_ids = sorted({pid for ids, _ in candidates.values() for pid in ids})
        if not all_ids:
            return {"days": days, "items": [], "old_total": 0, "new_total": 0, "change_pct": None}

        ch = get_clickhouse()
        # Laikotarpis: nuo (paskutinė data - days) iki paskutinės, bet ne anksčiau nei yra duomenų
        first, last = ch.query(
            "SELECT min(ts), max(ts) FROM price_comparison.price_events"
        ).result_rows[0]
        start = max(last - timedelta(days=days), first)

        old_prices = prices_at(ch, all_ids, start)
        new_prices = prices_at(ch, all_ids, last)

        items, old_total, new_total = [], 0.0, 0.0
        for item_id, (ids, qty) in candidates.items():
            old = min((old_prices[p] for p in ids if p in old_prices), default=None)
            new = min((new_prices[p] for p in ids if p in new_prices), default=None)
            if old is None or new is None:
                continue   # nėra kainų istorijos
            old_total += old * qty
            new_total += new * qty
            items.append({
                "title": titles.get(item_id, ""),
                "qty": qty,
                "old_price": old,
                "new_price": new,
                "change_pct": round((new - old) / old * 100, 1),
            })

        items.sort(key=lambda i: i["change_pct"], reverse=True)   # labiausiai pabrangusios pirmos
        return {
            "days": days,
            "from": start.date().isoformat(),
            "to": last.date().isoformat(),
            "old_total": round(old_total, 2),
            "new_total": round(new_total, 2),
            "change_pct": round((new_total - old_total) / old_total * 100, 1) if old_total else None,
            "items": items,
        }

    price_version = redis_client.get("price_version") or "0"
    return cached(f"inflation:{list_id}:{shopping_list['version']}:{price_version}:{days}", compute)