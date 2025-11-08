from app.domain.enums.movement_type import MovementType
from app.domain.models.inventory_movement import InventoryMovement
from app.core.events.events import stock_reserved


def on_stock_reserved(sender, product_id, qty, order_id, session, **_):
    session.execute(
        InventoryMovement.__table__.insert().values(
            product_id=product_id,
            order_id=order_id,
            type=MovementType.RESERVE,
            quantity=qty,
            reason="Stock reserved for order {}".format(order_id)
        )
    )


stock_reserved.connect(on_stock_reserved, weak=False)
