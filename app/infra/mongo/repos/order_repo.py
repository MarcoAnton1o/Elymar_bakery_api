from __future__ import annotations
from app.infra.mongo.client import get_db
from app.infra.mongo.models import OrderEvent


def add_event(evt: OrderEvent) -> str:
    db = get_db()
    res = db.order_events.insert_one(
        evt.model_dump(by_alias=True, exclude_none=True))
    return str(res.inserted_id)
