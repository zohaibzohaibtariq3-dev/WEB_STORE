"""Deep health evaluation shared by the admin API, readiness probe and alert task."""
from __future__ import annotations

import time
from typing import Any

import psutil

from app.infra import tracking
from app.infra.db import Database
from app.infra.settings import InfraSettings


def check_redis(redis_provider) -> dict[str, Any]:
    t = time.perf_counter()
    try:
        redis_provider.sync.ping()
        return {"ok": True, "latency_ms": round((time.perf_counter() - t) * 1000, 2)}
    except Exception as exc:
        return {"ok": False, "error": type(exc).__name__}


def check_database(db: Database) -> dict[str, Any]:
    try:
        return {"ok": True, "latency_ms": db.ping()}
    except Exception as exc:
        return {"ok": False, "error": type(exc).__name__}


def check_worker(redis_provider) -> dict[str, Any]:
    try:
        hb = redis_provider.sync.get(f"{tracking.P}heartbeat:worker")
    except Exception as exc:
        return {"ok": False, "error": type(exc).__name__}
    if not hb:
        return {"ok": False, "error": "no heartbeat recorded (worker/beat not running?)"}
    age = time.time() - float(hb)
    return {"ok": age < 120, "age_seconds": round(age, 1)}


def check_backup(redis_provider, s: InfraSettings) -> dict[str, Any]:
    try:
        last = redis_provider.sync.hgetall(f"{tracking.P}backup:last_ok")
    except Exception as exc:
        return {"ok": False, "error": type(exc).__name__}
    ts = last.get("database_ts")
    if not ts:
        return {"ok": False, "error": "no successful database backup recorded yet"}
    age_h = (time.time() - float(ts)) / 3600
    return {"ok": age_h <= s.backup_max_age_hours, "age_hours": round(age_h, 1), "file": last.get("database_file")}


def deep_health(s: InfraSettings, redis_provider, db: Database) -> dict[str, Any]:
    checks = {
        "database": check_database(db),
        "redis": check_redis(redis_provider),
    }
    critical_ok = all(c["ok"] for c in checks.values())
    if checks["redis"]["ok"]:
        checks["worker"] = check_worker(redis_provider)
        checks["backup"] = check_backup(redis_provider, s)
    disk = psutil.disk_usage("/")
    checks["disk"] = {"ok": disk.percent < s.alert_disk_percent, "percent": disk.percent}
    checks["memory"] = {"ok": psutil.virtual_memory().percent < s.alert_ram_percent, "percent": psutil.virtual_memory().percent}
    status = "down" if not critical_ok else ("ok" if all(c["ok"] for c in checks.values()) else "degraded")
    return {"status": status, "checks": checks}
