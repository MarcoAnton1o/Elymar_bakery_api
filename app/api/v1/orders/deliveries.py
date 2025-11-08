from flask import Blueprint, jsonify, request
from pydantic_core import ValidationError

from app.core.decorators.role_access import roles_required
from app.core.errors.exceptions import BadRequest, NotFound, UnprocessableEntity
from app.domain.dtos.delivery import DeliveryCreateDto
from app.domain.enums.user_role import UserRole
from app.domain.repositories.delivery_repo import DeliveryRepo
from app.infra.db.database import session_scope


bp = Blueprint("deliveries", __name__, url_prefix="/api/v1/orders")

DELIVERY_READ = (UserRole.ADMIN, UserRole.CUSTOMER, UserRole.DRIVER)
DELIVERY_WRITE = (UserRole.ADMIN, UserRole.DRIVER)


@bp.get("/<int:order_id>/delivery")
@roles_required(*DELIVERY_READ)
def get_order_delivery(order_id: int):
    with session_scope() as s:
        repo = DeliveryRepo(s)
        delivery = repo.get(order_id)
        if not delivery:
            raise NotFound("Delivery not found")
        return jsonify(delivery.to_dto())


@bp.post("/<int:order_id>/delivery/assign")
@roles_required(*DELIVERY_WRITE)
def assign_order_delivery(order_id: int):
    try:
        dto = DeliveryCreateDto.model_validate(
            request.get_json(silent=True) or {})
    except ValidationError as e:
        raise UnprocessableEntity.from_pydantic(e)

    if dto.order_id != order_id:
        raise BadRequest("Order ID in path and body do not match")

    with session_scope() as s:
        repo = DeliveryRepo(s)
        delivery = repo.assign_delivery(dto)
        s.commit()
        return jsonify(delivery.to_dto())


@bp.post("/<int:order_id>/delivery/start")
@roles_required(*DELIVERY_WRITE)
def start_order_delivery(order_id: int):
    with session_scope() as s:
        repo = DeliveryRepo(s)
        delivery = repo.get(order_id)
        if not delivery:
            raise NotFound("Delivery not found")
        delivery = repo.start_delivery(delivery)
        s.commit()
        return jsonify(delivery.to_dto())


@bp.post("/<int:order_id>/delivery/complete")
@roles_required(*DELIVERY_WRITE)
def complete_order_delivery(order_id: int):
    with session_scope() as s:
        repo = DeliveryRepo(s)
        delivery = repo.get(order_id)
        if not delivery:
            raise NotFound("Delivery not found")
        delivery = repo.complete_delivery(delivery)
        s.commit()
        return jsonify(delivery.to_dto())
