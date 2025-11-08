from sqlalchemy import BigInteger, Column, ForeignKey, Integer, Numeric, Text
from sqlalchemy.orm import relationship
from app.domain.dtos.order_item import OrderItemDto
from app.infra.db.base_model import BaseModelMixin
from app.infra.db.database import Base


class OrderItem(Base, BaseModelMixin):
    __tablename__ = "order_items"

    id = Column(BigInteger, primary_key=True)

    order_id = Column(
        BigInteger,
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False)

    product_id = Column(
        BigInteger,
        ForeignKey("products.id", ondelete="RESTRICTED"),
        nullable=False)

    product_name = Column(Text, nullable=False)
    quantity = Column(Integer, nullable=False, default=1, server_default="1")
    unit_price = Column(Numeric(10, 2), nullable=False)
    subtotal = Column(Numeric(10, 2), nullable=False)

    order = relationship("Order", back_populates="items", lazy="raise")
    product = relationship("Product", lazy="selectin")

    def __init__(self, order_id: int = 0, product_id: int = 0, product_name: str = "",
                 quantity: int = 1, unit_price=0.0, subtotal=0.0):
        self.order_id = order_id
        self.product_id = product_id
        self.product_name = product_name
        self.quantity = quantity
        self.unit_price = unit_price
        self.subtotal = subtotal

    def to_dto(self):
        return OrderItemDto.model_validate(self).model_dump(by_alias=True)
