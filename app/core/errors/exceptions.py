from __future__ import annotations
from typing import Any, ClassVar, Dict, Optional
from dataclasses import dataclass


@dataclass
class AppError(Exception):
    message: str
    details: Optional[Dict[str, Any]] = None

    code: ClassVar[str] = "app_error"
    status: ClassVar[int] = 500

    def to_payload(self) -> Dict[str, Any]:
        return {"error": {"code": self.code, "status": self.status, "message": self.message, "details": self.details or {}}}


class BadRequest(AppError):
    code = "bad_request"
    status = 400


class Unauthorized(AppError):
    code = "unauthorized"
    status = 401


class Forbidden(AppError):
    code = "forbidden"
    status = 403


class NotFound(AppError):
    code = "not_found"
    status = 404


class RateLimitExceeded(AppError):
    code = "rate_limit_exceeded"
    status = 429


class Conflict(AppError):
    code = "conflict"
    status = 409


class UnprocessableEntity(AppError):
    code = "validation_error"
    status = 422

    @classmethod
    def from_pydantic(cls, exc: "Exception") -> "UnprocessableEntity":
        try:
            errors = getattr(exc, "errors", lambda: [])()
        except Exception:
            errors = []
        return cls("Request validation failed", details={"errors": errors})
