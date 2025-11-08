from pydantic import BaseModel
from sqlalchemy import BigInteger, Column, Text
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import ENUM as PGEnum
from app.domain.dtos.user import UserDetailDto, UserDto
from app.domain.enums.user_role import UserRole
from app.domain.models.address import Address
from app.infra.db.base_model import BaseModelMixin
from app.infra.db.database import Base


class User(Base, BaseModelMixin):
    __tablename__ = "users"

    id = Column(BigInteger, primary_key=True)
    email = Column(Text, nullable=False, unique=True)
    password_hash = Column(Text, nullable=False)
    full_name = Column(Text)
    fcm_token = Column(Text, nullable=True)
    role = Column(
        PGEnum(
            UserRole,
            name="user_role",
            create_type=False,
            validate_strings=True,
            values_callable=lambda e: [m.value for m in e]
        ),
        nullable=False, server_default=UserRole.CUSTOMER.value
    )

    addresses = relationship(
        "Address",
        back_populates="user",
        lazy="selectin",
        passive_deletes=True,
        cascade="all, delete-orphan",
        order_by=lambda: (Address.is_default.desc(), Address.created_at.desc())
    )

    def __init__(self, dto: BaseModel | None):
        if dto:
            self.from_dto(dto)

    def to_dto(self):
        return UserDto.model_validate(self).model_dump(by_alias=True)

    def to_detail_dto(self):
        return UserDetailDto.model_validate(self).model_dump(by_alias=True)
