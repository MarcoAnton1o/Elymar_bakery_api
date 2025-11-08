from collections import defaultdict
from decimal import Decimal
from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.errors.exceptions import BadRequest, Conflict, NotFound
from app.core.queue.inventory_queue import queue_movement
from app.domain.dtos.order_address import OrderAddressCreateDto
from app.domain.dtos.order_item import OrderItemCreateDto
from app.domain.enums.movement_type import MovementType
from app.domain.enums.order_status import OrderStatus
from app.domain.models.order import Order
from app.domain.models.order_item import OrderItem
from app.domain.models.product import Product
from app.domain.models.user import User
from app.domain.dtos.order import OrderCreateDto, OrderUpdateDto
from app.domain.models.tag import Tag
from app.domain.repositories.order_address_repo import OrderAddressRepo
from app.domain.repositories.product_stock_repo import ProductStockRepo


class OrderRepo:
    def __init__(self, session: Session):
        self.s = session

    def list_orders(self, q: Optional[str] = None, user_id: Optional[int] = None):
        stmt = select(Order)

        if q:
            like = f"%{q.lower()}%"
            stmt = stmt.where(func.lower(Order.code).like(like))

        if user_id is not None:
            stmt = stmt.where(Order.user_id == user_id)

        return stmt.order_by(Order.code.asc())

    def count(self, q: Optional[str] = None, user_id: Optional[int] = None) -> int:
        stmt = select(func.count(Order.id))

        if q:
            like = f"%{q.lower()}%"
            stmt = stmt.where(func.lower(Order.code).like(like))

        if user_id is not None:
            stmt = stmt.where(Order.user_id == user_id)

        return self.s.scalar(stmt) or 0

    def get(self, order_id: int) -> Optional[Order]:
        order = (
            self.s.query(Order)
            .options(
                selectinload(Order.user),
                selectinload(Order.items),
                selectinload(Order.items, OrderItem.product),
                selectinload(Order.address)
            )
            .get(order_id)
        )

        if not order:
            raise NotFound("Order not found")

        return order

    def get_by_code(self, code: str) -> Optional[Order]:
        order = (
            self.s.query(Order)
            .options(
                selectinload(Order.user),
                selectinload(Order.items),
                selectinload(Order.items, OrderItem.product),
                selectinload(Order.address)
            )
            .where(Order.code == code)
            .first()
        )

        if not order:
            raise NotFound("Order not found")

        return order

    def create(self, dto: OrderCreateDto) -> Order:
        if dto.user_id is not None and not self.s.get(User, dto.user_id):
            raise NotFound("user not found")

        order = Order()
        order.from_dto(dto.model_copy(update={"items": []}))

        self.s.add(order)
        try:
            self.s.flush()

            order.code = f"ORD-{order.id:06d}"

            self._create_items(order, dto.items)
            self._create_order_address(order, dto.address_id)

            for item in order.items:
                queue_movement(
                    self.s,
                    type=MovementType.RESERVE,
                    product_id=item.product_id,
                    quantity=item.quantity,
                    order_id=order.id,
                    reason=f"Stock reserved for order {order.code}"
                )

            order.touch()
            self.s.flush()
            self.s.commit()
            self.s.refresh(order)

        except IntegrityError as e:
            self.s.rollback()
            raise Conflict("order already exists") from e

        return order

    def _create_order_address(self, order: Order, address_id: int) -> None:
        order_address_repo = OrderAddressRepo(self.s)

        order_address_repo.create(dto=OrderAddressCreateDto(
            address_id=address_id,
            order_id=order.id,
            recipient_name=order.user.full_name if order.user else "Guest",
            phone="0000000000"  # TODO Add user phone
        ))

    def _create_items(self, order: Order, items: list[OrderItemCreateDto]) -> None:
        if not items:
            raise BadRequest("order must have at least one item")

        # Consolidar cantidad de productos (evitar duplicados)
        product_quantities: dict[int, int] = defaultdict(int)

        for item in items:
            if item.quantity <= 0:
                raise BadRequest("item quantity must be greater than zero")
            product_quantities[item.product_id] += item.quantity

        product_ids = list(product_quantities.keys())

        # Carga de productos
        stmt = select(Product).where(Product.id.in_(product_ids))
        products = {p.id: p for p in self.s.execute(stmt).scalars().all()}

        if len(products) != len(product_ids):
            raise NotFound("one or more products not found")

        # Reservar stock
        stock_repo = ProductStockRepo(self.s)
        reserved_stock: list[tuple[int, int]] = []  # (product_id, quantity)

        try:
            for product_id, qty in product_quantities.items():
                ok = stock_repo.reserve_stock(product_id, qty)

                if not ok:
                    raise BadRequest(
                        f"not enough stock for product id {product_id}")

                reserved_stock.append((product_id, qty))

            # Crear items
            new_items: list[OrderItem] = []
            total = Decimal("0.0")

            for product_id, qty in product_quantities.items():
                product = products[product_id]
                unit_price: Decimal = product.price
                subtotal = (unit_price * Decimal(qty)
                            ).quantize(Decimal("0.01"), rounding="ROUND_HALF_UP")

                order_item = OrderItem(
                    product_id=product_id,
                    product_name=product.name,
                    quantity=qty,
                    unit_price=unit_price,
                    subtotal=subtotal,
                    order_id=order.id
                )

                new_items.append(order_item)
                total += subtotal

            # Agregar items y ajustar total
            order.items.extend(new_items)
            order.total_amount = total.quantize(
                Decimal("0.01"), rounding="ROUND_HALF_UP")

        except Exception as e:
            for product_id, qty in reserved_stock:
                try:
                    stock_repo.unreserve_stock(product_id, qty)
                except Exception:
                    pass
            raise e

    def update(self, order: Order, dto: OrderUpdateDto) -> Order:
        last_status = order.status
        order.from_dto(dto)

        if dto.status and dto.status == OrderStatus.COMPLETED and last_status != OrderStatus.COMPLETED:
            self._update_order_completed(order)

        if dto.status and dto.status == OrderStatus.CANCELED and last_status != OrderStatus.CANCELED:
            self._update_order_canceled(order)

        self.s.commit()
        self.s.refresh(order)
        order.touch()
        return order

    def _update_order_completed(self, order: Order) -> Order:
        order.status = OrderStatus.COMPLETED

        stock_repo = ProductStockRepo(self.s)

        for item in order.items:
            stock_repo.release_stock(item.product_id, item.quantity)
            queue_movement(
                self.s,
                type=MovementType.OUT,
                product_id=item.product_id,
                quantity=item.quantity,
                order_id=order.id,
                reason=f"Stock released for completed order {order.code}"
            )

    def _update_order_canceled(self, order: Order) -> Order:
        order.status = OrderStatus.CANCELED

        stock_repo = ProductStockRepo(self.s)

        for item in order.items:
            stock_repo.unreserve_stock(item.product_id, item.quantity)
            queue_movement(
                self.s,
                type=MovementType.ADJUST,
                product_id=item.product_id,
                quantity=item.quantity,
                order_id=order.id,
                reason=f"Stock unreserved for canceled order {order.code}"
            )

    def update_order_address(self, order: Order, address_id: int) -> None:
        order_address_repo = OrderAddressRepo(self.s)

        if order.address:
            order_address_repo.update(order.address, OrderAddressCreateDto(
                address_id=address_id,
                order_id=order.id,
                recipient_name=order.user.full_name if order.user else "Guest",
                phone="0000000000"  # TODO Add user phone
            ))

        self.s.commit()
        self.s.refresh(order)
        order.touch()

        return order

    def delete(self, order: Order) -> None:
        self.s.delete(order)
        self.s.commit()
