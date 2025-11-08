from sqlalchemy import BigInteger, Column, DateTime, ForeignKey, Text, text
from sqlalchemy.dialects.postgresql import ENUM as PGEnum

from app.domain.dtos.inventory_movement import InventoryMovementDto
from app.domain.enums.movement_type import MovementType
from app.infra.db.database import Base


class InventoryMovement(Base):
    __tablename__ = "inventory_movements"

    id = Column(BigInteger, primary_key=True, index=True)
    product_id = Column(BigInteger, ForeignKey("products.id"), nullable=False)
    order_id = Column(BigInteger, ForeignKey("orders.id"), nullable=True)
    order_item_id = Column(BigInteger, ForeignKey(
        "order_items.id"), nullable=True)
    type = Column(
        PGEnum(
            MovementType,
            name="movement_type",
            create_type=False,
            validate_strings=True,
            values_callable=lambda e: [m.value for m in e]
        ),
        nullable=False, server_default=MovementType.IN.value
    )
    quantity = Column(BigInteger, nullable=False)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True),
                        server_default=text('now()'))

    def to_dto(self):
        return InventoryMovementDto(**self.to_dict()).model_dump()
