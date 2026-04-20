from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import List, Optional


class Settings(BaseSettings):
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "info"

    DATABASE_URL: str = "postgresql+asyncpg://posrecon:posrecon_secret@localhost:5435/posrecon_db"
    DATABASE_POOL_SIZE: int = 5
    DATABASE_MAX_OVERFLOW: int = 10

    REDIS_URL: str = "redis://localhost:6382"
    RABBITMQ_URL: str = "amqp://posrecon:posrecon_secret@localhost:5676/"

    # MinIO / S3 — optional, video clips disabled if empty
    MINIO_ENDPOINT: str = ""
    MINIO_ACCESS_KEY: str = ""
    MINIO_SECRET_KEY: str = ""
    MINIO_BUCKET: str = "posrecon-clips"
    MINIO_SECURE: bool = False

    SECRET_KEY: str = "dev-secret-change-in-production-64chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    ALLOWED_ORIGINS: List[str] = ["*"]

    ANTHROPIC_API_KEY: str = ""

    MPESA_CONSUMER_KEY: str = ""
    MPESA_CONSUMER_SECRET: str = ""
    MPESA_SHORTCODE: str = "174379"
    MPESA_PASSKEY: str = ""
    MPESA_BASE_URL: str = "https://sandbox.safaricom.co.ke"

    NVR_TYPE: str = "simulated"
    NVR_HOST: str = "192.168.1.100"
    NVR_USERNAME: str = "admin"
    NVR_PASSWORD: str = "admin"
    NVR_PORT: int = 554

    CLIP_DURATION_SECONDS: int = 90
    BREAK_ESCALATION_AGE_HOURS: int = 24
    CASH_TOLERANCE_KES: float = 50.0
    AUTO_MATCH_CONFIDENCE: float = 0.95

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def fix_db_scheme(cls, v: str) -> str:
        if v and v.startswith("postgresql://"):
            return v.replace("postgresql://", "postgresql+asyncpg://", 1)
        return v

    @property
    def minio_enabled(self) -> bool:
        return bool(self.MINIO_ENDPOINT and self.MINIO_ACCESS_KEY)

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
