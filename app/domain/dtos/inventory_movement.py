from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums.movement_type import MovementType


class InventoryMovementDto(BaseModel):
    id: int | None
    product_id: int = Field(alias="productId")
    order_id: int | None = Field(alias="orderId", default=None)
    order_item_id: int | None = Field(alias="orderItemId", default=None)
    type: MovementType
    quantity: int
    reason: str | None
    created_at: Optional[datetime] = Field(alias="createdAt", default=None)

    model_config = ConfigDict(from_attributes=True)


class InventoryMovementCreateDto(BaseModel):
    product_id: int = Field(alias="productId")
    order_id: Optional[int] = Field(alias="orderId", default=None)
    order_item_id: Optional[int] = Field(alias="orderItemId", default=None)
    type: str
    quantity: int
    reason: Optional[str] = None

    model_config = ConfigDict(populate_by_name=True)
