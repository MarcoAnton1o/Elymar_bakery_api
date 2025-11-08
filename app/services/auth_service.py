from datetime import datetime, timezone
from flask_jwt_extended import create_access_token, create_refresh_token

from app.core.config import settings
from app.core.errors.exceptions import Unauthorized
from app.core.security.hash_service import verify_password
from app.domain.repositories.refresh_token_repo import RefreshTokenRepo
from app.domain.repositories.user_repo import UserRepo


class AuthService:
    def __init__(self, users: UserRepo, refresh_repo: RefreshTokenRepo):
        self.users = users
        self.refresh_repo = refresh_repo

    def _now_utc(self) -> datetime:
        return datetime.now(timezone.utc)

    def login(self, *, email: str, password: str):
        user = self.users.get_by_email(email)

        if not user or not verify_password(password, user.password_hash):
            raise Unauthorized("Invalid credentials")

        claims = {"id": user.id, "role": user.role}

        access = create_access_token(
            identity=str(user.id),
            additional_claims=claims,
            expires_delta=settings.ACCESS_EXPIRES,
        )

        refresh = create_refresh_token(
            identity=str(user.id),
            expires_delta=settings.REFRESH_EXPIRES,
        )

        expires_at = self._now_utc() + settings.REFRESH_EXPIRES
        self.refresh_repo.create(
            token=refresh, user_id=user.id, expires_at=expires_at)

        return (access, refresh, user)

    def rotate_refresh(self, *, old_refresh_token: str):
        if not self.refresh_repo.is_valid(old_refresh_token):
            raise Unauthorized("Invalid or revoked refresh token")

        rt = self.refresh_repo.get(old_refresh_token)
        self.refresh_repo.revoke(old_refresh_token)

        claims = {"id": rt.user_id}

        access = create_access_token(
            identity=str(rt.user_id),
            additional_claims=claims,
            expires_delta=settings.ACCESS_EXPIRES,
        )

        new_refresh = create_refresh_token(
            identity=str(rt.user_id),
            expires_delta=settings.REFRESH_EXPIRES,
        )
        expires_at = self._now_utc() + settings.REFRESH_EXPIRES
        self.refresh_repo.create(
            token=new_refresh, user_id=rt.user_id, expires_at=expires_at)

        return access, new_refresh, None

    def logout(self, *, refresh_token: str | None, user_id: int | None = None):
        count = 0
        if refresh_token:
            count += self.refresh_repo.revoke(refresh_token)
        if user_id:
            count += self.refresh_repo.revoke_all_for_user(user_id)
        return count
