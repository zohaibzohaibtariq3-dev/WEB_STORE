"""Celery application: background jobs + the schedule (run beat as ONE instance)."""
from __future__ import annotations

import json
import time

from celery import Celery
from celery.schedules import crontab
from celery.signals import task_failure, task_postrun, task_prerun

from app.infra.logging_config import configure_logging
from app.infra.redis_client import RedisProvider
from app.infra.settings import get_settings
from app.infra.tracking import P

settings = get_settings()
configure_logging(settings.log_level, settings.log_dir)

celery_app = Celery(
    "afriva",
    broker=settings.broker_url,
    backend=settings.result_backend,
    include=["app.infra.tasks.email_tasks", "app.infra.tasks.maintenance"],
)
celery_app.conf.update(
    task_default_queue="default",
    task_routes={"afriva.email.*": {"queue": "email"}, "afriva.maintenance.*": {"queue": "maintenance"}},
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    worker_hijack_root_logger=False,
    result_expires=3600,
    timezone="UTC",
    enable_utc=True,
    broker_connection_retry_on_startup=True,
    task_soft_time_limit=3300,
    task_time_limit=3600,
    beat_schedule={
        "heartbeat": {"task": "afriva.maintenance.heartbeat", "schedule": 30.0},
        "alert-checks": {"task": "afriva.maintenance.run_alert_checks", "schedule": 60.0},
        "backup-database": {"task": "afriva.maintenance.backup_database", "schedule": crontab(hour=2, minute=30)},
        "backup-files": {"task": "afriva.maintenance.backup_files", "schedule": crontab(hour=3, minute=0)},
        "cleanup-expired": {"task": "afriva.maintenance.cleanup_expired", "schedule": crontab(hour=4, minute=0)},
    },
)

_redis = RedisProvider(settings)
_started: dict[str, float] = {}


def _record(entry: dict) -> None:
    try:
        r = _redis.sync
        r.lpush(f"{P}jobs", json.dumps(entry))
        r.ltrim(f"{P}jobs", 0, 199)
    except Exception:
        pass


@task_prerun.connect
def _pre(task_id=None, **_):
    _started[task_id] = time.monotonic()


@task_postrun.connect
def _post(task_id=None, task=None, state=None, **_):
    started = _started.pop(task_id, None)
    if task and not task.name.endswith(("heartbeat", "run_alert_checks")):  # keep the log useful
        _record({"ts": time.time(), "task": task.name, "id": task_id, "state": state,
                 "seconds": round(time.monotonic() - started, 2) if started else None})


@task_failure.connect
def _fail(task_id=None, exception=None, sender=None, **_):
    _record({"ts": time.time(), "task": getattr(sender, "name", "?"), "id": task_id, "state": "FAILURE", "error": str(exception)[:300]})
