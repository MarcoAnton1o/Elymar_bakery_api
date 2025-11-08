import os
from dotenv import load_dotenv
from datetime import timedelta

from app.utils.parse_cors import parse_cors


load_dotenv()


class Settings:
    ENV = os.getenv("ENV", "development")
    PORT: int = int(os.getenv("PORT", "8000"))

    # JWT settings
    JWT_SECRET: str = os.getenv("JWT_SECRET", "dev_secret_change_me")
    ACCESS_EXPIRES_MIN: int = int(os.getenv("ACCESS_EXPIRES_MIN", "10"))
    REFRESH_EXPIRES_DAYS: int = int(os.getenv("REFRESH_EXPIRES_DAYS", "7"))

    # CORS settings
    CORS_ORIGINS = parse_cors(os.getenv("CORS_ORIGINS", "*"))

    # Database settings
    # PostgreSQL
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")

    # MongoDB
    MONGO_URL: str = os.getenv("MONGO_URL", "")
    MONGO_DB: str = os.getenv("MONGO_DB", "")

    # Redis
    REDIS_URL: str = os.getenv("REDIS_URL", "")

    # Socket.IO
    SOCKETIO_MESSAGE_QUEUE: str = os.getenv("SOCKETIO_MESSAGE_QUEUE", "")

    @property
    def ACCESS_EXPIRES(self) -> timedelta:
        return timedelta(minutes=self.ACCESS_EXPIRES_MIN)

    @property
    def REFRESH_EXPIRES(self) -> timedelta:
        return timedelta(days=self.REFRESH_EXPIRES_DAYS)


settings = Settings()
