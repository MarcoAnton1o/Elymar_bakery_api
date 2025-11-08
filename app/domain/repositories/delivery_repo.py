from typing import Optional
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors.exceptions import NotFound
from app.domain.dtos.delivery import DeliveryCreateDto
from app.domain.enums.user_role import UserRole
from app.domain.models.delivery import Delivery
from app.domain.models.order import Order
from app.domain.models.user import User


class DeliveryRepo:
    def __init__(self, session: Session):
        self.s = session

    def get(self, order_id: int) -> Optional[Delivery]:
        stmt = select(Delivery).where(Delivery.order_id == order_id)

        return self.s.scalar(stmt)

    def assign_delivery(self, dto: DeliveryCreateDto):
        if not self.s.get(Order, dto.order_id):
            raise NotFound("Order not found")

        user = self.s.get(User, dto.driver_user_id)
        if not user:
            raise NotFound("Driver user not found")

        if user.role != UserRole.DRIVER:
            raise NotFound("User is not a driver")

        delivery = Delivery(dto)

        delivery.assigned_at = func.now()

        self.s.add(delivery)
        self.s.flush()

        self.s.refresh(delivery)
        return delivery

    def start_delivery(self, delivery: Delivery) -> Delivery:
        delivery.started_at = func.now()
        self.s.flush()
        self.s.refresh(delivery)
        return delivery

    def complete_delivery(self, delivery: Delivery) -> Delivery:
        delivery.completed_at = func.now()
        self.s.flush()
        self.s.refresh(delivery)
        return delivery
