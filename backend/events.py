# Vartotojų veiksmų rašymas į ClickHouse (user_events lentelė).
# Naudojimas:  log_event("search", user_id=..., query="pienas", results_count=12)

from datetime import datetime, timezone
from decimal import Decimal

from db import get_clickhouse

COLUMNS = ["ts", "user_id", "event_type", "product_id", "list_id",
           "query", "results_count", "savings"]


def log_event(event_type, user_id=None, product_id=None, list_id=None,
              query=None, results_count=None, savings=None):
    row = [
        datetime.now(timezone.utc),   # laikas su laiko juosta (UTC)
        str(user_id) if user_id else "",
        event_type,
        str(product_id) if product_id else None,
        str(list_id) if list_id else None,
        query,
        results_count,
        Decimal(str(savings)) if savings is not None else None,
    ]
    try:
        get_clickhouse().insert("price_comparison.user_events", [row], column_names=COLUMNS)
    except Exception as e:
        # Analitika neturi sugadinti pagrindinio veiksmo
        print(f"Įvykio '{event_type}' įrašyti nepavyko: {e}")