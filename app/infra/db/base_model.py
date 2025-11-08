from decimal import Decimal
from pydantic import BaseModel
from sqlalchemy import Boolean, Column, DateTime, text
from sqlalchemy.orm import declared_attr
from datetime import datetime, timezone


class BaseModelMixin:
    is_active = Column(Boolean, nullable=False, server_default=text('true'))
    created_at = Column(DateTime(timezone=True),
                        server_default=text('now()'))
    updated_at = Column(DateTime(timezone=True),
                        server_default=text('now()'))

    @declared_attr
    def __tablename__(cls):
        return cls.__name__.lower() + "s"

    def to_dict(self):
        out = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            if isinstance(value, datetime):
                value = value.astimezone(timezone.utc).isoformat().replace(
                    '+00:00', 'Z')
            elif isinstance(value, Decimal):
                value = float(value)
            out[column.name] = value
        return out

    def touch(self):
        self.updated_at = datetime.now(timezone.utc)

    def from_dto(self, dto: BaseModel):
        data = dto.model_dump(exclude_unset=True)

        for key, value in data.items():
            setattr(self, key, value)

        return self
