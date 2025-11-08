from flask import Blueprint, request, jsonify
from pydantic import ValidationError

from app.core.decorators.role_access import roles_required
from app.domain.enums.user_role import UserRole
from app.infra.db.database import session_scope
from app.domain.repositories.product_stock_repo import ProductStockRepo
from app.domain.dtos.product_stock import QuantityInDTO, ReorderLevelDTO, ProductStockDto

from app.core.errors.exceptions import BadRequest, NotFound, UnprocessableEntity

bp = Blueprint("product_stock", __name__, url_prefix="/api/v1/products")

STOCK_READ = (UserRole.ADMIN,)
STOCK_WRITE = (UserRole.ADMIN,)


@bp.get("/<int:product_id>/stock")
@roles_required(*STOCK_READ)
def get_product_stock(product_id: int):
    with session_scope() as s:
        repo = ProductStockRepo(s)
        ps = repo.get(product_id)
        if not ps:
            raise NotFound("stock not found")
        return jsonify(ps.to_dto())


@bp.patch("/<int:product_id>/stock")
@roles_required(*STOCK_WRITE)
def patch_reorder_level(product_id: int):
    try:
        payload = ReorderLevelDTO.model_validate(request.get_json(force=True))
    except ValidationError as e:
        raise UnprocessableEntity(e.errors())

    with session_scope() as s:
        repo = ProductStockRepo(s)
        ps = repo.update_reorder_level(product_id, payload.reorder_level)
        if not ps:
            raise NotFound("stock not found")
        s.commit()
        return jsonify(ps.to_dto())


@bp.post("/<int:product_id>/stock/add")
@roles_required(*STOCK_WRITE)
def add_stock(product_id: int):
    try:
        body = QuantityInDTO.model_validate(request.get_json(force=True))
    except ValidationError as e:
        raise UnprocessableEntity(e.errors())

    with session_scope() as s:
        repo = ProductStockRepo(s)
        ok = repo.add_stock(product_id, body.quantity)
        if not ok:
            raise NotFound("stock not found")
        s.commit()
        return jsonify(repo.get(product_id).to_dto()), 200


@bp.post("/<int:product_id>/stock/reserve")
@roles_required(*STOCK_WRITE)
def reserve_stock(product_id: int):
    try:
        body = QuantityInDTO.model_validate(request.get_json(force=True))
    except ValidationError as e:
        raise UnprocessableEntity(e.errors())

    with session_scope() as s:
        repo = ProductStockRepo(s)
        ok = repo.reserve_stock(product_id, body.quantity)
        if not ok:
            raise BadRequest("not enough stock or stock not found")
        s.commit()
        return jsonify(repo.get(product_id).to_dto()), 200


@bp.post("/<int:product_id>/stock/release")
@roles_required(*STOCK_WRITE)
def release_stock(product_id: int):
    try:
        body = QuantityInDTO.model_validate(request.get_json(force=True))
    except ValidationError as e:
        raise UnprocessableEntity(e.errors())

    with session_scope() as s:
        repo = ProductStockRepo(s)
        ok = repo.release_stock(product_id, body.quantity)
        if not ok:
            raise BadRequest("not enough reserved or stock not found")
        s.commit()
        return jsonify((repo.get(product_id).to_dto())), 200
