from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class BaseDto(BaseModel):
    is_active: bool = Field(alias="isActive")
    created_at: Optional[datetime] = Field(alias="createdAt", default=None)
    updated_at: Optional[datetime] = Field(alias="updatedAt", default=None)
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )
