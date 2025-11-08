import datetime
from pydantic import BaseModel
from sqlalchemy import BigInteger, Column, ForeignKey, DateTime, Integer, text
from sqlalchemy.orm import relationship
from app.domain.dtos.product_stock import ProductStockDto
from app.infra.db.database import Base
from datetime import datetime, timezone


class ProductStock(Base):
    __tablename__ = "product_stock"

    product_id = Column(
        BigInteger,
        ForeignKey("products.id", ondelete="CASCADE"),
        primary_key=True,
    )
    qty_on_hand = Column(Integer, nullable=False,
                         default=0, server_default="0")
    qty_reserved = Column(Integer, nullable=False,
                          default=0, server_default="0")
    reorder_level = Column(Integer, nullable=False,
                           default=0, server_default="0")
    updated_at = Column(DateTime(timezone=True),
                        server_default=text('now()'))

    product = relationship("Product", back_populates="stock")

    def __init__(self, product_id: int = 0):
        self.product_id = product_id
        self.qty_on_hand = 0
        self.qty_reserved = 0
        self.reorder_level = 0
        self.updated_at = datetime.now(timezone.utc)

    def to_dto(self):
        return ProductStockDto.model_validate(self).model_dump(by_alias=True)

    def from_dto(self, dto: BaseModel):
        for field, value in dto.model_dump(exclude_unset=True).items():
            setattr(self, field, value)
