from pydantic import BaseModel
from sqlalchemy import Column, BigInteger, Text
from app.domain.dtos.category import CategoryDto
from app.infra.db.base_model import BaseModelMixin
from app.infra.db.database import Base


class Category(Base, BaseModelMixin):
    __tablename__ = "categories"

    id = Column(BigInteger, primary_key=True)
    name = Column(Text, nullable=False, unique=True)
    slug = Column(Text, nullable=False, unique=True)

    def __init__(self, dto: BaseModel | None):
        if dto:
            self.from_dto(dto)

    def to_dto(self):
        return CategoryDto(**self.to_dict()).model_dump()
