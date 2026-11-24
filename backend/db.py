from pymongo import MongoClient
import redis
from elasticsearch import Elasticsearch
import clickhouse_connect

mongo_client = MongoClient(
    "mongodb://admin:admin123@localhost:27018/?authSource=admin",
    serverSelectionTimeoutMS=3000,
)
mongo_db = mongo_client["price_comparison"]

redis_client = redis.Redis(host="localhost", port=6379, decode_responses=True)

es = Elasticsearch("http://localhost:9200", request_timeout=3)


def get_clickhouse():
    return clickhouse_connect.get_client(
        host="localhost", port=8123, username="admin", password="admin123"
    )