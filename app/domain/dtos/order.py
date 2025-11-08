from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt
from app.domain.dtos.base import BaseDto
from app.domain.dtos.order_address import OrderAddressDto
from app.domain.dtos.order_item import OrderItemCreateDto, OrderItemDto
from app.domain.dtos.user import UserDto
from app.domain.enums.order_status import OrderStatus


class OrderDto(BaseDto):
    id: int
    user_id: int = Field(alias="userId")
    status: OrderStatus
    eta_seconds: int | None = Field(alias="etaSeconds")
    total_amount: float = Field(alias="totalAmount")
    delivered_at: datetime | None

    user: UserDto
    address: Optional[OrderAddressDto]

    model_config = ConfigDict(
        use_enum_values=True,
    )


class OrderDetailDto(OrderDto):
    items: list[OrderItemDto] = []


class OrderCreateDto(BaseModel):
    user_id: int = Field(alias="userId")
    eta_seconds: Optional[NonNegativeInt] = Field(
        default=0, alias="etaSeconds")
    items: list[OrderItemCreateDto] = Field(default=[])
    address_id: int = Field(alias="addressId")

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )


class OrderUpdateDto(BaseModel):
    status: Optional[OrderStatus] = Field(default=OrderStatus.CREATED)
    eta_seconds: Optional[int] = Field(default=None, alias="etaSeconds")
    delivered_at: Optional[datetime] = Field(default=None, alias="deliveredAt")

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )
