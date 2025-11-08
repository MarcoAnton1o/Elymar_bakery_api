from pydantic import BaseModel
from sqlalchemy import BigInteger, Column, DateTime, Double, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, relationship
from sqlalchemy.dialects.postgresql import ENUM as PGEnum
from app.domain.dtos.order import OrderDetailDto, OrderDto
from app.domain.enums.order_status import OrderStatus
from app.domain.models.order_item import OrderItem
from app.domain.models.user import User
from app.infra.db.base_model import BaseModelMixin
from app.infra.db.database import Base


class Order(Base, BaseModelMixin):
    __tablename__ = "orders"

    id = Column(BigInteger, primary_key=True, index=True)
    code = Column(Text, unique=True, nullable=False, index=True)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    status = Column(
        PGEnum(
            OrderStatus,
            name="order_status",
            create_type=False,
            validate_strings=True,
            values_callable=lambda e: [m.value for m in e]
        ),
        nullable=False, server_default=OrderStatus.CREATED.value
    )
    eta_seconds = Column(Integer, nullable=True)
    total_amount = Column(Double, nullable=False, default=0.0)
    delivered_at = Column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(
        "User", backref="orders", lazy="selectin")
    items: Mapped[list[OrderItem]] = relationship(
        "OrderItem",
        back_populates="order",
        lazy="selectin",
        passive_deletes=True,
        cascade="all, delete-orphan",
        order_by=lambda: OrderItem.id.asc()
    )
    address = relationship(
        "OrderAddress",
        uselist=False,
        back_populates="order",
        lazy="selectin",
        cascade="all, delete-orphan"
    )

    def __init__(self, dto: BaseModel | None = None):
        if dto:
            self.from_dto(dto)

    def to_dto(self):
        return OrderDto.model_validate(self).model_dump(by_alias=True)

    def to_detail_dto(self):
        return OrderDetailDto.model_validate(self).model_dump(by_alias=True)
