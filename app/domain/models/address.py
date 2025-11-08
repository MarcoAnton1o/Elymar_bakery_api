from pydantic import BaseModel
from sqlalchemy import BigInteger, Boolean, Column, Double, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.domain.dtos.address import AddressDto
from app.infra.db.base_model import BaseModelMixin
from app.infra.db.database import Base


class Address(Base, BaseModelMixin):
    __tablename__ = "addresses"

    id = Column(BigInteger, primary_key=True)
    user_id = Column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False)

    tag = Column(Text, nullable=True)
    line1 = Column(Text, nullable=False)
    line2 = Column(Text, nullable=True)
    city = Column(Text, nullable=False)
    state = Column(Text, nullable=True)
    postal_code = Column(Text, nullable=True)
    country = Column(Text, default="PE", server_default="PE")
    lat = Column(Double, nullable=False)
    lng = Column(Double, nullable=False)
    is_default = Column(Boolean, default=False, server_default="false")

    user = relationship("User", back_populates="addresses")

    def __init__(self, dto: BaseModel | None):
        if dto:
            self.from_dto(dto)

    def to_dto(self):
        return AddressDto.model_validate(self).model_dump(by_alias=True)
