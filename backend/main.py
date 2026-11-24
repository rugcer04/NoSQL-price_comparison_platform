from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from db import mongo_client, redis_client, es, get_clickhouse

app = FastAPI(
    title="Price Comparison API",
    version="0.1.0",
    docs_url="/api/docs",  # Swagger page
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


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