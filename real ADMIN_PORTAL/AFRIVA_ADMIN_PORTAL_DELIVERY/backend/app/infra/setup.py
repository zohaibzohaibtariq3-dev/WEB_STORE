"""One-call integration with the existing FastAPI application."""
from __future__ import annotations

import logging
import hmac
from dataclasses import dataclass
from typing import Callable

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST
from sqlalchemy.engine import Engine

from app.infra import metrics
from app.infra.admin_router import build_admin_router
from app.infra.db import Database
from app.infra.logging_config import configure_logging
from app.infra.middleware import InfraMiddleware
from app.infra.rate_limit import RateLimiter, build_rules, parse_default
from app.infra.redis_client import RedisProvider
from app.infra.settings import InfraSettings, get_settings

log = logging.getLogger("afriva.infra")


@dataclass
class Infra:
    settings: InfraSettings
    redis: RedisProvider
    db: Database
    limiter: RateLimiter


def setup_infra(
    app: FastAPI,
    *,
    admin_dependency: Callable | None = None,
    engine: Engine | None = None,
    settings: InfraSettings | None = None,
    redis_async=None,
    redis_sync=None,
    admin_prefix: str = "/api/v1/admin/monitoring",
) -> Infra:
    """Attach monitoring, rate limiting, health probes, /metrics and the admin monitoring API.

    admin_dependency : your existing "current admin" dependency (e.g. ``get_current_admin``).
                       If omitted, the monitoring API is protected by the X-Admin-Key header
                       (INFRA_ADMIN_API_KEY).
    engine           : your main SQLAlchemy engine - enables per-query latency metrics and slow
                       query logging. Optional.
    Call this BEFORE adding CORSMiddleware so that 429 responses also carry CORS headers.
    """
    s = settings or get_settings()
    configure_logging(s.log_level, s.log_dir)
    redis = RedisProvider(s, redis_async, redis_sync)
    db = Database(s)
    limiter = RateLimiter(build_rules(s.parsed_rate_rules()), parse_default(s.rate_limit_default))
    infra = Infra(s, redis, db, limiter)
    live = metrics.LiveCollector(s, redis, db)

    if engine is not None:
        db.install_query_timing(engine, lambda sec: metrics.observe_slow_query(sec, s.slow_query_ms))

    # the monitoring API itself must not show up as visitor traffic
    app.add_middleware(InfraMiddleware, settings=s, redis=redis, limiter=limiter, extra_excluded=(admin_prefix,))
    app.include_router(build_admin_router(infra, admin_dependency), prefix=admin_prefix)
    app.state.infra = infra

    @app.get("/health/live", include_in_schema=False)
    async def health_live():
        return {"status": "ok"}

    @app.get("/health/ready", include_in_schema=False)
    def health_ready():
        from app.infra import health

        ok_db, ok_redis = health.check_database(db)["ok"], health.check_redis(redis)["ok"]
        body = {"status": "ok" if ok_db and ok_redis else "unavailable"}
        return JSONResponse(body, status_code=200 if ok_db and ok_redis else 503)

    @app.get("/metrics", include_in_schema=False)
    def prometheus_metrics(request: Request):
        token = s.metrics_token.get_secret_value()
        if token:
            supplied = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
            if not hmac.compare_digest(supplied, token):
                return Response(status_code=401)
        return Response(metrics.render_metrics(live), media_type=CONTENT_TYPE_LATEST)

    log.info("afriva infra attached", extra={"admin_prefix": admin_prefix})
    return infra
