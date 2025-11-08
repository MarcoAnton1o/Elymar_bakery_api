from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator
from typing import Optional

from app.domain.dtos.address import AddressDto
from app.domain.dtos.base import BaseDto
from app.common.dto_validation import NameStr
from app.domain.enums.user_role import UserRole


class UserDto(BaseDto):
    id: int
    email: str
    full_name: str = Field(alias="fullName")
    role: UserRole

    model_config = ConfigDict(
        use_enum_values=True,
    )


class UserDetailDto(UserDto):
    addresses: list[AddressDto] = []


class UserCreateDTO(BaseModel):
    email: EmailStr
    password: SecretStr = Field(min_length=8)
    full_name: NameStr = Field(alias="fullName")
    role: UserRole = Field(default=UserRole.CUSTOMER)

    @field_validator("role", mode="before")
    def normalize_role(cls, v):
        if isinstance(v, str):
            return v.strip().lower()
        return v

    model_config = ConfigDict(populate_by_name=True, use_enum_values=True)


class UserUpdateDTO(BaseModel):
    full_name: Optional[NameStr] = Field(default=None, alias="fullName")
    role: Optional[UserRole] = None
    is_active: Optional[bool] = Field(default=None, alias="isActive")

    model_config = ConfigDict(populate_by_name=True, use_enum_values=True)
