from flask import Blueprint, request, jsonify
from pydantic import ValidationError

from app.core.decorators.role_access import roles_required
from app.core.errors.exceptions import BadRequest, NotFound
from app.domain.enums.user_role import UserRole
from app.infra.db.database import session_scope
from app.domain.repositories.tag_repo import TagRepo
from app.domain.dtos.tag import TagCreateDTO, TagUpdateDTO
from app.utils.pagination import get_pagination_args

bp = Blueprint("tags", __name__, url_prefix="/api/v1/tags")

TAG_WRITE = (UserRole.ADMIN,)


@bp.get("")
def list_tags():
    [page, page_size, query] = get_pagination_args(request)

    with session_scope() as s:
        repo = TagRepo(s)
        stmt = repo.list(q=query)
        items = s.execute(
            stmt.offset((page - 1) * page_size).limit(page_size)
        ).scalars().all()

        total = repo.count(q=query)

        return jsonify({
            "items": [c.to_dto() for c in items],
            "meta": {"page": page, "page_size": page_size, "total": total}
        })


@bp.get("/<int:tag_id>")
def get_tag(tag_id: int):
    with session_scope() as s:
        repo = TagRepo(s)
        tag = repo.get(tag_id)
        if not tag:
            raise NotFound("tag not found")

        return jsonify(tag.to_dto())


@bp.post("")
@roles_required(*TAG_WRITE)
def create_tag():
    try:
        dto = TagCreateDTO.model_validate(
            request.get_json(silent=True) or {})
    except ValidationError as e:
        raise BadRequest(e.json())

    with session_scope() as s:
        repo = TagRepo(s)
        tag = repo.create(dto)
        return jsonify(tag.to_dto()), 201


@bp.patch("/<int:tag_id>")
@roles_required(*TAG_WRITE)
def update_tag(tag_id: int):
    try:
        dto = TagUpdateDTO.model_validate(
            request.get_json(silent=True) or {})
    except ValidationError as e:
        raise BadRequest(e.json())

    with session_scope() as s:
        repo = TagRepo(s)
        tag = repo.get(tag_id)
        if not tag:
            raise NotFound("tag not found")

        tag = repo.update(tag, dto)
        return jsonify(tag.to_dto())


@bp.delete("/<int:tag_id>")
@roles_required(*TAG_WRITE)
def delete_tag(tag_id: int):
    with session_scope() as s:
        repo = TagRepo(s)
        tag = repo.get(tag_id)
        if not tag:
            raise NotFound("tag not found")

        repo.delete(tag)
        return ("", 204)
