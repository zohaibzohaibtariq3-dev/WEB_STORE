"""Prometheus metrics.

* Per-request metrics are normal prometheus_client objects (multiprocess-safe when
  PROMETHEUS_MULTIPROC_DIR is set - required under gunicorn with several workers).
* Everything that describes the SERVER, DATABASE and BUSINESS is produced by a custom
  collector at scrape time, so the numbers are always read live (never cached stale
  inside a worker).
"""
from __future__ import annotations

import logging
import os
import time
from typing import Iterable

from prometheus_client import (
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
    multiprocess,
)
from prometheus_client.core import CounterMetricFamily, GaugeMetricFamily

from app.infra import system_stats, tracking

log = logging.getLogger("afriva.infra.metrics")

HTTP_REQUESTS = Counter("afriva_http_requests_total", "HTTP requests", ["method", "route", "status"])
HTTP_DURATION = Histogram(
    "afriva_http_request_duration_seconds",
    "HTTP request latency",
    ["method", "route"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
)
HTTP_IN_PROGRESS = Gauge("afriva_http_requests_in_progress", "In-flight requests", multiprocess_mode="livesum")
HTTP_BYTES_IN = Counter("afriva_http_request_bytes_total", "Request body bytes", ["route"])
HTTP_BYTES_OUT = Counter("afriva_http_response_bytes_total", "Response body bytes", ["route"])
RATE_LIMITED = Counter("afriva_rate_limited_total", "Requests rejected with 429", ["rule"])
EXCEPTIONS = Counter("afriva_unhandled_exceptions_total", "Unhandled exceptions", ["route", "exception"])
DB_QUERY_DURATION = Histogram(
    "afriva_db_query_duration_seconds",
    "SQL statement latency (main app engine)",
    buckets=(0.001, 0.005, 0.01, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5),
)
SLOW_QUERIES = Counter("afriva_db_slow_queries_total", "Statements slower than SLOW_QUERY_MS")


class LiveCollector:
    """Scrape-time gauges: system, redis/queues, database, business, backups."""

    def __init__(self, settings, redis_provider, db):
        self.s, self.rp, self.db = settings, redis_provider, db

    def describe(self) -> Iterable:  # makes registration cheap
        return []

    def collect(self):
        yield from self._system()
        yield from self._traffic()
        yield from self._queues_and_backups()
        yield from self._database()
        yield from self._business()

    # -- system ---------------------------------------------------------------
    def _system(self):
        snap = system_stats.snapshot(self.s.backup_dir if os.path.isdir(self.s.backup_dir) else "/")
        g = GaugeMetricFamily("afriva_system_cpu_percent", "CPU utilisation 0-100")
        g.add_metric([], snap["cpu"]["percent"])
        yield g
        g = GaugeMetricFamily("afriva_system_load1", "1-minute load average")
        g.add_metric([], snap["cpu"]["load_avg"][0])
        yield g
        g = GaugeMetricFamily("afriva_system_memory_used_bytes", "RAM used")
        g.add_metric([], snap["memory"]["used"])
        yield g
        g = GaugeMetricFamily("afriva_system_memory_total_bytes", "RAM total")
        g.add_metric([], snap["memory"]["total"])
        yield g
        g = GaugeMetricFamily("afriva_system_disk_used_bytes", "Disk used", labels=["path"])
        t = GaugeMetricFamily("afriva_system_disk_total_bytes", "Disk total", labels=["path"])
        for d in snap["disks"]:
            g.add_metric([d["path"]], d["used"])
            t.add_metric([d["path"]], d["total"])
        yield g
        yield t
        c = CounterMetricFamily("afriva_system_network_bytes", "NIC bytes since boot", labels=["direction"])
        c.add_metric(["sent"], snap["network"]["bytes_sent"])
        c.add_metric(["recv"], snap["network"]["bytes_recv"])
        yield c

    # -- redis-backed traffic ----------------------------------------------------
    def _traffic(self):
        try:
            a = tracking.active_counts(self.rp.sync, self.s.visitor_active_window_seconds)
            day = tracking.day_stats(self.rp.sync, tracking.utcnow().strftime("%Y%m%d"))
        except Exception as exc:  # redis down: expose nothing rather than lie
            log.warning("traffic collector skipped: %s", exc)
            return
        g = GaugeMetricFamily("afriva_visitors_online", "Visitors seen in the active window")
        g.add_metric([], a["visitors_online"])
        yield g
        g = GaugeMetricFamily("afriva_users_online", "Logged-in users seen in the active window")
        g.add_metric([], a["users_online"])
        yield g
        g = GaugeMetricFamily("afriva_visitors_today_unique", "Unique visitors today (UTC)")
        g.add_metric([], day["unique_visitors"])
        yield g
        g = GaugeMetricFamily("afriva_logged_in_users_today_unique", "Unique logged-in users today (UTC)")
        g.add_metric([], day["unique_logged_in_users"])
        yield g

    def _queues_and_backups(self):
        try:
            r = self.rp.sync
            q = GaugeMetricFamily("afriva_celery_queue_length", "Pending Celery messages", labels=["queue"])
            for name in ("default", "email", "maintenance"):
                q.add_metric([name], r.llen(name))
            yield q
            last = r.hgetall(f"{tracking.P}backup:last_ok")
            g = GaugeMetricFamily("afriva_backup_last_success_timestamp", "Epoch of newest good backup", labels=["kind"])
            for kind in ("database", "files"):
                if last.get(f"{kind}_ts"):
                    g.add_metric([kind], float(last[f"{kind}_ts"]))
            yield g
            hb = r.get(f"{tracking.P}heartbeat:worker")
            g = GaugeMetricFamily("afriva_celery_worker_heartbeat_timestamp", "Last worker heartbeat epoch")
            if hb:
                g.add_metric([], float(hb))
            yield g
        except Exception as exc:
            log.warning("queue collector skipped: %s", exc)

    # -- database --------------------------------------------------------------------
    def _database(self):
        try:
            info = self.db.connection_summary()
        except Exception as exc:
            log.warning("db collector skipped: %s", exc)
            g = GaugeMetricFamily("afriva_db_up", "1 if the database answers")
            g.add_metric([], 0)
            yield g
            return
        g = GaugeMetricFamily("afriva_db_up", "1 if the database answers")
        g.add_metric([], 1)
        yield g
        if not info.get("supported"):
            return
        g = GaugeMetricFamily("afriva_db_connections", "Connections by state", labels=["state"])
        for state, n in info["by_state"].items():
            g.add_metric([state], n)
        yield g
        g = GaugeMetricFamily("afriva_db_max_connections", "max_connections")
        g.add_metric([], info["max_connections"])
        yield g
        g = GaugeMetricFamily("afriva_db_size_bytes", "Database size")
        g.add_metric([], info["size_bytes"])
        yield g
        g = GaugeMetricFamily("afriva_db_cache_hit_ratio", "Buffer cache hit ratio 0-1")
        g.add_metric([], info["cache_hit_ratio"] or 0)
        yield g

    # -- business ----------------------------------------------------------------------
    def _business(self):
        try:
            b = self.db.business_summary_cached()
        except Exception as exc:
            log.warning("business collector skipped: %s", exc)
            return
        for key, help_ in (
            ("users_total", "Registered users"),
            ("products_total", "Products"),
            ("low_stock_products", "Products at/below low-stock threshold"),
            ("revenue_total", "Revenue from paid payments"),
            ("orders_total", "Orders (all statuses)"),
        ):
            if b.get(key) is not None:
                g = GaugeMetricFamily(f"afriva_{key}", help_)
                g.add_metric([], float(b[key]))
                yield g
        if b.get("orders_by_status"):
            g = GaugeMetricFamily("afriva_orders_by_status", "Orders per status", labels=["status"])
            for s, n in b["orders_by_status"].items():
                g.add_metric([s], n)
            yield g
        if b.get("payments_by_status"):
            g = GaugeMetricFamily("afriva_payments_by_status", "Payments per status", labels=["status"])
            for s, n in b["payments_by_status"].items():
                g.add_metric([s], n)
            yield g


def render_metrics(live: LiveCollector) -> bytes:
    """Build a fresh registry per scrape (multiprocess-safe) and render it."""
    registry = CollectorRegistry()
    if os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
        multiprocess.MultiProcessCollector(registry)
    else:
        from prometheus_client import REGISTRY

        for coll in list(REGISTRY._collector_to_names):  # noqa: SLF001
            try:
                registry.register(coll)
            except ValueError:
                pass
    registry.register(live)
    return generate_latest(registry)


def observe_slow_query(seconds: float, threshold_ms: int) -> None:
    DB_QUERY_DURATION.observe(seconds)
    if seconds * 1000 >= threshold_ms:
        SLOW_QUERIES.inc()


_ = time  # keep import for potential timing helpers
