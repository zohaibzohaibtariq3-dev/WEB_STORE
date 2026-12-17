"""Automatic alerting: evaluates conditions every minute (Celery beat) and emails admins.

* A condition must be breached ALERT_CONSECUTIVE_CHECKS times in a row before it fires
  (critical ones fire after 2), so a single spike never pages anyone.
* While firing it re-notifies at most once per ALERT_COOLDOWN_MINUTES; a RESOLVED email is
  sent when it clears.
* Every state change is stored in Redis (``afriva:alerts``) and shown in the admin API.
"""
from __future__ import annotations

import json
import logging
import time
from typing import Any

import psutil

from app.infra import emailer, health, tracking
from app.infra.db import Database
from app.infra.settings import InfraSettings

log = logging.getLogger("afriva.infra.alerts")
P = tracking.P


def evaluate(s: InfraSettings, redis_provider, db: Database) -> dict[str, tuple[bool, str, bool]]:
    """Returns {name: (breached, detail, critical)}."""
    out: dict[str, tuple[bool, str, bool]] = {}
    cpu = psutil.cpu_percent(interval=1)
    out["cpu_high"] = (cpu >= s.alert_cpu_percent, f"CPU at {cpu:.0f}% (threshold {s.alert_cpu_percent:.0f}%)", False)
    ram = psutil.virtual_memory().percent
    out["ram_high"] = (ram >= s.alert_ram_percent, f"RAM at {ram:.0f}% (threshold {s.alert_ram_percent:.0f}%)", False)
    disk = psutil.disk_usage("/").percent
    out["disk_high"] = (disk >= s.alert_disk_percent, f"Disk / at {disk:.0f}% (threshold {s.alert_disk_percent:.0f}%)", True)

    d = health.check_database(db)
    out["database_down"] = (not d["ok"], f"Database unreachable ({d.get('error')})" if not d["ok"] else "ok", True)
    if d["ok"] and db.is_postgres:
        try:
            info = db.connection_summary()
            pct = info.get("usage_percent") or 0
            out["db_connections_high"] = (
                pct >= s.alert_db_conn_percent,
                f"{info['total_connections']}/{info['max_connections']} DB connections in use ({pct}%)",
                False,
            )
        except Exception as exc:  # pragma: no cover
            log.warning("db connection check failed: %s", exc)

    r = redis_provider.sync
    win = tracking.window_summary(r, 5)
    enough = win["requests"] >= 20  # avoid alerting on tiny samples
    out["error_rate_high"] = (
        enough and win["error_rate_percent"] >= s.alert_error_rate_percent,
        f"{win['error_rate_percent']}% of {win['requests']} requests returned 5xx in the last 5 min",
        False,
    )
    p95 = win["p95_ms"]
    out["latency_high"] = (
        enough and p95 is not None and p95 >= s.alert_p95_ms,
        f"p95 latency {p95} ms over the last 5 min (threshold {s.alert_p95_ms:.0f} ms)",
        False,
    )
    b = health.check_backup(redis_provider, s)
    out["backup_stale"] = (not b["ok"], f"Database backup problem: {b.get('error') or str(b.get('age_hours')) + 'h old'}", False)
    w = health.check_worker(redis_provider)
    out["worker_down"] = (not w["ok"], f"Background worker not responding ({w.get('error') or str(w.get('age_seconds')) + 's since heartbeat'})", True)
    return out


def _notify(s: InfraSettings, name: str, detail: str, firing: bool) -> bool:
    if not s.alert_recipients:
        return False
    try:
        subject, html_body, text_body = emailer.render_alert(name, detail, firing)
        emailer.send_email(s.alert_recipients, subject, html_body, text_body, s)
        return True
    except Exception as exc:
        log.error("alert email failed: %s", exc)
        return False


def run_checks(s: InfraSettings, redis_provider, db: Database) -> dict[str, Any]:
    r = redis_provider.sync
    results = evaluate(s, redis_provider, db)
    fired, resolved = [], []
    for name, (breached, detail, critical) in results.items():
        need = min(2, s.alert_consecutive_checks) if critical else s.alert_consecutive_checks
        ck, fk, cd = f"{P}alert:count:{name}", f"{P}alert:firing:{name}", f"{P}alert:cool:{name}"
        if breached:
            count = r.incr(ck)
            r.expire(ck, 3600)
            if count >= need:
                was_firing = bool(r.get(fk))
                r.set(fk, detail, ex=86400)
                if not was_firing or r.set(cd, 1, nx=True, ex=s.alert_cooldown_minutes * 60):
                    r.set(cd, 1, ex=s.alert_cooldown_minutes * 60)
                    delivered = _notify(s, name, detail, True)
                    _log_event(r, name, detail, "firing", delivered)
                    fired.append(name)
        else:
            r.delete(ck)
            if r.get(fk):
                r.delete(fk, cd)
                delivered = _notify(s, name, "Condition cleared.", False)
                _log_event(r, name, "cleared", "resolved", delivered)
                resolved.append(name)
    return {"fired": fired, "resolved": resolved, "checked": len(results)}


def _log_event(r, name: str, detail: str, state: str, delivered: bool) -> None:
    r.lpush(f"{P}alerts", json.dumps({"ts": time.time(), "name": name, "state": state, "detail": detail, "email_sent": delivered}))
    r.ltrim(f"{P}alerts", 0, 199)
    log.warning("alert %s: %s - %s", state, name, detail)


def active_alerts(r) -> list[dict[str, str]]:
    return [{"name": k.rsplit(":", 1)[-1], "detail": r.get(k)} for k in r.scan_iter(f"{P}alert:firing:*")]


def recent_alerts(r, limit: int = 50) -> list[dict[str, Any]]:
    return [json.loads(x) for x in r.lrange(f"{P}alerts", 0, limit - 1)]
