from typing import Optional
from pydantic import BaseModel, Field
from app.domain.dtos.base import BaseDto


class OrderAddressDto(BaseDto):
    id: int
    order_id: int = Field(alias="orderId")
    recipient_name: str = Field(alias="recipientName")
    address_id: int = Field(alias="addressId")
    phone: str
    line1: str
    line2: Optional[str] = None
    city: str
    state: Optional[str] = None
    postal_code: Optional[str] = Field(default=None, alias="postalCode")
    country: str
    lat: float
    lng: float


class OrderAddressCreateDto(BaseModel):
    order_id: int
    recipient_name: str
    phone: str
    address_id: int


class OrderAddressUpdateDto(BaseModel):
    recipient_name: Optional[str] = Field(default=None)
    phone: Optional[str] = None
    address_id: Optional[int] = Field(default=None)
