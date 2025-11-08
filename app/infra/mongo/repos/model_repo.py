from __future__ import annotations
from datetime import datetime, timezone
from typing import Optional
from pymongo import ReturnDocument

from app.infra.mongo.client import get_db
from app.infra.mongo.models import ModelRegistry


def register_model(reg: ModelRegistry) -> str:
    db = get_db()
    res = db.model_registry.insert_one(
        reg.model_dump(by_alias=True, exclude_none=True))
    return str(res.inserted_id)


def set_active(name: str, version: str) -> Optional[ModelRegistry]:
    db = get_db()
    db.model_registry.update_many(
        {"name": name}, {"$set": {"status": "archived"}})
    doc = db.model_registry.find_one_and_update(
        {"name": name, "version": version},
        {"$set": {"status": "active",
                  "activated_at": datetime.now(timezone.utc)}},
        return_document=ReturnDocument.AFTER,
    )
    return ModelRegistry(**doc) if doc else None


def get_active(name: str) -> Optional[ModelRegistry]:
    db = get_db()
    doc = db.model_registry.find_one({"name": name, "status": "active"})
    return ModelRegistry(**doc) if doc else None
