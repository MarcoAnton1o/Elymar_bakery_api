from sqlalchemy import BigInteger, Boolean, Column, DateTime, ForeignKey, Text, text
from sqlalchemy.orm import relationship
from app.infra.db.database import Base


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    token = Column(Text, primary_key=True)
    user_id = Column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False)
    created_at = Column(DateTime(timezone=True),
                        server_default=text('now()'))
    expires_at = Column(DateTime, nullable=False)
    revoked = Column(Boolean, nullable=True)

    user = relationship("User", backref="refresh_tokens")

    def __init__(self, token: str, user_id: int, expires_at: DateTime):
        self.token = token
        self.user_id = user_id
        self.expires_at = expires_at
        self.created_at = None
        self.revoked = False
