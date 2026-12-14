"""Real-time traffic tracking stored in Redis (shared by every worker/replica).

Key layout (all prefixed ``afriva:``):

  vis:active            ZSET  visitor-hash -> last-seen epoch   (online visitors)
  usr:active            ZSET  user-id      -> last-seen epoch   (logged-in users online)
  vis:day:<YYYYMMDD>    HLL   unique visitors per day
  usr:day:<YYYYMMDD>    HLL   unique logged-in users per day
  req:hour:<YYYYMMDDHH> HASH  total/2xx/3xx/4xx/5xx/bytes_in/bytes_out
  req:min:<YYYYMMDDHHMM>HASH  count/sum_ms/e4xx/e5xx/b_<le>  (latency histogram)
  route:min:<minute>    HASH  "<route>|c", "<route>|ms", "<route>|e"
  paths:day:<YYYYMMDD>  ZSET  route -> hits
  dev:day:<YYYYMMDD>    HASH  desktop/mobile/tablet
  errors                LIST  last 500 error events (JSON)
  slow                  LIST  last 200 slow requests (JSON)

Visitors are stored only as a keyed hash of (IP + user-agent); raw IPs are never
written to Redis.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import time
from datetime import datetime, timedelta, timezone
from typing import Any

P = "afriva:"
LATENCY_BUCKETS_MS = (5, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000)

_BOT_MARKERS = (
    "bot", "crawler", "spider", "slurp", "curl/", "wget/", "python-requests", "httpx", "go-http-client",
    "uptime", "monitor", "headless", "postman", "insomnia", "prometheus", "healthcheck", "kube-probe",
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def classify_device(user_agent: str) -> str:
    ua = (user_agent or "").lower()
    if not ua or any(m in ua for m in _BOT_MARKERS):
        return "bot"
    if "ipad" in ua or "tablet" in ua:
        return "tablet"
    if "mobi" in ua or "android" in ua or "iphone" in ua:
        return "mobile"
    return "desktop"


def visitor_hash(secret: str, ip: str, user_agent: str, explicit_id: str | None = None) -> str:
    material = f"id:{explicit_id}" if explicit_id else f"{ip}|{user_agent}"
    return hmac.new((secret or "afriva").encode(), material.encode(), hashlib.sha256).hexdigest()[:20]


def _bucket(ms: float) -> str:
    for le in LATENCY_BUCKETS_MS:
        if ms <= le:
            return f"b_{le}"
    return "b_inf"


async def record_request(
    r,
    *,
    now: datetime,
    route: str,
    status: int,
    duration_ms: float,
    bytes_in: int,
    bytes_out: int,
    visitor: str | None,
    device: str,
    user_id: str | None,
    active_window: int,
    count_visitor: bool = True,
) -> None:
    """One pipelined round-trip per request. Callers must swallow exceptions."""
    ts = now.timestamp()
    day, hour, minute = now.strftime("%Y%m%d"), now.strftime("%Y%m%d%H"), now.strftime("%Y%m%d%H%M")
    klass = f"{status // 100}xx"
    pipe = r.pipeline(transaction=False)

    hk = f"{P}req:hour:{hour}"
    pipe.hincrby(hk, "total", 1)
    pipe.hincrby(hk, klass, 1)
    pipe.hincrby(hk, "bytes_in", bytes_in)
    pipe.hincrby(hk, "bytes_out", bytes_out)
    pipe.expire(hk, 35 * 86400)

    mk = f"{P}req:min:{minute}"
    pipe.hincrby(mk, "count", 1)
    pipe.hincrbyfloat(mk, "sum_ms", round(duration_ms, 3))
    pipe.hincrby(mk, _bucket(duration_ms), 1)
    if status >= 500:
        pipe.hincrby(mk, "e5xx", 1)
    elif status >= 400:
        pipe.hincrby(mk, "e4xx", 1)
    pipe.expire(mk, 26 * 3600)

    rk = f"{P}route:min:{minute}"
    pipe.hincrby(rk, f"{route}|c", 1)
    pipe.hincrbyfloat(rk, f"{route}|ms", round(duration_ms, 3))
    if status >= 500:
        pipe.hincrby(rk, f"{route}|e", 1)
    pipe.expire(rk, 26 * 3600)

    pk = f"{P}paths:day:{day}"
    pipe.zincrby(pk, 1, route)
    pipe.expire(pk, 40 * 86400)

    if visitor:
        dv = f"{P}dev:day:{day}"
        pipe.hincrby(dv, device, 1)
        pipe.expire(dv, 40 * 86400)
        if count_visitor:  # bots/monitors are counted as traffic but never as visitors
            pipe.zadd(f"{P}vis:active", {visitor: ts})
            pipe.zremrangebyscore(f"{P}vis:active", "-inf", ts - 3600)
            dk = f"{P}vis:day:{day}"
            pipe.pfadd(dk, visitor)
            pipe.expire(dk, 40 * 86400)
    if user_id:
        pipe.zadd(f"{P}usr:active", {user_id: ts})
        pipe.zremrangebyscore(f"{P}usr:active", "-inf", ts - 3600)
        uk = f"{P}usr:day:{day}"
        pipe.pfadd(uk, user_id)
        pipe.expire(uk, 40 * 86400)
    await pipe.execute()


async def push_event(r, key: str, event: dict[str, Any], cap: int) -> None:
    pipe = r.pipeline(transaction=False)
    pipe.lpush(f"{P}{key}", json.dumps(event, default=str))
    pipe.ltrim(f"{P}{key}", 0, cap - 1)
    await pipe.execute()


async def count_error_type(r, day: str, name: str) -> None:
    k = f"{P}errors:count:{day}"
    pipe = r.pipeline(transaction=False)
    pipe.hincrby(k, name, 1)
    pipe.expire(k, 40 * 86400)
    await pipe.execute()


# --------------------------------------------------------------------------- readers (sync)
def percentile_from_buckets(buckets: dict[str, int], q: float) -> float | None:
    total = sum(buckets.values())
    if total == 0:
        return None
    target, seen, prev = q * total, 0, 0
    for le in LATENCY_BUCKETS_MS:
        c = buckets.get(f"b_{le}", 0)
        if seen + c >= target and c:
            frac = (target - seen) / c
            return round(prev + (le - prev) * frac, 1)
        seen += c
        prev = le
    return float(LATENCY_BUCKETS_MS[-1])  # everything above the last bucket


def _minutes(now: datetime, n: int) -> list[datetime]:
    base = now.replace(second=0, microsecond=0)
    return [base - timedelta(minutes=i) for i in range(n - 1, -1, -1)]


def minute_series(r, minutes: int, now: datetime | None = None) -> list[dict[str, Any]]:
    now = now or utcnow()
    mins = _minutes(now, minutes)
    pipe = r.pipeline(transaction=False)
    for m in mins:
        pipe.hgetall(f"{P}req:min:{m.strftime('%Y%m%d%H%M')}")
    out = []
    for m, h in zip(mins, pipe.execute()):
        count = int(h.get("count", 0))
        buckets = {k: int(v) for k, v in h.items() if k.startswith("b_")}
        out.append(
            {
                "minute": m.isoformat(),
                "requests": count,
                "avg_ms": round(float(h.get("sum_ms", 0)) / count, 1) if count else None,
                "p50_ms": percentile_from_buckets(buckets, 0.50),
                "p95_ms": percentile_from_buckets(buckets, 0.95),
                "p99_ms": percentile_from_buckets(buckets, 0.99),
                "errors_4xx": int(h.get("e4xx", 0)),
                "errors_5xx": int(h.get("e5xx", 0)),
            }
        )
    return out


def window_summary(r, minutes: int, now: datetime | None = None) -> dict[str, Any]:
    series = minute_series(r, minutes, now)
    total = sum(s["requests"] for s in series)
    e5 = sum(s["errors_5xx"] for s in series)
    e4 = sum(s["errors_4xx"] for s in series)
    # merge histograms for a true window percentile
    now = now or utcnow()
    pipe = r.pipeline(transaction=False)
    for m in _minutes(now, minutes):
        pipe.hgetall(f"{P}req:min:{m.strftime('%Y%m%d%H%M')}")
    merged: dict[str, int] = {}
    sum_ms = 0.0
    for h in pipe.execute():
        sum_ms += float(h.get("sum_ms", 0))
        for k, v in h.items():
            if k.startswith("b_"):
                merged[k] = merged.get(k, 0) + int(v)
    return {
        "minutes": minutes,
        "requests": total,
        "requests_per_minute": round(total / minutes, 2),
        "errors_4xx": e4,
        "errors_5xx": e5,
        "error_rate_percent": round(100 * e5 / total, 2) if total else 0.0,
        "avg_ms": round(sum_ms / total, 1) if total else None,
        "p50_ms": percentile_from_buckets(merged, 0.50),
        "p95_ms": percentile_from_buckets(merged, 0.95),
        "p99_ms": percentile_from_buckets(merged, 0.99),
    }


def hourly_series(r, hours: int, now: datetime | None = None) -> list[dict[str, Any]]:
    now = now or utcnow()
    base = now.replace(minute=0, second=0, microsecond=0)
    hrs = [base - timedelta(hours=i) for i in range(hours - 1, -1, -1)]
    pipe = r.pipeline(transaction=False)
    for h in hrs:
        pipe.hgetall(f"{P}req:hour:{h.strftime('%Y%m%d%H')}")
    out = []
    for h, d in zip(hrs, pipe.execute()):
        out.append(
            {
                "hour": h.isoformat(),
                "requests": int(d.get("total", 0)),
                "2xx": int(d.get("2xx", 0)),
                "3xx": int(d.get("3xx", 0)),
                "4xx": int(d.get("4xx", 0)),
                "5xx": int(d.get("5xx", 0)),
                "bytes_in": int(d.get("bytes_in", 0)),
                "bytes_out": int(d.get("bytes_out", 0)),
            }
        )
    return out


def active_counts(r, window: int, now: datetime | None = None) -> dict[str, int]:
    ts = (now or utcnow()).timestamp()
    pipe = r.pipeline(transaction=False)
    pipe.zcount(f"{P}vis:active", ts - window, "+inf")
    pipe.zcount(f"{P}usr:active", ts - window, "+inf")
    pipe.zcount(f"{P}vis:active", ts - 60, "+inf")
    v, u, v60 = pipe.execute()
    return {"visitors_online": int(v), "users_online": int(u), "visitors_last_minute": int(v60), "window_seconds": window}


def day_stats(r, day: str) -> dict[str, Any]:
    pipe = r.pipeline(transaction=False)
    pipe.pfcount(f"{P}vis:day:{day}")
    pipe.pfcount(f"{P}usr:day:{day}")
    pipe.hgetall(f"{P}dev:day:{day}")
    pipe.zrevrange(f"{P}paths:day:{day}", 0, 9, withscores=True)
    v, u, dev, paths = pipe.execute()
    return {
        "unique_visitors": int(v),
        "unique_logged_in_users": int(u),
        "devices": {k: int(x) for k, x in dev.items()},
        "top_routes": [{"route": p, "hits": int(s)} for p, s in paths],
    }


def route_table(r, minutes: int, now: datetime | None = None) -> list[dict[str, Any]]:
    now = now or utcnow()
    pipe = r.pipeline(transaction=False)
    for m in _minutes(now, minutes):
        pipe.hgetall(f"{P}route:min:{m.strftime('%Y%m%d%H%M')}")
    agg: dict[str, dict[str, float]] = {}
    for h in pipe.execute():
        for k, v in h.items():
            route, _, field = k.rpartition("|")
            a = agg.setdefault(route, {"c": 0, "ms": 0.0, "e": 0})
            a[field] = a.get(field, 0) + float(v)
    rows = [
        {
            "route": route,
            "requests": int(a["c"]),
            "avg_ms": round(a["ms"] / a["c"], 1) if a["c"] else None,
            "errors_5xx": int(a["e"]),
        }
        for route, a in agg.items()
    ]
    return sorted(rows, key=lambda x: (x["avg_ms"] or 0), reverse=True)


def recent_events(r, key: str, limit: int) -> list[dict[str, Any]]:
    raw = r.lrange(f"{P}{key}", 0, max(0, limit - 1))
    out = []
    for item in raw:
        try:
            out.append(json.loads(item))
        except ValueError:
            continue
    return out
