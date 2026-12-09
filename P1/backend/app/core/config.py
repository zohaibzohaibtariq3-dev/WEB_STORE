"""Central application settings, loaded from environment variables / .env."""
from functools import lru_cache
from typing import Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_INSECURE_SECRET_MARKERS = ("change-me", "changeme", "secret", "password")


def _normalize_pg_url(url: str) -> str:
    """Force the psycopg (v3) driver so plain postgres:// URLs also work."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    # App
    PROJECT_NAME: str = "Afriva API"
    VERSION: str = "1.0.0"
    ENVIRONMENT: Literal["development", "testing", "production"] = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"
    FRONTEND_URL: str = "http://localhost:3000"
    CORS_ORIGINS: str = "http://localhost:3000"

    # Database
    DATABASE_URL: str
    TEST_DATABASE_URL: str | None = None
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30
    DB_ECHO: bool = False

    # Auth
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Email (optional until Phase 3)
    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USERNAME: str | None = None
    SMTP_PASSWORD: str | None = None
    EMAIL_FROM: str = "no-reply@afriva.com"

    # Cloudinary (optional until Phase 4)
    CLOUDINARY_CLOUD_NAME: str | None = None
    CLOUDINARY_API_KEY: str | None = None
    CLOUDINARY_API_SECRET: str | None = None

    # Payments (optional until Phase 6)
    PAYMENT_PROVIDER_SECRET: str | None = None

    # Uploads
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 5

    @field_validator("DATABASE_URL", "TEST_DATABASE_URL")
    @classmethod
    def _check_db_url(cls, v: str | None) -> str | None:
        if v is None or v == "":
            return None
        v = _normalize_pg_url(v)
        if not v.startswith("postgresql+psycopg://"):
            raise ValueError("Database URL must be a PostgreSQL URL")
        return v

    @field_validator("SECRET_KEY")
    @classmethod
    def _check_secret_length(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters")
        return v

    @model_validator(mode="after")
    def _production_safety(self) -> "Settings":
        if self.ENVIRONMENT == "production":
            if any(m in self.SECRET_KEY.lower() for m in _INSECURE_SECRET_MARKERS):
                raise ValueError("Insecure SECRET_KEY in production")
            if self.DEBUG:
                raise ValueError("DEBUG must be false in production")
        return self

    @property
    def effective_database_url(self) -> str:
        """In testing, always use the test DB so dev data can never be touched."""
        if self.ENVIRONMENT == "testing":
            if not self.TEST_DATABASE_URL:
                raise RuntimeError("TEST_DATABASE_URL must be set when ENVIRONMENT=testing")
            return self.TEST_DATABASE_URL
        return self.DATABASE_URL

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
