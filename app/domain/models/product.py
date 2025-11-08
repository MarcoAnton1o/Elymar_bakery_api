from sqlalchemy import BigInteger, Column, ForeignKey, Numeric, Text
from sqlalchemy.orm import relationship
from app.domain.dtos.product import ProductDetailDto, ProductDto
from app.infra.db.base_model import BaseModelMixin
from app.infra.db.database import Base
from app.infra.db.relationships.product_tags import product_tags_table


class Product (Base, BaseModelMixin):
    id = Column(BigInteger, primary_key=True)

    category_id = Column(
        BigInteger,
        ForeignKey("categories.id", ondelete="RESTRICTED"),
        nullable=False)

    name = Column(Text, nullable=False)
    slug = Column(Text, nullable=False, unique=True)
    description = Column(Text, nullable=True)
    price = Column(Numeric(10, 2), nullable=False)

    category = relationship("Category", backref="products", lazy="selectin")
    tags = relationship(
        "Tag",
        secondary=product_tags_table,
        backref="products",
        lazy="selectin"
    )
    stock = relationship(
        "ProductStock",
        uselist=False,
        back_populates="product",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __init__(self, dto=None):
        if dto:
            self.from_dto(dto)

    def to_dto(self):
        return ProductDto.model_validate(self).model_dump(by_alias=True)

    def to_detail_dto(self):
        return ProductDetailDto.model_validate(self).model_dump(by_alias=True)
