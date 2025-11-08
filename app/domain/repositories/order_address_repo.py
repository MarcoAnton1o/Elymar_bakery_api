from typing import Optional
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors.exceptions import BadRequest
from app.domain.dtos.order_address import OrderAddressCreateDto, OrderAddressUpdateDto
from app.domain.models.address import Address
from app.domain.models.order_address import OrderAddress
from app.utils.slugify import slugify


class OrderAddressRepo:
    def __init__(self, session: Session):
        self.s = session

    def get(self, order_address_id: int) -> Optional[OrderAddress]:
        return self.s.get(OrderAddress, order_address_id)

    def _user_address_to_order_address(self, order_address: OrderAddress, address_id: int) -> OrderAddress:

        user_address = self.s.get(Address, address_id)

        if not user_address:
            raise BadRequest("Address not found")

        order_address.address_id = user_address.id
        order_address.line1 = user_address.line1
        order_address.line2 = user_address.line2
        order_address.city = user_address.city
        order_address.state = user_address.state
        order_address.postal_code = user_address.postal_code
        order_address.country = user_address.country
        order_address.lat = user_address.lat
        order_address.lng = user_address.lng

    def create(self, dto: OrderAddressCreateDto) -> OrderAddress:
        order_address = OrderAddress()

        order_address.recipient_name = dto.recipient_name
        order_address.phone = dto.phone
        order_address.order_id = dto.order_id

        self._user_address_to_order_address(
            order_address,
            dto.address_id
        )

        self.s.add(order_address)
        try:
            self.s.flush()
            self.s.refresh(order_address)
        except IntegrityError:
            self.s.rollback()
        return order_address

    def update(self, order_address: OrderAddress, dto: OrderAddressUpdateDto) -> OrderAddress:

        if dto.recipient_name is not None:
            order_address.recipient_name = dto.recipient_name

        if dto.phone is not None:
            order_address.phone = dto.phone

        if dto.address_id is not None and dto.address_id != order_address.address_id:
            self._user_address_to_order_address(
                order_address,
                dto.address_id
            )

        self.s.flush()
        self.s.refresh(order_address)
        order_address.touch()
        return order_address
