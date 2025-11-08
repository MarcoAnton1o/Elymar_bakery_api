from flask import Blueprint, jsonify, request
from pydantic import ValidationError
from flask_jwt_extended import (
    jwt_required, get_jwt_identity
)

from app.core.errors.exceptions import BadRequest, Unauthorized
from app.domain.dtos.auth import LoginRequest, RefreshRequest
from app.domain.repositories.refresh_token_repo import RefreshTokenRepo
from app.domain.repositories.user_repo import UserRepo
from app.infra.db.database import session_scope
from app.services.auth_service import AuthService

bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")


@bp.post("/login")
def login():
    try:
        data = LoginRequest(**request.get_json(force=True))
    except ValidationError as e:
        return BadRequest("INVALID_BODY", errors=e.errors())

    with session_scope() as s:
        svc = AuthService(UserRepo(s), RefreshTokenRepo(s))
        result = svc.login(email=data.email, password=data.password)
        if result is None or result[0] is None:
            return Unauthorized("INVALID_CREDENTIALS")

        access, refresh, user = result
        return jsonify({
            "accessToken": access,
            "refreshToken": refresh,
            "tokenType": "bearer",
            "user": {"id": user.id, "email": user.email}
        })


@bp.post("/refresh")
def refresh():
    try:
        data = RefreshRequest(**request.get_json(force=True))
    except ValidationError as e:
        return BadRequest("INVALID_BODY", errors=e.errors())

    with session_scope() as s:
        svc = AuthService(UserRepo(s), RefreshTokenRepo(s))
        access, new_refresh, err = svc.rotate_refresh(
            old_refresh_token=data.refresh_token)
        if err:
            return Unauthorized(err)
        return jsonify({
            "accessToken": access,
            "refreshToken": new_refresh,
            "tokenType": "bearer",
        })


@bp.post("/logout")
@jwt_required()
def logout():
    body = request.get_json(silent=True) or {}
    refresh = body.get("refreshToken")
    uid = int(get_jwt_identity())

    if not refresh:
        raise BadRequest("MISSING_REFRESH_TOKEN")

    with session_scope() as s:
        svc = AuthService(UserRepo(s), RefreshTokenRepo(s))
        count = svc.logout(refresh_token=refresh,
                           user_id=uid if body.get("all_devices") else None)

        return jsonify({"revoked": count})
