# app/infra/mongo/indexes.py
from __future__ import annotations
from pymongo import ASCENDING, DESCENDING, GEOSPHERE
from app.infra.mongo.client import get_db


def ensure_indexes() -> None:
    db = get_db()

    db.gps_events.create_index([("loc", GEOSPHERE)])
    db.gps_events.create_index([("driver_id", ASCENDING), ("ts", DESCENDING)])
    db.gps_events.create_index(
        [("ts", ASCENDING)], expireAfterSeconds=60*60*24*90)

    db.order_events.create_index([("order_id", ASCENDING), ("ts", ASCENDING)])
    db.order_events.create_index(
        [("ts", ASCENDING)], expireAfterSeconds=60*60*24*180)

    db.eta_predictions.create_index(
        [("order_id", ASCENDING), ("created_at", DESCENDING)])
    db.eta_predictions.create_index(
        [("model.version", ASCENDING), ("created_at", DESCENDING)])
    db.eta_predictions.create_index(
        [("created_at", ASCENDING)], expireAfterSeconds=60*60*24*365)

    db.model_registry.create_index(
        [("name", ASCENDING), ("version", ASCENDING)], unique=True)
    db.model_registry.create_index(
        [("status", ASCENDING), ("created_at", DESCENDING)])
