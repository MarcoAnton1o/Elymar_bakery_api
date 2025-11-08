from __future__ import annotations

from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import event
from enum import Enum

from app.domain.enums.movement_type import MovementType
from app.domain.models.inventory_movement import InventoryMovement


def queue_movement(
    session: Session,
    *,
    type: MovementType,
    product_id: int,
    quantity: int,
    order_id: Optional[int] = None,
    reason: Optional[str] = None,
    created_at: Optional[datetime] = None,
) -> None:
    payload = {
        "product_id": product_id,
        "order_id": order_id,
        "type": type.value if isinstance(type, Enum) else str(type),
        "quantity": int(quantity),
        "reason": reason,
        "created_at": created_at or datetime.utcnow(),
    }
    session.info.setdefault("inv_movements", []).append(payload)


@event.listens_for(Session, "after_flush_postexec")
def _bulk_flush_inventory_movements(session: Session, _):
    rows: List[Dict[str, Any]] = session.info.pop("inv_movements", [])
    if not rows:
        return

    session.execute(InventoryMovement.__table__.insert(), rows)
