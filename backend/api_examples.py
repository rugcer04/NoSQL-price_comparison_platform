# 8.1 Atsakymų pavyzdžiai Swagger dokumentacijai.
# Naudojama endpointo dekoratoriuje:  responses=example(SEARCH_EXAMPLE)
# Pavyzdžiai rodomi tik Swagger puslapyje – programos veikimui jie neturi įtakos.


def example(data):
    """Swagger formatas: sėkmingo atsakymo (200) pavyzdys."""
    return {200: {"content": {"application/json": {"example": data}}}}


PRODUCT_ID = "6745a1f2c3d4e5f6a7b8c9d0"   # MongoDB ObjectId tekstu


# GET /api/products/search?q=dvaro pienas
SEARCH_EXAMPLE = {
    "total": 4,
    "fuzzy_used": False,
    "results": [
        {
            "product_id": PRODUCT_ID,
            "name": "Dvaro pienas 2.5% 1 l",
            "brand": "Dvaro",
            "category": "milk",
            "quantity": 1.0,
            "unit": "l",
            "cheapest": {"chain": "lidl", "price": 1.14},
            "chains_count": 4,
        },
    ],
}


# GET /api/products/{product_id}
PRODUCT_EXAMPLE = {
    "product_id": PRODUCT_ID,
    "name": "Dvaro pienas 2.5% 1 l",
    "brand": "Dvaro",
    "category": "milk",
    "category_name": "Pienas",
    "quantity": 1.0,
    "unit": "l",
    "ean": "4770000000001",
    "attributes": {"fat_pct": 2.5},
    "offers": [
        {
            "chain": "lidl",
            "chain_name": "Lidl",
            "name_in_chain": "Dvaro Pienas, 2.5%, 1 l",
            "price": 1.14,
            "promo_price": None,
            "promo_until": None,
            "card_price": None,
            "unit_price": 1.14,
            "current_price": 1.14,
            "in_stock": True,
            "updated_at": "2026-11-24T00:00:00",
        },
        {
            "chain": "maxima",
            "chain_name": "Maxima",
            "name_in_chain": "Pienas Dvaro 2.5% 1 l",
            "price": 1.19,
            "promo_price": 0.89,
            "promo_until": "2026-11-30T00:00:00",
            "card_price": None,
            "unit_price": 1.19,
            "current_price": 0.89,
            "in_stock": True,
            "updated_at": "2026-11-24T00:00:00",
        },
    ],
}


# GET /api/products/{product_id}/history?days=90
HISTORY_EXAMPLE = {
    "product_id": PRODUCT_ID,
    "days": 90,
    "dates": ["2026-11-10", "2026-11-17", "2026-11-24"],
    "series": [
        {
            "chain": "lidl",
            "chain_name": "Lidl",
            "points": [
                {"date": "2026-11-10", "price": 0.74, "regular_price": 1.13,
                 "promo_price": 0.74, "unit_price": 1.13},
                {"date": "2026-11-17", "price": 1.14, "regular_price": 1.14,
                 "promo_price": None, "unit_price": 1.14},
                {"date": "2026-11-24", "price": 1.14, "regular_price": 1.14,
                 "promo_price": None, "unit_price": 1.14},
            ],
        },
    ],
}


# GET /api/lists/{list_id}/compare
COMPARE_EXAMPLE = {
    "cheapest_chain_id": "lidl",
    "chains": [
        {
            "chain_id": "lidl",
            "chain_name": "Lidl",
            "total": 5.42,
            "items": [
                {
                    "item_id": "6745b0aa11223344556677a1",
                    "title": "Dvaro pienas 2.5% 1 l",
                    "product_name": "Dvaro Pienas, 2.5%, 1 l",
                    "qty": 2,
                    "price": 1.14,
                    "line_total": 2.28,
                    "is_promo": False,
                    "is_card_price": False,
                    "is_substitute": False,
                },
                {
                    "item_id": "6745b0aa11223344556677a2",
                    "title": "Bulvės 2 kg",
                    "product_name": "Ūkio Bulvės, 2 kg",
                    "qty": 1,
                    "price": 1.71,
                    "line_total": 1.71,
                    "is_promo": False,
                    "is_card_price": False,
                    "is_substitute": False,
                },
            ],
            "missing": [],
        },
    ],
}


# GET /api/reports/prices/category-change?period=quarter
CATEGORY_CHANGE_EXAMPLE = {
    "period": "quarter",
    "date_from": "2026-09-01",
    "date_to": "2026-11-24",
    "categories": [
        {"category": "coffee", "category_name": "Kava",
         "avg_before": 9.12, "avg_after": 9.35, "change_pct": 2.5},
        {"category": "milk", "category_name": "Pienas",
         "avg_before": 1.66, "avg_after": 1.70, "change_pct": 2.4},
    ],
}
