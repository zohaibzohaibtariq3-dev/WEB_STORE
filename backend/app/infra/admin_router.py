"""Admin monitoring API  ->  /api/v1/admin/monitoring/*   (JSON + SSE, no frontend included).

Every number comes from live sources: Redis counters written by the middleware, psutil,
PostgreSQL system views and your real tables. Anything that cannot be measured is returned as
``null`` - never as a made-up value.
"""
from __future__ import annotations

import asyncio
import hmac
import json
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse

from app.infra import alerts, backup, health, system_stats, tracking
from app.infra.tracking import P


def build_admin_router(infra, admin_dependency: Callable | None) -> APIRouter:
    s, rp, db = infra.settings, infra.redis, infra.db

    def api_key_guard(x_admin_key: str | None = Header(default=None)) -> None:
        configured = s.infra_admin_api_key.get_secret_value()
        if not configured:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "INFRA_ADMIN_API_KEY is not configured")
        if not x_admin_key or not hmac.compare_digest(x_admin_key, configured):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid admin key")

    guard = admin_dependency or api_key_guard
    router = APIRouter(tags=["admin-monitoring"], dependencies=[Depends(guard)])

    # ---------------------------------------------------------------- helpers
    def _safe(fn, default):
        try:
            return fn()
        except Exception:
            return default

    def _overview() -> dict[str, Any]:
        r = rp.sync
        act = _safe(lambda: tracking.active_counts(r, s.visitor_active_window_seconds),
                    {"visitors_online": None, "users_online": None, "visitors_last_minute": None,
                     "window_seconds": s.visitor_active_window_seconds})
        perf = _safe(lambda: tracking.window_summary(r, 5),
                     {k: None for k in ("requests", "requests_per_minute", "errors_4xx", "errors_5xx",
                                        "error_rate_percent", "avg_ms", "p50_ms", "p95_ms", "p99_ms")})
        snap = system_stats.snapshot()
        out: dict[str, Any] = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "traffic": {**act, "requests_per_minute_5m": perf["requests_per_minute"]},
            "api": {k: perf[k] for k in ("avg_ms", "p50_ms", "p95_ms", "p99_ms", "error_rate_percent", "errors_5xx")},
            "server": {
                "cpu_percent": snap["cpu"]["percent"],
                "load_avg": snap["cpu"]["load_avg"],
                "ram_percent": snap["memory"]["percent"],
                "disk_percent": snap["disks"][0]["percent"] if snap["disks"] else None,
                "uptime_seconds": snap["uptime_seconds"],
            },
            "health": health.deep_health(s, rp, db),
            "active_alerts": _safe(lambda: alerts.active_alerts(r), []),
        }
        try:
            b = db.business_summary_cached(5)
            out["business"] = {k: b.get(k) for k in ("orders_today", "orders_pending", "revenue_today", "users_total", "low_stock_products")}
            if db.is_postgres:
                c = db.connection_summary()
                out["database"] = {"connections": c["total_connections"], "max": c["max_connections"], "usage_percent": c["usage_percent"]}
        except Exception as exc:
            out["business"] = {"error": type(exc).__name__}
        return out

    # ---------------------------------------------------------------- routes
    @router.get("/overview", summary="One-call snapshot for the dashboard header")
    def overview():
        return _overview()

    @router.get("/stream", summary="Server-Sent Events: overview pushed every few seconds")
    async def stream(request: Request, interval: int = Query(3, ge=2, le=30)):
        async def gen():
            while not await request.is_disconnected():
                data = await run_in_threadpool(_overview)
                yield f"event: overview\ndata: {json.dumps(data, default=str)}\n\n"
                await asyncio.sleep(interval)

        return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @router.get("/visitors", summary="Online visitors/users and daily uniques")
    def visitors(window_seconds: int = Query(300, ge=30, le=3600), hours: int = Query(24, ge=1, le=168)):
        r = rp.sync
        today = tracking.utcnow()
        days = [(today - timedelta(days=i)).strftime("%Y%m%d") for i in range(7)]
        return {
            **_safe(lambda: tracking.active_counts(r, window_seconds),
                     {"visitors_online": None, "users_online": None, "visitors_last_minute": None,
                      "window_seconds": window_seconds}),
            "today": _safe(lambda: tracking.day_stats(r, days[0]), None),
            "last_7_days": _safe(lambda: [{"day": d, **{k: v for k, v in tracking.day_stats(r, d).items() if k.startswith("unique")}} for d in days], []),
            "hourly_requests": _safe(lambda: tracking.hourly_series(r, hours), []),
        }

    @router.get("/traffic", summary="Request volume, status classes and bandwidth by hour")
    def traffic(hours: int = Query(24, ge=1, le=168)):
        r = rp.sync
        series = _safe(lambda: tracking.hourly_series(r, hours), [])
        keys = ("requests", "2xx", "3xx", "4xx", "5xx", "bytes_in", "bytes_out")
        totals = {k: (sum(h[k] for h in series) if series else None) for k in keys}
        return {
            "hours": hours,
            "totals": totals,
            "series": series,
            "top_routes_today": _safe(lambda: tracking.day_stats(r, tracking.utcnow().strftime("%Y%m%d"))["top_routes"], []),
        }

    @router.get("/system", summary="CPU, RAM, disk, network and bandwidth")
    def system():
        snap = system_stats.snapshot(s.backup_dir if s.backup_dir != "/" else None)
        snap["bandwidth"] = _safe(lambda: system_stats.net_rates(rp.sync),
                                  {"sent_per_sec": None, "recv_per_sec": None, "interval_seconds": None})
        snap["top_processes_by_memory"] = system_stats.top_processes(5)
        return snap

    @router.get("/api-performance", summary="Latency percentiles, error rates, slowest routes")
    def api_performance(minutes: int = Query(60, ge=5, le=1440)):
        r = rp.sync
        return {
            "summary": _safe(lambda: tracking.window_summary(r, minutes),
                             {k: None for k in ("requests", "requests_per_minute", "errors_4xx", "errors_5xx",
                                                "error_rate_percent", "avg_ms", "p50_ms", "p95_ms", "p99_ms")}),
            "series": _safe(lambda: tracking.minute_series(r, minutes), []),
            "slowest_routes": _safe(lambda: tracking.route_table(r, minutes)[:15], []),
            "recent_slow_requests": _safe(lambda: tracking.recent_events(r, "slow", 20), []),
        }

    @router.get("/database", summary="Connections, locks, long queries, table sizes")
    def database():
        try:
            return db.database_report()
        except Exception as exc:
            raise HTTPException(503, f"database unreachable: {type(exc).__name__}") from exc

    @router.post("/database/connections/{pid}/terminate", summary="Terminate one backend connection of this database")
    def terminate(pid: int):
        result = db.terminate_connection(pid)
        if not result.get("terminated"):
            raise HTTPException(404, result.get("reason", "not terminated"))
        return result

    @router.get("/business", summary="Users, products, orders, payments (live from your tables)")
    def business():
        data = db.business_summary()
        data["recent_orders"] = db.recent_orders(10)
        return data

    @router.get("/errors", summary="Centralised error tracking")
    def errors(limit: int = Query(50, ge=1, le=500)):
        r = rp.sync
        today = tracking.utcnow().strftime("%Y%m%d")
        by_type = _safe(lambda: r.hgetall(f"{P}errors:count:{today}"), {})
        summary = _safe(lambda: tracking.window_summary(r, 60), {"errors_5xx": None})
        return {
            "last_hour_5xx": summary["errors_5xx"],
            "today_by_type": {k: int(v) for k, v in by_type.items()},
            "recent": _safe(lambda: tracking.recent_events(r, "errors", limit), []),
        }

    @router.get("/health", summary="Deep health check")
    def deep():
        return health.deep_health(s, rp, db)

    @router.get("/alerts", summary="Active and recent alerts")
    def alert_list(limit: int = Query(50, ge=1, le=200)):
        r = rp.sync
        return {
            "active": _safe(lambda: alerts.active_alerts(r), []),
            "recent": _safe(lambda: alerts.recent_alerts(r, limit), []),
        }

    @router.get("/rate-limits", summary="Requests rejected by the rate limiter")
    def rate_limits():
        r = rp.sync
        today = tracking.utcnow().strftime("%Y%m%d")

        def blocked() -> dict[str, int]:
            out = {}
            for key in r.scan_iter(f"{P}rl:blocked:*"):
                out[key.rsplit(":", 1)[-1]] = int(r.hget(key, today) or 0)
            return out

        return {"blocked_today_by_rule": _safe(blocked, {})}

    @router.get("/backups", summary="Backup files and last results")
    def backups():
        r = rp.sync
        return {
            "files": backup.list_backups(s),
            "last_ok": _safe(lambda: r.hgetall(f"{P}backup:last_ok"), {}),
            "history": _safe(lambda: [json.loads(x) for x in r.lrange(f"{P}backup:history", 0, 19)], []),
        }

    @router.post("/backups/run", status_code=202, summary="Queue a backup now")
    def run_backup(kind: str = Query("database", pattern="^(database|files|all)$")):
        from app.infra.tasks import maintenance

        queued = []
        if kind in ("database", "all"):
            queued.append(maintenance.backup_database.delay().id)
        if kind in ("files", "all"):
            queued.append(maintenance.backup_files.delay().id)
        return {"queued_task_ids": queued}

    @router.get("/jobs", summary="Background task status")
    def jobs():
        r = rp.sync
        return {
            "queues": _safe(lambda: {q: r.llen(q) for q in ("default", "email", "maintenance")},
                            {"default": None, "email": None, "maintenance": None}),
            "worker": health.check_worker(rp),
            "recent": _safe(lambda: tracking.recent_events(r, "jobs", 50), []),
        }

    return router
