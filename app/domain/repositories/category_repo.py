from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors.exceptions import BadRequest
from app.domain.dtos.category import CategoryCreateDTO, CategoryUpdateDTO
from app.domain.models.category import Category
from app.utils.slugify import slugify


class CategoryRepo:
    def __init__(self, session: Session):
        self.s = session

    def list(self, q: Optional[str]):
        stmt = select(Category)

        if q:
            like = f"%{q.lower()}%"
            stmt = stmt.where(func.lower(Category.name).like(like))

        return stmt.order_by(Category.name.asc())

    def count(self, q: str | None) -> int:
        stmt = select(func.count(Category.id))
        if q:
            like = f"%{q.lower()}%"
            stmt = stmt.where(func.lower(Category.name).like(like))

        return self.s.scalar(stmt) or 0

    def get(self, category_id: int) -> Optional[Category]:
        return self.s.get(Category, category_id)

    def get_by_name(self, name: str):
        slug = slugify(name)
        stmt = select(Category).where(Category.slug == slug)

        return self.s.scalar(stmt)

    def create(self, dto: CategoryCreateDTO) -> Category:
        category = Category(dto)
        category.slug = slugify(dto.name)

        if self.get_by_name(category.name):
            raise BadRequest("Category name already exists")

        self.s.add(category)
        try:
            self.s.flush()
            self.s.refresh(category)
        except IntegrityError:
            self.s.rollback()
        return category

    def update(self, category: Category, dto: CategoryUpdateDTO) -> Category:
        existing_category = self.get_by_name(category.name)

        if existing_category and existing_category.id != category.id:
            raise BadRequest("Category name already exists")

        category.from_dto(dto)
        category.slug = slugify(dto.name)
        category.touch()

        self.s.flush()
        self.s.refresh(category)
        return category

    def delete(self, cat: Category) -> None:
        self.s.delete(cat)
        self.s.flush()
