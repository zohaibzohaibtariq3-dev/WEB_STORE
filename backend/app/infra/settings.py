"""Infrastructure settings.

Reads the SAME environment variables as the main Afriva backend (DATABASE_URL,
SECRET_KEY, SMTP_*, EMAIL_FROM ...) so one .env file configures everything.
Nothing secret has a default value.
"""
from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _csv(value: str) -> list[str]:
    return [v.strip() for v in value.split(",") if v.strip()]


class InfraSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    # ---- general -----------------------------------------------------------
    environment: str = "production"
    log_level: str = "INFO"
    log_dir: str = ""  # e.g. /var/log/afriva -> also writes a rotating JSON file
    report_timezone: str = "UTC"

    # ---- shared with the main app -------------------------------------------
    database_url: str = ""
    secret_key: SecretStr = SecretStr("")
    jwt_algorithm: str = "HS256"

    # ---- redis / celery -----------------------------------------------------
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = ""  # defaults to redis_url
    celery_result_backend: str = ""  # defaults to redis_url

    # ---- admin access to the monitoring API --------------------------------
    infra_admin_api_key: SecretStr = SecretStr("")
    metrics_token: SecretStr = SecretStr("")  # optional bearer token for /metrics

    # ---- request tracking ----------------------------------------------------
    trust_proxy: bool = True  # read client IP from X-Real-IP / X-Forwarded-For (nginx)
    visitor_active_window_seconds: int = 300
    slow_request_ms: int = 1000
    slow_query_ms: int = 500
    track_excluded_prefixes: str = "/health,/metrics,/docs,/redoc,/openapi.json,/favicon.ico"

    # ---- rate limiting ---------------------------------------------------------
    rate_limit_enabled: bool = True
    rate_limit_default: str = "300/60"  # "<requests>/<seconds>" per IP for every /api/ call
    rate_limit_rules: str = ""  # optional JSON list overriding the built-in sensitive-route rules

    # ---- business-stat mapping (adjust if your enum values differ) ----------
    paid_payment_statuses: str = "paid,completed,success,succeeded,captured"
    excluded_order_statuses: str = "cancelled,canceled,returned,refunded"
    pending_order_statuses: str = "pending"
    low_stock_threshold: int = 5

    # ---- email -----------------------------------------------------------------
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_use_ssl: bool = False  # True for port 465; otherwise STARTTLS is used
    email_from: str = ""
    frontend_url: str = ""

    # ---- backups ---------------------------------------------------------------
    backup_dir: str = "/backups"
    uploads_dir: str = "uploads"
    backup_retention_days: int = 14
    backup_keep_min: int = 3
    backup_max_age_hours: int = 26  # alert if the newest good DB backup is older

    # ---- alerts ---------------------------------------------------------------
    alert_emails: str = ""
    alert_cooldown_minutes: int = 30
    alert_consecutive_checks: int = 3  # breaches in a row (1/min) before firing
    alert_cpu_percent: float = 90.0
    alert_ram_percent: float = 90.0
    alert_disk_percent: float = 85.0
    alert_error_rate_percent: float = 5.0
    alert_p95_ms: float = 2000.0
    alert_db_conn_percent: float = 85.0

    # ---- housekeeping -----------------------------------------------------------
    token_cleanup_grace_days: int = 1
    session_cleanup_grace_days: int = 30

    @field_validator("database_url")
    @classmethod
    def _sync_driver(cls, v: str) -> str:
        # The monitoring layer uses a small synchronous engine. Normalise async drivers.
        return v.replace("+asyncpg", "+psycopg2") if v else v

    # ---- helpers ------------------------------------------------------------------
    @property
    def broker_url(self) -> str:
        return self.celery_broker_url or self.redis_url

    @property
    def result_backend(self) -> str:
        return self.celery_result_backend or self.redis_url

    @property
    def excluded_prefixes(self) -> tuple[str, ...]:
        return tuple(_csv(self.track_excluded_prefixes))

    @property
    def paid_statuses(self) -> list[str]:
        return [s.lower() for s in _csv(self.paid_payment_statuses)]

    @property
    def excluded_order_status_list(self) -> list[str]:
        return [s.lower() for s in _csv(self.excluded_order_statuses)]

    @property
    def pending_statuses(self) -> list[str]:
        return [s.lower() for s in _csv(self.pending_order_statuses)]

    @property
    def alert_recipients(self) -> list[str]:
        return _csv(self.alert_emails)

    def parsed_rate_rules(self) -> list[dict[str, Any]] | None:
        if not self.rate_limit_rules.strip():
            return None
        return json.loads(self.rate_limit_rules)


@lru_cache
def get_settings() -> InfraSettings:
    return InfraSettings()


def reset_settings_cache() -> None:  # used by tests
    get_settings.cache_clear()


__all__ = ["InfraSettings", "get_settings", "reset_settings_cache", "Field"]
