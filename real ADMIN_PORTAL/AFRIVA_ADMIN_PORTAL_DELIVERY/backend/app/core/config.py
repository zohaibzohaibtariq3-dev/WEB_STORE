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
    BACKEND_URL: str = "http://localhost:8000"
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"
    FRONTEND_ORIGIN: str | None = None

    # Database
    DATABASE_URL: str
    TEST_DATABASE_URL: str | None = None
    ALLOW_SQLITE: bool = False
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30
    DB_ECHO: bool = False

    # Auth
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    EMAIL_VERIFICATION_EXPIRE_MINUTES: int = 15
    PASSWORD_RESET_EXPIRE_MINUTES: int = 30
    PASSWORD_RESET_OTP_EXPIRE_MINUTES: int = 5
    OTP_MAX_ATTEMPTS: int = 5
    EMAIL_RESEND_COOLDOWN_SECONDS: int = 60
    PASSWORD_HISTORY_LIMIT: int = 5

    # Rate limiting (in-memory, per process; use a shared store such as Redis behind multiple workers)
    RATE_LIMIT_ENABLED: bool = True
    TRUST_PROXY_HEADERS: bool = False  # honour X-Forwarded-For only when behind a trusted proxy

    # Email (SMTP). Without SMTP_HOST, emails are only logged (development only).
    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USERNAME: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_STARTTLS: bool = True
    SMTP_USE_SSL: bool = False
    SMTP_TIMEOUT_SECONDS: int = 15
    EMAIL_FROM: str = "no-reply@afriva.com"

    # Cloudinary (optional; local disk storage is used when not configured)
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
    def _check_db_url(cls, v: str | None, info) -> str | None:
        if v is None or v == "":
            return None
        v = _normalize_pg_url(v)
        if v.startswith("sqlite"):
            return v
        if not v.startswith("postgresql+psycopg://"):
            raise ValueError("Database URL must be a PostgreSQL URL")
        return v

    @field_validator("SECRET_KEY")
    @classmethod
    def _check_secret_length(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters")
        return v

    @field_validator("SMTP_HOST", "CLOUDINARY_CLOUD_NAME", "CLOUDINARY_API_KEY",
                     "CLOUDINARY_API_SECRET", "PAYMENT_PROVIDER_SECRET", "SMTP_USERNAME", "SMTP_PASSWORD")
    @classmethod
    def _empty_to_none(cls, v: str | None) -> str | None:
        return v or None

    @model_validator(mode="after")
    def _production_safety(self) -> "Settings":
        if not self.ALLOW_SQLITE:
            for url in (self.DATABASE_URL, self.TEST_DATABASE_URL):
                if url and url.startswith("sqlite"):
                    raise ValueError("Database URL must be a PostgreSQL URL (set ALLOW_SQLITE=true for local SQLite)")
        if self.ENVIRONMENT == "production":
            if any(m in self.SECRET_KEY.lower() for m in _INSECURE_SECRET_MARKERS):
                raise ValueError("Insecure SECRET_KEY in production")
            if self.DEBUG:
                raise ValueError("DEBUG must be false in production")
            if not self.SMTP_HOST:
                raise ValueError("SMTP_HOST is required in production")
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
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        if self.FRONTEND_ORIGIN and self.FRONTEND_ORIGIN.strip() not in origins:
            origins.append(self.FRONTEND_ORIGIN.strip())
        return origins

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    @property
    def cloudinary_configured(self) -> bool:
        return bool(self.CLOUDINARY_CLOUD_NAME and self.CLOUDINARY_API_KEY and self.CLOUDINARY_API_SECRET)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
