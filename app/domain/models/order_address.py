from sqlalchemy import BigInteger, Column, Double, ForeignKey, Text
from sqlalchemy.orm import relationship

from app.domain.dtos.order_address import OrderAddressDto
from app.infra.db.base_model import BaseModelMixin
from app.infra.db.database import Base


class OrderAddress(Base, BaseModelMixin):
    __tablename__ = "order_addresses"

    id = Column(BigInteger, primary_key=True)
    order_id = Column(
        BigInteger,
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False)
    address_id = Column(BigInteger, nullable=True)
    recipient_name = Column(Text, nullable=False)
    phone = Column(Text, nullable=False)
    line1 = Column(Text, nullable=False)
    line2 = Column(Text, nullable=True)
    city = Column(Text, nullable=False)
    state = Column(Text, nullable=True)
    postal_code = Column(Text, nullable=True)
    country = Column(Text, nullable=False)
    lat = Column(Double, nullable=False)
    lng = Column(Double, nullable=False)

    order = relationship("Order", back_populates="address", lazy="raise")

    def __init__(self, order_id: int = 0, recipient_name: str = "", phone: str = "",
                 line1: str = "", line2: str = "", city: str = "",
                 state: str = "", postal_code: str = "", country: str = "",
                 lat: float = 0.0, lng: float = 0.0, address_id: int | None = None):
        self.order_id = order_id
        self.recipient_name = recipient_name
        self.phone = phone
        self.line1 = line1
        self.line2 = line2
        self.city = city
        self.state = state
        self.postal_code = postal_code
        self.country = country
        self.lat = lat
        self.lng = lng
        self.address_id = address_id

    def to_dto(self):
        return OrderAddressDto.model_validate(self).model_dump(by_alias=True)
