from flask import Blueprint, request, jsonify
from pydantic import ValidationError

from app.core.decorators.role_access import roles_required
from app.domain.enums.user_role import UserRole
from app.infra.db.database import session_scope
from app.core.errors.exceptions import NotFound, UnprocessableEntity, BadRequest
from app.domain.repositories.product_repo import ProductRepo
from app.domain.dtos.product import ProductCreateDTO, ProductUpdateDTO
from app.utils.pagination import get_pagination_args

bp = Blueprint("products", __name__, url_prefix="/api/v1/products")

PRODUCT_WRITE = (UserRole.ADMIN,)


@bp.get("")
def list_products():
    [page, page_size, query] = get_pagination_args(request)

    with session_scope() as s:
        repo = ProductRepo(s)
        stmt = repo.list(q=query)
        items = s.execute(
            stmt.offset((page - 1) * page_size).limit(page_size)
        ).scalars().all()

        total = repo.count(q=query)

        return jsonify({
            "items": [p.to_dto() for p in items],
            "meta": {"page": page, "page_size": page_size, "total": total}
        })


@bp.get("/<int:product_id>")
def get_product(product_id: int):
    with session_scope() as s:
        repo = ProductRepo(s)
        product = repo.get(product_id)

        return jsonify(product.to_detail_dto())


@bp.post("")
@roles_required(*PRODUCT_WRITE)
def create_product():
    try:
        dto = ProductCreateDTO.model_validate(
            request.get_json(silent=True) or {})
    except ValidationError as e:
        raise UnprocessableEntity.from_pydantic(e)

    with session_scope() as s:
        repo = ProductRepo(s)
        product = repo.create(dto)
        return jsonify(product.to_detail_dto()), 201


@bp.patch("/<int:product_id>")
@roles_required(*PRODUCT_WRITE)
def update_product(product_id: int):
    try:
        dto = ProductUpdateDTO.model_validate(
            request.get_json(silent=True) or {})
    except ValidationError as e:
        raise UnprocessableEntity.from_pydantic(e)

    with session_scope() as s:
        repo = ProductRepo(s)
        product = repo.get(product_id)
        if not product:
            raise NotFound("product not found")
        product = repo.update(product, dto)
        return jsonify(product.to_detail_dto())


@bp.patch("/<int:product_id>/tags/<int:tag_id>")
@roles_required(*PRODUCT_WRITE)
def assign_tag(product_id: int, tag_id: int):
    with session_scope() as s:
        repo = ProductRepo(s)
        product = repo.assign_tag_to_product(product_id, tag_id)
        return jsonify(product.to_detail_dto())


@bp.delete("/<int:product_id>/tags/<int:tag_id>")
@roles_required(*PRODUCT_WRITE)
def unassign_tag(product_id: int, tag_id: int):
    with session_scope() as s:
        repo = ProductRepo(s)
        product = repo.unassign_tag_from_product(product_id, tag_id)
        return jsonify(product.to_detail_dto())


@bp.delete("/<int:product_id>")
@roles_required(*PRODUCT_WRITE)
def delete_product(product_id: int):
    with session_scope() as s:
        repo = ProductRepo(s)
        product = repo.get(product_id)
        if not product:
            raise NotFound("product not found")
        repo.delete(product)
        return ("", 204)
