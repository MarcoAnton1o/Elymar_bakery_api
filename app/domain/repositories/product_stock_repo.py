from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.core.queue.inventory_queue import queue_movement
from app.domain.enums.movement_type import MovementType
from app.domain.models.product_stock import ProductStock


class ProductStockRepo:
    def __init__(self, session: Session):
        self.s = session

    def get(self, product_id: int) -> ProductStock | None:
        stmt = select(ProductStock).where(
            ProductStock.product_id == product_id)
        return self.s.execute(stmt).scalar_one_or_none()

    def update_reorder_level(self, product_id: int, level: int) -> ProductStock | None:
        ps = self.get(product_id)
        if not ps:
            return None
        ps.reorder_level = level
        self.s.flush()
        self.s.refresh(ps)
        return ps

    def check_stock(self, product_id: int, required_quantity: int) -> bool:
        stmt = select(ProductStock).where(
            ProductStock.product_id == product_id)
        product_stock = self.s.scalar(stmt)

        if not product_stock:
            return False

        available_quantity = product_stock.qty_on_hand - product_stock.qty_reserved
        return available_quantity >= required_quantity

    def reserve_stock(self, product_id: int, quantity: int) -> bool:
        stmt = select(ProductStock).where(
            ProductStock.product_id == product_id)
        product_stock = self.s.scalar(stmt)

        if not product_stock:
            return False

        available_quantity = product_stock.qty_on_hand - product_stock.qty_reserved
        if available_quantity < quantity:
            return False

        product_stock.qty_reserved += quantity
        self.s.add(product_stock)
        self.s.flush()
        return True

    def unreserve_stock(self, product_id: int, quantity: int) -> bool:
        stmt = select(ProductStock).where(
            ProductStock.product_id == product_id)
        product_stock = self.s.scalar(stmt)

        if not product_stock:
            return False

        if product_stock.qty_reserved < quantity:
            return False

        product_stock.qty_reserved -= quantity
        self.s.add(product_stock)
        self.s.flush()
        return True

    def release_stock(self, product_id: int, quantity: int) -> bool:
        stmt = select(ProductStock).where(
            ProductStock.product_id == product_id)
        product_stock = self.s.scalar(stmt)

        if not product_stock:
            return False

        if product_stock.qty_reserved < quantity:
            return False

        product_stock.qty_reserved -= quantity
        product_stock.qty_on_hand -= quantity
        self.s.add(product_stock)
        self.s.flush()
        return True

    def add_stock(self, product_id: int, quantity: int) -> bool:
        stmt = select(ProductStock).where(
            ProductStock.product_id == product_id)
        product_stock = self.s.scalar(stmt)

        if not product_stock:
            return False

        product_stock.qty_on_hand += quantity

        queue_movement(
            self.s,
            type=MovementType.OUT,
            product_id=product_id,
            quantity=quantity,
            reason=f"Stock added for product {product_id}"
        )
        self.s.add(product_stock)
        self.s.flush()

        return True
