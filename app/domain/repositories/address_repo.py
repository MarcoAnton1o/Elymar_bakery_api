from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors.exceptions import Conflict, NotFound
from app.domain.models.address import Address
from app.domain.dtos.address import AddressCreateDTO, AddressUpdateDTO
from app.domain.models.user import User


class AddressRepo:
    def __init__(self, session: Session):
        self.s = session

    def list(self, q: Optional[str] = None, user_id: Optional[int] = None):
        stmt = select(Address)

        if q:
            like = f"%{q.lower()}%"
            stmt = stmt.where(func.lower(Address.line1).like(like))

        if user_id is not None:
            stmt = stmt.where(Address.user_id == user_id)

        return stmt.order_by(Address.line1.asc())

    def count(self, q: Optional[str] = None, user_id: Optional[int] = None) -> int:
        stmt = select(func.count(Address.id))

        if q:
            like = f"%{q.lower()}%"
            stmt = stmt.where(func.lower(Address.line1).like(like))

        if user_id is not None:
            stmt = stmt.where(Address.user_id == user_id)

        return self.s.scalar(stmt) or 0

    def get(self, address_id: int) -> Optional[Address]:
        address = (
            self.s.query(Address)
            .get(address_id)
        )

        if not address:
            raise NotFound("Address not found")

        return address

    def create(self, dto: AddressCreateDTO) -> Address:
        # valida user si llega
        if dto.user_id is not None and not self.s.get(User, dto.user_id):
            raise NotFound("user not found")

        address = Address(dto)
        self.s.add(address)
        try:
            self.s.flush()
            self.s.refresh(address)
            address.touch()
        except IntegrityError as e:
            self.s.rollback()
            raise Conflict("address already exists") from e

        return address

    def update(self, address: Address, dto: AddressUpdateDTO) -> Address:
        address.from_dto(dto)

        self.s.commit()
        self.s.refresh(address)
        address.touch()
        return address

    def delete(self, address: Address) -> None:
        self.s.delete(address)
        self.s.commit()
