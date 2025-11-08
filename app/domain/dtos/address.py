from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.common.dto_validation import NameStr
from app.domain.dtos.base import BaseDto


class AddressDto(BaseDto):
    id: int
    user_id: int = Field(alias="userId")
    tag: str | None
    line1: str
    line2: str | None
    city: str
    state: str | None
    postal_code: str | None = Field(alias="postalCode", default=None)
    country: str
    lat: float
    lng: float
    is_default: bool = Field(alias="isDefault")


class AddressCreateDTO(BaseModel):
    line1: NameStr
    line2: Optional[NameStr] = Field(default=None)
    city: NameStr
    state: Optional[NameStr] = Field(default=None)
    postal_code: Optional[NameStr] = Field(default=None, alias="postalCode")
    country: Optional[NameStr] = Field(default="PE")
    lat: float
    lng: float
    is_default: bool = Field(default=False, alias="isDefault")
    user_id: int = Field(alias="userId")

    model_config = ConfigDict(populate_by_name=True)


class AddressUpdateDTO(BaseModel):
    line1: Optional[NameStr] = None
    line2: Optional[NameStr] = None
    city: Optional[NameStr] = None
    state: Optional[NameStr] = None
    postal_code: Optional[NameStr] = Field(default=None, alias="postalCode")
    country: Optional[NameStr] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    is_default: Optional[bool] = Field(default=None, alias="isDefault")

    model_config = ConfigDict(populate_by_name=True)
