from functools import wraps
from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt

from app.core.errors.exceptions import Forbidden, Unauthorized

PUBLIC = object()


def _ensure_token_if_needed(require_token: bool):
    if not require_token:
        return None

    verify_jwt_in_request()
    return get_jwt()


def roles_required(*allowed_roles, require_token=True):
    """
    Decorador granular: exige token y que el 'role' esté en allowed_roles.
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            claims = _ensure_token_if_needed(require_token=require_token)

            if claims is None:
                raise Unauthorized("Missing token")

            role = claims.get("role")

            if role not in allowed_roles:
                raise Forbidden("Insufficient role")
            return fn(*args, **kwargs)

        return wrapper
    return decorator


def public_route(fn):
    """
    Marca explícitamente un endpoint como público (ignorando el guard por blueprint).
    """
    setattr(fn, "_public_route", True)
    return fn


def allow_roles(*roles):
    """
    Marca un endpoint con roles específicos (override del guard por blueprint).
    """
    def decorator(fn):
        setattr(fn, "_allowed_roles", set(roles))
        return fn
    return decorator


def is_public_endpoint(view_func):
    return getattr(view_func, "_public_route", False)


def endpoint_allowed_roles(view_func):
    return getattr(view_func, "_allowed_roles", None)
