from flask import Blueprint, request, jsonify
from flask_jwt_extended import verify_jwt_in_request
from pydantic import ValidationError

from app.core.decorators.role_access import roles_required
from app.domain.enums.user_role import UserRole
from app.infra.db.database import session_scope
from app.core.errors.exceptions import NotFound, UnprocessableEntity, BadRequest
from app.domain.repositories.address_repo import AddressRepo
from app.domain.dtos.address import AddressCreateDTO, AddressUpdateDTO
from app.utils.pagination import get_pagination_args

bp = Blueprint("addresses", __name__, url_prefix="/api/v1/addresses")

ADDRESS_READ = (UserRole.ADMIN, UserRole.CUSTOMER)
ADDRESS_WRITE = (UserRole.ADMIN, UserRole.CUSTOMER)


@bp.get("")
@roles_required(*ADDRESS_READ)
def list_addresses():
    [page, page_size, query] = get_pagination_args(request)
    user_id = request.args.get("user_id", type=int)

    with session_scope() as s:
        repo = AddressRepo(s)
        stmt = repo.list(q=query, user_id=user_id)
        items = s.execute(
            stmt.offset((page - 1) * page_size).limit(page_size)
        ).scalars().all()

        total = repo.count(q=query, user_id=user_id)

        return jsonify({
            "items": [p.to_dto() for p in items],
            "meta": {"page": page, "page_size": page_size, "total": total}
        })


@bp.get("/<int:address_id>")
@roles_required(*ADDRESS_READ)
def get_address(address_id: int):
    with session_scope() as s:
        repo = AddressRepo(s)
        address = repo.get(address_id)

        return jsonify(address.to_dto())


@bp.post("")
@roles_required(*ADDRESS_WRITE)
def create_address():
    try:
        dto = AddressCreateDTO.model_validate(
            request.get_json(silent=True) or {})
    except ValidationError as e:
        raise UnprocessableEntity.from_pydantic(e)

    with session_scope() as s:
        repo = AddressRepo(s)
        address = repo.create(dto)
        return jsonify(address.to_dto()), 201


@bp.patch("/<int:address_id>")
@roles_required(*ADDRESS_WRITE)
def update_address(address_id: int):
    try:
        dto = AddressUpdateDTO.model_validate(
            request.get_json(silent=True) or {})
    except ValidationError as e:
        raise UnprocessableEntity.from_pydantic(e)

    with session_scope() as s:
        repo = AddressRepo(s)
        address = repo.get(address_id)
        if not address:
            raise NotFound("address not found")
        address = repo.update(address, dto)
        return jsonify(address.to_dto())


@bp.delete("/<int:address_id>")
@roles_required(*ADDRESS_WRITE)
def delete_address(address_id: int):
    with session_scope() as s:
        repo = AddressRepo(s)
        address = repo.get(address_id)
        if not address:
            raise NotFound("address not found")
        repo.delete(address)
        return ("", 204)
