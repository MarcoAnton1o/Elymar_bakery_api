from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors.exceptions import BadRequest
from app.domain.dtos.tag import TagCreateDTO, TagUpdateDTO
from app.domain.models.tag import Tag
from app.utils.slugify import slugify


class TagRepo:
    def __init__(self, session: Session):
        self.s = session

    def list(self, q: Optional[str]):
        stmt = select(Tag)

        if q:
            like = f"%{q.lower()}%"
            stmt = stmt.where(func.lower(Tag.name).like(like))

        return stmt.order_by(Tag.name.asc())

    def count(self, q: str | None) -> int:
        stmt = select(func.count(Tag.id))
        if q:
            like = f"%{q.lower()}%"
            stmt = stmt.where(func.lower(Tag.name).like(like))

        return self.s.scalar(stmt) or 0

    def get(self, tag_id: int) -> Optional[Tag]:
        return self.s.get(Tag, tag_id)

    def get_by_name(self, name: str):
        slug = slugify(name)
        stmt = select(Tag).where(Tag.slug == slug)

        return self.s.scalar(stmt)

    def create(self, dto: TagCreateDTO) -> Tag:
        tag = Tag(dto)
        tag.slug = slugify(dto.name)

        if self.get_by_name(tag.name):
            raise BadRequest("Tag name already exists")

        self.s.add(tag)
        try:
            self.s.flush()
            self.s.refresh(tag)
        except IntegrityError:
            self.s.rollback()
        return tag

    def update(self, tag: Tag, dto: TagUpdateDTO) -> Tag:
        existing_tag = self.get_by_name(tag.name)

        if existing_tag and existing_tag.id != tag.id:
            raise BadRequest("Tag name already exists")

        tag.from_dto(dto)
        tag.slug = slugify(dto.name)
        tag.touch()

        self.s.flush()
        self.s.refresh(tag)
        return tag

    def delete(self, cat: Tag) -> None:
        self.s.delete(cat)
        self.s.flush()
