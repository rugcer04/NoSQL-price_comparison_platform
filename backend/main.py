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

app = FastAPI(
    title="Price Comparison API",
    version="0.1.0",
    docs_url="/api/docs",  # Swagger page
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


@app.get("/api/health", tags=["System"], summary="Checks if all databases are running")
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