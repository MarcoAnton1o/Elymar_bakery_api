from flask import Blueprint, request, jsonify
from pydantic import ValidationError

from app.core.decorators.role_access import roles_required
from app.core.errors.exceptions import BadRequest, NotFound
from app.domain.enums.user_role import UserRole
from app.infra.db.database import session_scope
from app.domain.repositories.category_repo import CategoryRepo
from app.domain.dtos.category import CategoryCreateDTO, CategoryUpdateDTO, CategoryDto
from app.utils.pagination import get_pagination_args

bp = Blueprint("categories", __name__, url_prefix="/api/v1/categories")

CATEGORY_READ = ()
CATEGORY_WRITE = (UserRole.ADMIN,)


@bp.get("")
def list_categories():
    [page, page_size, query] = get_pagination_args(request)

    with session_scope() as s:
        repo = CategoryRepo(s)
        stmt = repo.list(q=query)
        items = s.execute(
            stmt.offset((page - 1) * page_size).limit(page_size)
        ).scalars().all()

        total = repo.count(q=query)

        return jsonify({
            "items": [c.to_dto() for c in items],
            "meta": {"page": page, "page_size": page_size, "total": total}
        })


@bp.get("/<int:category_id>")
def get_category(category_id: int):
    with session_scope() as s:
        repo = CategoryRepo(s)
        category = repo.get(category_id)
        if not category:
            raise NotFound("category not found")

        return jsonify(category.to_dto())


@bp.post("")
@roles_required(*CATEGORY_WRITE)
def create_category():
    try:
        dto = CategoryCreateDTO.model_validate(
            request.get_json(silent=True) or {})
    except ValidationError as e:
        raise BadRequest(e.json())

    with session_scope() as s:
        repo = CategoryRepo(s)
        category = repo.create(dto)
        return jsonify(category.to_dto()), 201


@bp.patch("/<int:category_id>")
@roles_required(*CATEGORY_WRITE)
def update_category(category_id: int):
    try:
        dto = CategoryUpdateDTO.model_validate(
            request.get_json(silent=True) or {})
    except ValidationError as e:
        raise BadRequest(e.json())

    with session_scope() as s:
        repo = CategoryRepo(s)
        category = repo.get(category_id)
        if not category:
            raise NotFound("category not found")

        category = repo.update(category, dto)
        return jsonify(category.to_dto())


@bp.delete("/<int:category_id>")
@roles_required(*CATEGORY_WRITE)
def delete_category(category_id: int):
    with session_scope() as s:
        repo = CategoryRepo(s)
        category = repo.get(category_id)
        if not category:
            raise NotFound("category not found")

        repo.delete(category)
        return ("", 204)
