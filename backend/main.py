from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from init_mongo import init_mongo
from contextlib import asynccontextmanager
from db import mongo_client, redis_client, es, get_clickhouse
from admin_matching import router as admin_matching_router
from auth import router as auth_router
from products_api import router as products_router
from profile import router as profile_router
from lists import router as lists_router
from compare import router as compare_router
from optimal import router as optimal_router
from price_reports import router as price_reports_router
from reports_users import router as reports_users_router, inflation_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        init_mongo()
    except Exception as e:
        print(f"MongoDB inicializacija nepavyko: {e}")
    yield


# 8.1 Swagger grupės: tvarka ir aprašymai.
# Pavadinimai (name) turi tiksliai sutapti su tags=[...] kituose failuose.
OPENAPI_TAGS = [
    {"name": "Autentifikacija",
     "description": "Registracija, prisijungimas ir atsijungimas. Sesijos tokenas saugomas Redis (24 val.)."},
    {"name": "Profilis",
     "description": "Vartotojo duomenys ir lojalumo kortelės (MongoDB `users`)."},
    {"name": "Prekės",
     "description": "Paieška (Elasticsearch), prekė ir jos kainos tinkluose (MongoDB), "
                    "kainų istorija (ClickHouse), populiariausios prekės ir akcijos (Redis Sorted Set)."},
    {"name": "Pirkinių sąrašai",
     "description": "Vartotojo pirkinių sąrašai su konkrečiomis ir bendromis prekėmis (MongoDB `shopping_lists`)."},
    {"name": "Palyginimas",
     "description": "Krepšelio kaina kiekviename tinkle ir optimalus krepšelis tarp 1–N tinklų (kiek vartotojas sutinka aplankyti). Rezultatai – Redis cache."},
    {"name": "Administravimas: susiejimai",
     "description": "Tinklų prekių, kurių nepavyko susieti automatiškai, peržiūra. Tik administratoriui."},
    {"name": "Ataskaitos: kainos",
     "description": "Kainų pokytis, pigiausias tinklas ir akcijos (ClickHouse `price_events`). Tik administratoriui."},
    {"name": "Ataskaitos: vartotojai",
     "description": "Paieškos, sutaupymai ir asmeninė infliacija (ClickHouse `user_events`)."},
    {"name": "Sistema",
     "description": "Techninė informacija."},
]

app = FastAPI(
    title="Krepšelio kainų palyginimo API",
    description="Palygina pirkinių krepšelio kainą Rimi, Maxima, Lidl ir Iki tinkluose. "
                "Duomenų bazės: MongoDB, Redis, Elasticsearch, ClickHouse.",
    version="1.0.0",
    docs_url="/api/docs",  # Swagger page
    openapi_tags=OPENAPI_TAGS,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(admin_matching_router)
app.include_router(auth_router)
app.include_router(products_router)
app.include_router(profile_router)
app.include_router(lists_router)
app.include_router(compare_router)
app.include_router(optimal_router)
app.include_router(price_reports_router)
app.include_router(reports_users_router)
app.include_router(inflation_router)


@app.get(
    "/api/health",
    tags=["Sistema"],
    summary="Duomenų bazių būsena",
    description="Patikrina, ar pasiekiamos visos keturios duomenų bazės. "
                "Grąžina „ok“ arba klaidos tekstą kiekvienai.",
)
def health():
    result = {}

    try:
        mongo_client.admin.command("ping")
        result["mongodb"] = "ok"
    except Exception as e:
        result["mongodb"] = f"Error: {e}"

    try:
        redis_client.ping()
        result["redis"] = "ok"
    except Exception as e:
        result["redis"] = f"Error: {e}"

    try:
        result["elasticsearch"] = "ok" if es.ping() else "Error: not responding"
    except Exception as e:
        result["elasticsearch"] = f"Error: {e}"

    try:
        get_clickhouse().query("SELECT 1")
        result["clickhouse"] = "ok"
    except Exception as e:
        result["clickhouse"] = f"Error: {e}"

    return result
