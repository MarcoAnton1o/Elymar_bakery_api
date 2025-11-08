from flask import Blueprint, request, jsonify
from pydantic import ValidationError

from app.core.decorators.role_access import roles_required
from app.domain.enums.user_role import UserRole
from app.infra.db.database import session_scope
from app.core.errors.exceptions import NotFound, UnprocessableEntity
from app.domain.repositories.user_repo import UserRepo
from app.domain.dtos.user import UserCreateDTO, UserUpdateDTO
from app.utils.pagination import get_pagination_args

bp = Blueprint("users", __name__, url_prefix="/api/v1/users")

USER_READ = (UserRole.ADMIN,)
USER_WRITE = (UserRole.ADMIN,)


@bp.get("")
@roles_required(*USER_READ)
def list_users():
    [page, page_size, query] = get_pagination_args(request)

    with session_scope() as s:
        repo = UserRepo(s)
        stmt = repo.list(q=query)
        items = s.execute(
            stmt.offset((page - 1) * page_size).limit(page_size)
        ).scalars().all()

        total = repo.count(q=query)

        return jsonify({
            "items": [p.to_dto() for p in items],
            "meta": {"page": page, "page_size": page_size, "total": total}
        })


@bp.get("/<int:user_id>")
@roles_required(*USER_READ)
def get_user(user_id: int):
    with session_scope() as s:
        repo = UserRepo(s)
        user = repo.get(user_id)

        return jsonify(user.to_detail_dto())


@bp.post("")
@roles_required(*USER_WRITE)
def create_user():
    try:
        dto = UserCreateDTO.model_validate(
            request.get_json(silent=True) or {})
    except ValidationError as e:
        raise UnprocessableEntity.from_pydantic(e)

    with session_scope() as s:
        repo = UserRepo(s)
        user = repo.create(dto)
        return jsonify(user.to_detail_dto()), 201


@bp.patch("/<int:user_id>")
@roles_required(*USER_WRITE)
def update_user(user_id: int):
    try:
        dto = UserUpdateDTO.model_validate(
            request.get_json(silent=True) or {})
    except ValidationError as e:
        raise UnprocessableEntity.from_pydantic(e)

    with session_scope() as s:
        repo = UserRepo(s)
        user = repo.get(user_id)
        if not user:
            raise NotFound("user not found")
        user = repo.update(user, dto)
        return jsonify(user.to_detail_dto())


@bp.delete("/<int:user_id>")
@roles_required(*USER_WRITE)
def delete_user(user_id: int):
    with session_scope() as s:
        repo = UserRepo(s)
        user = repo.get(user_id)
        if not user:
            raise NotFound("user not found")
        repo.delete(user)
        return ("", 204)
