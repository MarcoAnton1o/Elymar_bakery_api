from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List

from app.domain.dtos.category import CategoryDto
from app.domain.dtos.product_stock import ProductStockDto
from app.domain.dtos.tag import TagDto


class ProductDto(BaseModel):
    id: int
    name: str
    slug: str
    description: Optional[str] = None
    price: Decimal
    category_id: int
    is_active: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    category: CategoryDto = None
    model_config = ConfigDict(from_attributes=True)


class ProductDetailDto(ProductDto):
    tags: List[TagDto] = Field(default_factory=list)
    stock: Optional[ProductStockDto] = None
    model_config = ConfigDict(from_attributes=True)


class ProductCreateDTO(BaseModel):
    category_id: int = Field(gt=0, alias="categoryId")
    name: str = Field(min_length=1)
    desription: Optional[str] = None
    price: Decimal = Field(gt=0)


class ProductUpdateDTO(BaseModel):
    category_id: Optional[int] = Field(default=None, gt=0)
    name: Optional[str] = None
    desription: Optional[str] = None
    price: Optional[Decimal] = Field(default=None, gt=0)
    is_active: Optional[bool] = None
