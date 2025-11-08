from __future__ import annotations
from datetime import datetime, timezone
from typing import Optional

from app.infra.mongo.client import get_db
from app.infra.mongo.models import EtaPrediction, ModelRef

COLL = "eta_predictions"


def log_prediction(
    *,
    order_id: int,
    driver_id: Optional[int],
    features: dict,
    y_hat_min: float,
    model: ModelRef,
    context: dict | None = None,
) -> str:
    db = get_db()
    doc = EtaPrediction(
        order_id=order_id,
        driver_id=driver_id,
        features=features,
        prediction_min=float(y_hat_min),
        model=model,
        context=context or {"api": "v1"},
        created_at=datetime.now(timezone.utc),
    )

    res = db[COLL].insert_one(doc.model_dump(by_alias=True, exclude_none=True))

    return str(res.inserted_id)


def close_with_actual(order_id: int, actual_min: float) -> bool:
    """Actualiza la última predicción de la orden con el valor real."""
    db = get_db()
    last = db[COLL].find_one({"order_id": order_id}, sort=[("created_at", -1)])

    if not last:
        return False

    abs_err = abs(float(actual_min) - float(last.get("prediction_min", 0)))

    db[COLL].update_one(
        {"_id": last["_id"]},
        {"$set": {"final_real_min": float(
            actual_min), "absolute_error": abs_err}}
    )
    return True
