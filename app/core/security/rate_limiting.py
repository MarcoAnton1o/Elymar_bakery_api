from flask_jwt_extended import get_jwt, verify_jwt_in_request
from flask_limiter.util import get_remote_address


def user_or_ip():
    try:
        verify_jwt_in_request(optional=True)
        claims = get_jwt()
        return claims.get("sub") or get_remote_address()
    except Exception:
        return get_remote_address()
