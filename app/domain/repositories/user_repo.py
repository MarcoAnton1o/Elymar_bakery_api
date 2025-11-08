from enum import Enum as PyEnum
from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.errors.exceptions import Conflict, NotFound
from app.core.security.hash_service import hash_password
from app.domain.models.user import User
from app.domain.dtos.user import UserCreateDTO, UserUpdateDTO


class UserRepo:
    def __init__(self, session: Session):
        self.s = session

    def list(self, q: Optional[str] = None):
        stmt = select(User)

        if q:
            like = f"%{q.lower()}%"
            stmt = stmt.where(func.lower(User.full_name).like(like))

        return stmt.order_by(User.full_name.asc())

    def count(self, q: Optional[str] = None) -> int:
        stmt = select(func.count(User.id))

        if q:
            like = f"%{q.lower()}%"
            stmt = stmt.where(func.lower(User.full_name).like(like))

        return self.s.scalar(stmt) or 0

    def get(self, user_id: int) -> Optional[User]:
        user = (
            self.s.query(User)
            .options(
                selectinload(User.addresses)
            )
            .get(user_id)
        )

        if not user:
            raise NotFound("User not found")

        return user

    def get_by_email(self, email: str) -> Optional[User]:
        return self.s.query(User).filter(User.email == email).one_or_none()

    def create(self, dto: UserCreateDTO) -> User:
        user = User(dto)

        print("Role", user.role)
        if self.get_by_email(user.email):
            raise Conflict("user with email already exists")

        user.password_hash = hash_password(dto.password.get_secret_value())

        self.s.add(user)
        try:
            self.s.flush()
            self.s.refresh(user)
            user.touch()
        except IntegrityError as e:
            self.s.rollback()
            raise Conflict("user already exists") from e

        return user

    def update(self, user: User, dto: UserUpdateDTO) -> User:
        user.from_dto(dto)

        self.s.commit()
        self.s.refresh(user)
        user.touch()
        return user

    def delete(self, user: User) -> None:
        self.s.delete(user)
        self.s.commit()
