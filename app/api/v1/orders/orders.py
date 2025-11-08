from flask import Blueprint, request, jsonify
from pydantic import ValidationError

from app.core.decorators.role_access import roles_required
from app.domain.enums.user_role import UserRole
from app.infra.db.database import session_scope
from app.core.errors.exceptions import NotFound, UnprocessableEntity, BadRequest
from app.domain.repositories.order_repo import OrderRepo
from app.domain.dtos.order import OrderCreateDto, OrderUpdateDto
from app.utils.pagination import get_pagination_args

bp = Blueprint("orders", __name__, url_prefix="/api/v1/orders")

ORDER_READ = (UserRole.ADMIN, UserRole.CUSTOMER, UserRole.DRIVER)
ORDER_WRITE = (UserRole.ADMIN, UserRole.CUSTOMER)


@bp.get("")
@roles_required(*ORDER_READ)
def list_orders():
    [page, page_size, query] = get_pagination_args(request)
    user_id = request.args.get("userId", type=int)

    with session_scope() as s:
        repo = OrderRepo(s)
        stmt = repo.list_orders(q=query, user_id=user_id)
        items = s.execute(
            stmt.offset((page - 1) * page_size).limit(page_size)
        ).scalars().all()

        total = repo.count(q=query, user_id=user_id)

        return jsonify({
            "items": [p.to_dto() for p in items],
            "meta": {"page": page, "page_size": page_size, "total": total}
        })


@bp.get("/<int:order_id>")
@roles_required(*ORDER_READ)
def get_order(order_id: int):
    with session_scope() as s:
        repo = OrderRepo(s)
        order = repo.get(order_id)

        return jsonify(order.to_detail_dto())


@bp.post("")
@roles_required(*ORDER_WRITE)
def create_order():
    try:
        dto = OrderCreateDto.model_validate(
            request.get_json(silent=True) or {})
    except ValidationError as e:
        raise UnprocessableEntity.from_pydantic(e)

    with session_scope() as s:
        repo = OrderRepo(s)
        order = repo.create(dto)
        return jsonify(order.to_detail_dto()), 201


@bp.patch("/<int:order_id>")
@roles_required(*ORDER_WRITE)
def update_order(order_id: int):
    try:
        dto = OrderUpdateDto.model_validate(
            request.get_json(silent=True) or {})
    except ValidationError as e:
        raise UnprocessableEntity.from_pydantic(e)

    with session_scope() as s:
        repo = OrderRepo(s)
        order = repo.get(order_id)
        if not order:
            raise NotFound("order not found")
        order = repo.update(order, dto)
        return jsonify(order.to_detail_dto())


@bp.delete("/<int:order_id>")
@roles_required(*ORDER_WRITE)
def delete_order(order_id: int):
    with session_scope() as s:
        repo = OrderRepo(s)
        order = repo.get(order_id)
        if not order:
            raise NotFound("order not found")
        repo.delete(order)
        return ("", 204)
