from pydantic import BaseModel
from sqlalchemy import BigInteger, Column, DateTime, Double, ForeignKey
from sqlalchemy.orm import relationship

from app.domain.dtos.delivery import DeliveryDto
from app.infra.db.base_model import BaseModelMixin
from app.infra.db.database import Base


class Delivery(Base, BaseModelMixin):
    __tablename__ = "deliveries"

    id = Column(BigInteger, primary_key=True, index=True)
    order_id = Column(BigInteger, ForeignKey("orders.id"), nullable=False)
    driver_user_id = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    assigned_at = Column(DateTime(timezone=True), nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    last_lat = Column(Double, nullable=True)
    last_lng = Column(Double, nullable=True)
    last_ts = Column(DateTime(timezone=True), nullable=True)

    driver = relationship(
        "User", backref="deliveries", lazy="selectin", foreign_keys=[driver_user_id]
    )

    def __init__(self, dto: BaseModel | None = None):
        if dto:
            self.from_dto(dto)

    def to_dto(self):
        return DeliveryDto(**self.to_dict()).model_dump()
