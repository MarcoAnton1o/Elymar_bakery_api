from typing import Optional
from datetime import datetime

from pydantic import BaseModel, Field

from app.domain.dtos.base import BaseDto
from app.domain.dtos.user import UserDto


class DeliveryDto(BaseDto):
    id: int
    order_id: int
    driver_user_id: int
    assigned_at: Optional[datetime]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    last_lat: Optional[float]
    last_lng: Optional[float]

    driver: UserDto


class DeliveryCreateDto(BaseModel):
    driver_user_id: int = Field(gt=0)
    order_id: int = Field(gt=0)
