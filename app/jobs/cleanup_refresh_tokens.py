from datetime import datetime, timezone
from app.domain.models.refresh_token import RefreshToken
from app.infra.db.database import session_scope


def delete_expired_refresh_tokens():
    with session_scope() as s:
        now = datetime.now(timezone.utc)
        s.query(RefreshToken).filter(RefreshToken.expires_at < now).delete()
        s.commit()
        print("---- Expired refresh tokens cleaned up. ----")
