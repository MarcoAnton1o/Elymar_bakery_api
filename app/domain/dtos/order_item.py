from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt
from app.domain.dtos.base import BaseDto
from app.domain.dtos.product import ProductDto


class OrderItemDto(BaseDto):
    id: int
    order_id: int = Field(alias="orderId")
    product_id: int = Field(alias="productId")
    unit_price: float = Field(alias="unitPrice")
    quantity: int
    subtotal: float

    product: ProductDto

    model_config = ConfigDict(
        use_enum_values=True,
    )


class OrderItemCreateDto(BaseModel):
    product_id: int = Field(gt=0, alias="productId")
    quantity: NonNegativeInt = Field(gt=0)

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )
