from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt


class ProductStockDto(BaseModel):
    product_id: int
    qty_on_hand: NonNegativeInt = Field(default=0, alias="qtyOnHand")
    qty_reserved: NonNegativeInt = Field(default=0, alias="qtyReserved")
    reorder_level: NonNegativeInt = Field(default=0, alias="reorderLevel")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class QuantityInDTO(BaseModel):
    quantity: int
    model_config = ConfigDict(from_attributes=True)


class ReorderLevelDTO(BaseModel):
    reorder_level: NonNegativeInt = Field(alias="reorderLevel")
    model_config = ConfigDict(populate_by_name=True)
