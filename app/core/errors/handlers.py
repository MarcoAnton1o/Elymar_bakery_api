from flask import jsonify
from flask_limiter import RateLimitExceeded
from sqlalchemy.exc import IntegrityError
from psycopg2 import errorcodes
from app.core.errors.exceptions import AppError, Conflict, BadRequest, RateLimitExceeded as AppRateLimitExceeded


def register_error_handlers(app):

    @app.errorhandler(AppError)
    def _handle_app_error(err: AppError):
        return jsonify(err.to_payload()), err.status

    @app.errorhandler(RateLimitExceeded)
    def ratelimit_handler(e):
        err = AppRateLimitExceeded(
            "Rate limit exceeded",
            details={
                "limit": str(e.limit),
                "remaining": e.remaining,
                "reset_in": e.reset_at
            }
        )
        return jsonify(err.to_payload()), err.status

    @app.errorhandler(IntegrityError)
    def _handle_integrity_error(err: IntegrityError):
        pgcode = getattr(getattr(err, "orig", None), "pgcode", None)
        constraint = getattr(getattr(err, "orig", None), "diag", None)
        constraint_name = getattr(constraint, "constraint_name", None)

        if pgcode == errorcodes.UNIQUE_VIOLATION:
            payload = {"constraint": constraint_name}
            return jsonify(Conflict("Unique constraint violated", details=payload).to_payload()), 409

        return jsonify(BadRequest("Integrity error", details={"pgcode": pgcode}).to_payload()), 400

    @app.errorhandler(Exception)
    def _handle_unexpected(err: Exception):
        app.logger.exception(err)
        return jsonify({"error": {"code": "internal_error", "message": "Internal Server Error"}}), 500
