import os
from pymongo import MongoClient
from pymongo.database import Database

_MONGO_URL = os.getenv("MONGO_URL", "mongodb://mongo:27017")
_MONGO_DB = os.getenv("MONGO_DB", "bakery")

_client: MongoClient | None = None
_db: Database | None = None


def get_client() -> MongoClient:
    global _client
    if _client is None:
        _client = MongoClient(_MONGO_URL, tz_aware=True)
    return _client


def get_db() -> Database:
    global _db
    if _db is None:
        _db = get_client()[_MONGO_DB]
    return _db
