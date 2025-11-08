from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.domain.models.refresh_token import RefreshToken


class RefreshTokenRepo:
    def __init__(self, session: Session):
        self.s = session

    def create(self, *, token: str, user_id:  int, expires_at: datetime) -> RefreshToken:
        refresh_token = RefreshToken(
            token=token,
            user_id=user_id,
            expires_at=expires_at
        )

        self.s.add(refresh_token)
        self.s.flush()

        return refresh_token

    def revoke(self, token: str) -> int:
        return self.s.query(RefreshToken).filter(
            RefreshToken.token == token,
            RefreshToken.revoked == False
        ).update({"revoked": True}, synchronize_session=False)

    def revoke_all_for_user(self, user_id: int) -> int:
        return self.s.query(RefreshToken).filter(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked == False
        ).update({"revoked": True}, synchronize_session=False)

    def get(self, token: str) -> RefreshToken | None:
        return self.s.query(RefreshToken).filter(
            RefreshToken.token == token
        ).one_or_none()

    def is_valid(self, token: str) -> bool:
        refresh_token = self.get(token=token)

        if not refresh_token:
            return False

        if refresh_token.revoked:
            return False

        if refresh_token.expires_at < datetime.now(timezone.utc):
            return False

        return True
