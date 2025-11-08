from __future__ import annotations
from app.infra.mongo.client import get_db
from app.infra.mongo.models import GpsEvent


def insert_gps(event: GpsEvent) -> str:
    db = get_db()
    res = db.gps_events.insert_one(
        event.model_dump(by_alias=True, exclude_none=True))
    return str(res.inserted_id)
