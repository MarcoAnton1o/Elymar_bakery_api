from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional


class CategoryDto(BaseModel):
    id: int
    name: str
    slug: str
    is_active: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class CategoryCreateDTO(BaseModel):
    name: str = Field(min_length=1)


class CategoryUpdateDTO(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    is_active: Optional[bool] = None
