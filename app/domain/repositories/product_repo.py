from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.errors.exceptions import Conflict, NotFound
from app.domain.dtos.product_stock import ProductStockDto
from app.domain.models.product import Product
from app.domain.models.category import Category
from app.domain.dtos.product import ProductCreateDTO, ProductUpdateDTO
from app.domain.models.product_stock import ProductStock
from app.domain.models.tag import Tag
from app.utils.slugify import slugify


class ProductRepo:
    def __init__(self, session: Session):
        self.s = session

    def list(self, q: Optional[str] = None, category_id: Optional[int] = None):
        stmt = select(Product)

        if q:
            like = f"%{q.lower()}%"
            stmt = stmt.where(func.lower(Product.name).like(like))

        if category_id is not None:
            stmt = stmt.where(Product.category_id == category_id)

        return stmt.order_by(Product.name.asc())

    def count(self, q: Optional[str] = None, category_id: Optional[int] = None) -> int:
        stmt = select(func.count(Product.id))

        if q:
            like = f"%{q.lower()}%"
            stmt = stmt.where(func.lower(Product.name).like(like))

        if category_id is not None:
            stmt = stmt.where(Product.category_id == category_id)

        return self.s.scalar(stmt) or 0

    def get(self, product_id: int) -> Optional[Product]:
        product = (
            self.s.query(Product)
            .options(
                selectinload(Product.category),
                selectinload(Product.tags),
                selectinload(Product.stock)
            )
            .get(product_id)
        )

        if not product:
            raise NotFound("Product not found")

        return product

    def get_by_name(self, slug: str) -> Optional[Product]:
        stmt = select(Product).where(Product.slug == slug)
        return self.s.scalar(stmt)

    def create(self, dto: ProductCreateDTO) -> Product:
        # valida categoría si llega
        if dto.category_id is not None and not self.s.get(Category, dto.category_id):
            raise NotFound("category not found")

        product = Product(dto)
        product.slug = slugify(product.name)

        if self.get_by_name(product.slug):
            raise Conflict("product already exists")

        self.s.add(product)
        try:
            self.s.flush()

            product.stock = ProductStock(product_id=product.id)

            self.s.refresh(product, attribute_names=["stock"])
            product.touch()
            self.s.commit()
        except IntegrityError as e:
            self.s.rollback()
            raise Conflict("product already exists") from e

        return product

    def update(self, product: Product, dto: ProductUpdateDTO) -> Product:
        data = dto.model_dump(exclude_unset=True)

        existing_product = self.get_by_name(
            slugify(data.get("name", product.name)))

        if existing_product and existing_product.id != product.id:
            raise Conflict("product already exists")

        # si cambia category_id, valida
        if "category_id" in data and data["category_id"] is not None:
            if not self.s.get(Category, data["category_id"]):
                raise NotFound("category not found")

        product.from_dto(dto)
        product.slug = slugify(product.name)

        self.s.commit()
        self.s.refresh(product)
        product.touch()
        return product

    def delete(self, product: Product) -> None:
        self.s.delete(product)
        self.s.commit()

    def assign_tag_to_product(self, product_id: int, tag_id: id) -> Product:
        product = self.s.query(Product).filter(
            Product.id == product_id).first()
        if not product:
            raise NotFound(f"Product with id {product_id} not found.")

        tag = self.s.query(Tag).filter(Tag.id == tag_id).first()
        if not tag:
            raise NotFound(f"Tag with id {tag_id} not found.")

        if tag not in product.tags:
            product.tags.append(tag)
            self.s.commit()
            self.s.refresh(product)

        product.touch()
        return product

    def unassign_tag_from_product(self, product_id: int, tag_id: int):
        product = self.s.query(Product).filter(
            Product.id == product_id).first()
        if not product:
            raise NotFound(f"Product with id {product_id} not found.")

        tag = self.s.query(Tag).filter(Tag.id == tag_id).first()
        if not tag:
            raise NotFound(f"Tag with id {tag_id} not found.")

        if tag in product.tags:
            product.tags.remove(tag)
            self.s.commit()
            self.s.refresh(product)

        product.touch()
        return product
