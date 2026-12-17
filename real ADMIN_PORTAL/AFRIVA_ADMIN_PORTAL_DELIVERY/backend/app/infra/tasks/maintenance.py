"""Scheduled maintenance: heartbeat, alert evaluation, backups, expired-row cleanup."""
from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta

from sqlalchemy import delete

from app.infra import alerts, backup
from app.infra.celery_app import _redis, celery_app
from app.infra.db import Database
from app.infra.settings import get_settings
from app.infra.tracking import P

log = logging.getLogger("afriva.infra.tasks")
_db: Database | None = None


def _database() -> Database:
    global _db
    if _db is None:
        _db = Database(get_settings())
    return _db


@celery_app.task(name="afriva.maintenance.heartbeat", ignore_result=True)
def heartbeat():
    _redis.sync.set(f"{P}heartbeat:worker", time.time(), ex=3600)


@celery_app.task(name="afriva.maintenance.run_alert_checks", ignore_result=True)
def run_alert_checks():
    return alerts.run_checks(get_settings(), _redis, _database())


def _run_backup(kind: str, fn):
    s = get_settings()
    try:
        result = fn(s)
        backup.record_result(_redis.sync, result, None, kind)
        log.info("backup ok", extra=result)
        return result
    except Exception as exc:
        backup.record_result(_redis.sync, None, str(exc), kind)
        log.error("backup failed: %s", exc)
        raise


@celery_app.task(name="afriva.maintenance.backup_database")
def backup_database():
    return _run_backup("database", backup.backup_database)


@celery_app.task(name="afriva.maintenance.backup_files")
def backup_files():
    return _run_backup("files", backup.backup_files)


@celery_app.task(name="afriva.maintenance.cleanup_expired")
def cleanup_expired():
    """Delete long-expired verification/reset tokens and old sessions. Skips tables/columns that don't exist."""
    s, db = get_settings(), _database()
    now = datetime.utcnow()
    plan = [
        ("email_verification_tokens", timedelta(days=s.token_cleanup_grace_days)),
        ("password_reset_tokens", timedelta(days=s.token_cleanup_grace_days)),
        ("user_sessions", timedelta(days=s.session_cleanup_grace_days)),
    ]
    deleted: dict[str, int] = {}
    with db.engine.begin() as conn:
        for name, grace in plan:
            table = db.table(name)
            if table is None or "expires_at" not in table.c:
                continue
            res = conn.execute(delete(table).where(table.c.expires_at < now - grace))
            deleted[name] = res.rowcount
    log.info("cleanup done", extra={"deleted": deleted})
    return deleted
