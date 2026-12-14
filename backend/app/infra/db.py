"""Database access for the monitoring layer.

* Uses a small dedicated SQLAlchemy engine (pool_size 3) - never competes with request traffic.
* Business statistics read your EXISTING tables by reflection, so no models are imported and
  nothing in your schema is modified. Column names are resolved from candidate lists; when a
  column cannot be found the metric is reported as ``null`` (never invented).
* PostgreSQL-specific monitoring degrades gracefully on other dialects.
"""
from __future__ import annotations

import logging
import re
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import MetaData, String, Table, create_engine, event, func, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.sql import ColumnElement

from app.infra.settings import InfraSettings

log = logging.getLogger("afriva.infra.db")

TOTAL_COLS = ("total_amount", "total", "grand_total", "amount_total")
STATUS_COLS = ("status", "order_status")
PAY_STATUS_COLS = ("payment_status",)
PAY_AMOUNT_COLS = ("amount", "total_amount")
CREATED_COLS = ("created_at", "created", "date_created", "created_on")
STOCK_COLS = ("stock_quantity", "stock", "quantity", "inventory")
ACTIVE_COLS = ("is_active", "active")
ROLE_COLS = ("role", "role_name", "is_admin", "is_superuser")


def _col(table: Table | None, candidates: tuple[str, ...]):
    if table is None:
        return None
    for name in candidates:
        if name in table.c:
            return table.c[name]
    return None


def _lower_text(col) -> ColumnElement:
    # cast so PostgreSQL ENUM columns compare cleanly against plain strings
    return func.lower(col.cast(String))


class Database:
    def __init__(self, settings: InfraSettings, engine: Engine | None = None):
        self.s = settings
        self._engine = engine
        self._meta: MetaData | None = None
        self._lock = threading.Lock()
        self._biz_cache: tuple[float, dict[str, Any]] | None = None

    # ---------------------------------------------------------------- engine
    @property
    def engine(self) -> Engine:
        if self._engine is None:
            if not self.s.database_url:
                raise RuntimeError("DATABASE_URL is not set")
            self._engine = create_engine(
                self.s.database_url, pool_size=3, max_overflow=2, pool_pre_ping=True, pool_recycle=1800
            )
        return self._engine

    @property
    def is_postgres(self) -> bool:
        return self.engine.dialect.name == "postgresql"

    def ping(self) -> float:
        t = time.perf_counter()
        with self.engine.connect() as c:
            c.execute(text("SELECT 1"))
        return round((time.perf_counter() - t) * 1000, 2)

    def tables(self) -> MetaData:
        with self._lock:
            if self._meta is None:
                md = MetaData()
                md.reflect(bind=self.engine)
                self._meta = md
            return self._meta

    def refresh_schema(self) -> None:
        with self._lock:
            self._meta = None

    def table(self, name: str) -> Table | None:
        return self.tables().tables.get(name)

    # ------------------------------------------------------------ time helpers
    def day_start_utc(self, days_ago: int = 0) -> datetime:
        tz = ZoneInfo(self.s.report_timezone)
        local = datetime.now(tz).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days_ago)
        return local.astimezone(timezone.utc).replace(tzinfo=None)

    # ------------------------------------------------------------ business stats
    def business_summary(self) -> dict[str, Any]:
        users, products = self.table("users"), self.table("products")
        orders, payments = self.table("orders"), self.table("payments")
        carts = self.table("carts")
        today, week = self.day_start_utc(0), self.day_start_utc(6)
        out: dict[str, Any] = {"generated_at": datetime.now(timezone.utc).isoformat(), "resolved": {}}
        with self.engine.connect() as c:
            # users
            if users is not None:
                created = _col(users, CREATED_COLS)
                out["users_total"] = c.scalar(select(func.count()).select_from(users))
                out["users_new_today"] = (
                    c.scalar(select(func.count()).select_from(users).where(created >= today)) if created is not None else None
                )
                out["users_new_7d"] = (
                    c.scalar(select(func.count()).select_from(users).where(created >= week)) if created is not None else None
                )
                act = _col(users, ACTIVE_COLS)
                out["users_active_accounts"] = (
                    c.scalar(select(func.count()).select_from(users).where(act.is_(True))) if act is not None else None
                )
            # products
            if products is not None:
                out["products_total"] = c.scalar(select(func.count()).select_from(products))
                stock = _col(products, STOCK_COLS)
                out["low_stock_products"] = (
                    c.scalar(select(func.count()).select_from(products).where(stock <= self.s.low_stock_threshold))
                    if stock is not None
                    else None
                )
                out["out_of_stock_products"] = (
                    c.scalar(select(func.count()).select_from(products).where(stock <= 0)) if stock is not None else None
                )
                out["resolved"]["products.stock"] = stock.name if stock is not None else None
            # orders
            if orders is not None:
                status, total, created = _col(orders, STATUS_COLS), _col(orders, TOTAL_COLS), _col(orders, CREATED_COLS)
                out["resolved"].update(
                    {
                        "orders.status": getattr(status, "name", None),
                        "orders.total": getattr(total, "name", None),
                        "orders.created": getattr(created, "name", None),
                    }
                )
                out["orders_total"] = c.scalar(select(func.count()).select_from(orders))
                if status is not None:
                    st = _lower_text(status)
                    rows = c.execute(select(st, func.count()).select_from(orders).group_by(st)).all()
                    out["orders_by_status"] = {str(k): int(v) for k, v in rows}
                    out["orders_pending"] = int(sum(out["orders_by_status"].get(k, 0) for k in self.s.pending_statuses))
                if created is not None:
                    out["orders_today"] = c.scalar(select(func.count()).select_from(orders).where(created >= today))
                    if total is not None and status is not None:
                        st = _lower_text(status)
                        ok = ~st.in_(self.s.excluded_order_status_list)
                        out["order_value_today"] = _num(
                            c.scalar(select(func.coalesce(func.sum(total), 0)).where(created >= today, ok))
                        )
            # payments / revenue (only money that actually reached "paid")
            if payments is not None:
                pstatus, pamount, pcreated = _col(payments, STATUS_COLS), _col(payments, PAY_AMOUNT_COLS), _col(payments, CREATED_COLS)
                out["resolved"].update(
                    {
                        "payments.status": getattr(pstatus, "name", None),
                        "payments.amount": getattr(pamount, "name", None),
                    }
                )
                if pstatus is not None:
                    ps = _lower_text(pstatus)
                    rows = c.execute(select(ps, func.count()).select_from(payments).group_by(ps)).all()
                    out["payments_by_status"] = {str(k): int(v) for k, v in rows}
                    if pamount is not None:
                        paid = ps.in_(self.s.paid_statuses)
                        out["revenue_total"] = _num(c.scalar(select(func.coalesce(func.sum(pamount), 0)).where(paid)))
                        if pcreated is not None:
                            out["revenue_today"] = _num(
                                c.scalar(select(func.coalesce(func.sum(pamount), 0)).where(paid, pcreated >= today))
                            )
                            out["revenue_7d"] = _num(
                                c.scalar(select(func.coalesce(func.sum(pamount), 0)).where(paid, pcreated >= week))
                            )
                            fails = ps.in_(["failed", "declined", "error"])
                            out["payments_failed_24h"] = c.scalar(
                                select(func.count()).select_from(payments).where(
                                    fails, pcreated >= datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=24)
                                )
                            )
            if carts is not None:
                out["carts_total"] = c.scalar(select(func.count()).select_from(carts))
        missing = [n for n in ("users", "products", "orders", "payments") if self.table(n) is None]
        out["missing_tables"] = missing
        return out

    def business_summary_cached(self, ttl: int = 15) -> dict[str, Any]:
        now = time.monotonic()
        if self._biz_cache and now - self._biz_cache[0] < ttl:
            return self._biz_cache[1]
        data = self.business_summary()
        self._biz_cache = (now, data)
        return data

    def recent_orders(self, limit: int = 10) -> list[dict[str, Any]]:
        orders = self.table("orders")
        if orders is None:
            return []
        created, status, total = _col(orders, CREATED_COLS), _col(orders, STATUS_COLS), _col(orders, TOTAL_COLS)
        order_no = next((orders.c[n] for n in ("order_number", "number", "reference") if n in orders.c), None)
        cols = [orders.c[next(iter(orders.primary_key.columns)).name]]
        for col in (order_no, status, total, created):
            if col is not None:
                cols.append(col)
        q = select(*cols)
        if created is not None:
            q = q.order_by(created.desc())
        with self.engine.connect() as c:
            return [{k: _jsonable(v) for k, v in row._mapping.items()} for row in c.execute(q.limit(limit))]

    # ------------------------------------------------------------ postgres monitoring
    def connection_summary(self) -> dict[str, Any]:
        if not self.is_postgres:
            self.ping()
            return {"supported": False, "dialect": self.engine.dialect.name}
        with self.engine.connect() as c:
            by_state = {
                (r[0] or "unknown"): int(r[1])
                for r in c.execute(
                    text("SELECT state, count(*) FROM pg_stat_activity WHERE datname = current_database() GROUP BY state")
                )
            }
            max_conn = int(c.scalar(text("SELECT setting::int FROM pg_settings WHERE name='max_connections'")))
            size = int(c.scalar(text("SELECT pg_database_size(current_database())")))
            hit = c.scalar(
                text(
                    "SELECT sum(blks_hit)::float / NULLIF(sum(blks_hit) + sum(blks_read), 0) "
                    "FROM pg_stat_database WHERE datname = current_database()"
                )
            )
        return {
            "supported": True,
            "by_state": by_state,
            "total_connections": sum(by_state.values()),
            "max_connections": max_conn,
            "usage_percent": round(100 * sum(by_state.values()) / max_conn, 1) if max_conn else None,
            "size_bytes": size,
            "cache_hit_ratio": round(float(hit), 4) if hit is not None else None,
        }

    def database_report(self) -> dict[str, Any]:
        summary = self.connection_summary()
        summary["latency_ms"] = self.ping()
        pool = self.engine.pool
        summary["monitor_pool"] = {"size": getattr(pool, "size", lambda: None)(), "checked_out": getattr(pool, "checkedout", lambda: None)()}
        if not summary.get("supported"):
            return summary
        with self.engine.connect() as c:
            xs = c.execute(
                text(
                    "SELECT xact_commit, xact_rollback, deadlocks, temp_files, conflicts "
                    "FROM pg_stat_database WHERE datname = current_database()"
                )
            ).one()
            summary["transactions"] = {
                "commits": xs[0], "rollbacks": xs[1], "deadlocks": xs[2], "temp_files": xs[3], "conflicts": xs[4],
            }
            summary["long_running"] = [
                {
                    "pid": r[0], "state": r[1], "seconds": round(float(r[2]), 1), "user": r[3],
                    "application": r[4], "query": (r[5] or "")[:200],
                }
                for r in c.execute(
                    text(
                        "SELECT pid, state, EXTRACT(EPOCH FROM now() - query_start), usename, application_name, query "
                        "FROM pg_stat_activity WHERE datname = current_database() AND pid <> pg_backend_pid() "
                        "AND state <> 'idle' AND query_start IS NOT NULL AND now() - query_start > interval '1 second' "
                        "ORDER BY query_start LIMIT 20"
                    )
                )
            ]
            summary["idle_in_transaction"] = [
                {"pid": r[0], "seconds": round(float(r[1]), 1), "user": r[2]}
                for r in c.execute(
                    text(
                        "SELECT pid, EXTRACT(EPOCH FROM now() - state_change), usename FROM pg_stat_activity "
                        "WHERE datname = current_database() AND state = 'idle in transaction' ORDER BY state_change LIMIT 20"
                    )
                )
            ]
            summary["blocked"] = [
                {"pid": r[0], "blocked_by": list(r[1]), "query": (r[2] or "")[:200]}
                for r in c.execute(
                    text(
                        "SELECT pid, pg_blocking_pids(pid), query FROM pg_stat_activity "
                        "WHERE datname = current_database() AND cardinality(pg_blocking_pids(pid)) > 0"
                    )
                )
            ]
            summary["largest_tables"] = [
                {"table": r[0], "total_bytes": int(r[1]), "rows_estimate": int(r[2])}
                for r in c.execute(
                    text(
                        "SELECT relname, pg_total_relation_size(relid), n_live_tup FROM pg_stat_user_tables "
                        "ORDER BY pg_total_relation_size(relid) DESC LIMIT 10"
                    )
                )
            ]
            has_pss = c.scalar(text("SELECT 1 FROM pg_extension WHERE extname='pg_stat_statements'"))
            if has_pss:
                summary["slowest_statements"] = [
                    {"query": (r[0] or "")[:200], "calls": int(r[1]), "mean_ms": round(float(r[2]), 2), "total_ms": round(float(r[3]), 1)}
                    for r in c.execute(
                        text(
                            "SELECT query, calls, mean_exec_time, total_exec_time FROM pg_stat_statements "
                            "WHERE dbid = (SELECT oid FROM pg_database WHERE datname = current_database()) "
                            "ORDER BY mean_exec_time DESC LIMIT 10"
                        )
                    )
                ]
            else:
                summary["slowest_statements"] = None
                summary["notes"] = ["pg_stat_statements is not enabled: run `python -m app.infra.doctor --fix` or see INFRA_README.md"]
        return summary

    def terminate_connection(self, pid: int) -> dict[str, Any]:
        """Terminate ONE backend of THIS database. Refuses anything else."""
        if not self.is_postgres:
            return {"terminated": False, "reason": "not a PostgreSQL database"}
        with self.engine.begin() as c:
            row = c.execute(
                text(
                    "SELECT pid, usename FROM pg_stat_activity WHERE pid = :pid AND datname = current_database() "
                    "AND pid <> pg_backend_pid() AND backend_type = 'client backend'"
                ),
                {"pid": pid},
            ).first()
            if not row:
                return {"terminated": False, "reason": "pid not found in this database (or it is the monitor's own connection)"}
            ok = bool(c.scalar(text("SELECT pg_terminate_backend(:pid)"), {"pid": pid}))
        return {"terminated": ok, "pid": pid, "user": row[1]}

    def install_query_timing(self, engine: Engine, observe) -> None:
        """Attach timing listeners to the MAIN app engine (pool + statement latency)."""
        if getattr(engine, "_afriva_timed", False):
            return

        @event.listens_for(engine, "before_cursor_execute")
        def _before(conn, cursor, statement, parameters, context, executemany):  # noqa: ARG001
            conn.info.setdefault("afriva_t", []).append(time.perf_counter())

        @event.listens_for(engine, "after_cursor_execute")
        def _after(conn, cursor, statement, parameters, context, executemany):  # noqa: ARG001
            started = conn.info["afriva_t"].pop()
            took = time.perf_counter() - started
            observe(took)
            if took * 1000 >= self.s.slow_query_ms:
                log.warning(
                    "slow query",
                    extra={"duration_ms": round(took * 1000, 1), "statement": re.sub(r"\s+", " ", statement)[:300]},
                )

        engine._afriva_timed = True  # type: ignore[attr-defined]


def _num(v: Any) -> float | None:
    return float(v) if v is not None else None


def _jsonable(v: Any) -> Any:
    if isinstance(v, datetime):
        return v.isoformat()
    if hasattr(v, "__str__") and v.__class__.__name__ in {"Decimal", "UUID"}:
        return float(v) if v.__class__.__name__ == "Decimal" else str(v)
    return v
