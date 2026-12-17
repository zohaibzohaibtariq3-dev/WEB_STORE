"""Audit/diagnose the deployment:  python -m app.infra.doctor [--fix] [--smtp]

Run this first on the real server/DB: it reads your LIVE schema, shows which business
metrics could be resolved from your tables, and checks every service the stack needs.
Prints variable NAMES only, never secret values. Exit code 1 if a required check fails.
"""
from __future__ import annotations

import argparse
import os
import shutil
import smtplib
import sys

from sqlalchemy import text

from app.infra import db as dbmod
from app.infra.db import Database
from app.infra.redis_client import RedisProvider
from app.infra.settings import get_settings

OK, WARN, FAIL = "OK  ", "WARN", "FAIL"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fix", action="store_true", help="enable pg_stat_statements if permitted")
    ap.add_argument("--smtp", action="store_true", help="test the SMTP login (sends no mail)")
    args = ap.parse_args(argv)
    s = get_settings()
    failed = False

    def line(level: str, msg: str) -> None:
        nonlocal failed
        failed = failed or level == FAIL
        print(f"[{level}] {msg}")

    for name, val in (("DATABASE_URL", s.database_url), ("SECRET_KEY", s.secret_key.get_secret_value()),
                      ("INFRA_ADMIN_API_KEY", s.infra_admin_api_key.get_secret_value())):
        line(OK if val else (WARN if name == "INFRA_ADMIN_API_KEY" else FAIL), f"{name} {'is set' if val else 'is NOT set'}")
    if s.secret_key.get_secret_value() and len(s.secret_key.get_secret_value()) < 32:
        line(WARN, "SECRET_KEY is shorter than 32 characters")

    db = Database(s)
    try:
        line(OK, f"database reachable ({db.ping()} ms, dialect={db.engine.dialect.name})")
        md = db.tables()
        line(OK, f"{len(md.tables)} tables reflected")
        for t in ("users", "products", "orders", "payments", "carts"):
            tb = db.table(t)
            line(OK if tb is not None else WARN, f"table '{t}' {'found' if tb is not None else 'missing - related stats will be null'}")
        orders, payments, products = db.table("orders"), db.table("payments"), db.table("products")
        for label, tb, cands in (
            ("orders.status", orders, dbmod.STATUS_COLS), ("orders.total", orders, dbmod.TOTAL_COLS),
            ("orders.created_at", orders, dbmod.CREATED_COLS), ("payments.status", payments, dbmod.STATUS_COLS),
            ("payments.amount", payments, dbmod.PAY_AMOUNT_COLS), ("products.stock", products, dbmod.STOCK_COLS),
        ):
            col = dbmod._col(tb, cands)
            if tb is not None:
                line(OK if col is not None else WARN, f"{label} -> {col.name if col is not None else 'NOT RESOLVED (edit candidate lists in app/infra/db.py)'}")
        if db.is_postgres:
            with db.engine.connect() as c:
                has = c.scalar(text("SELECT 1 FROM pg_extension WHERE extname='pg_stat_statements'"))
            if has:
                line(OK, "pg_stat_statements enabled")
            elif args.fix:
                try:
                    with db.engine.begin() as c:
                        c.execute(text("CREATE EXTENSION IF NOT EXISTS pg_stat_statements"))
                    line(OK, "pg_stat_statements created (needs shared_preload_libraries, set in docker-compose)")
                except Exception as exc:
                    line(WARN, f"could not enable pg_stat_statements: {type(exc).__name__}")
            else:
                line(WARN, "pg_stat_statements not enabled (re-run with --fix)")
    except Exception as exc:
        line(FAIL, f"database check failed: {type(exc).__name__}: {str(exc)[:150]}")

    try:
        RedisProvider(s).sync.ping()
        line(OK, "redis reachable")
    except Exception as exc:
        line(FAIL, f"redis unreachable: {type(exc).__name__}")

    for binary in ("pg_dump", "pg_restore"):
        line(OK if shutil.which(binary) else FAIL, f"{binary} {'available' if shutil.which(binary) else 'missing (backups will fail)'}")
    try:
        os.makedirs(s.backup_dir, exist_ok=True)
        probe = os.path.join(s.backup_dir, ".write_test")
        open(probe, "w").close()
        os.remove(probe)
        line(OK, f"backup dir writable: {s.backup_dir}")
    except OSError as exc:
        line(FAIL, f"backup dir not writable: {s.backup_dir} ({exc.__class__.__name__})")
    line(OK if os.path.isdir(s.uploads_dir) else WARN, f"uploads dir {'found' if os.path.isdir(s.uploads_dir) else 'not found'}: {s.uploads_dir}")

    if args.smtp:
        try:
            srv = smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, timeout=15) if s.smtp_use_ssl else smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=15)
            srv.ehlo()
            if not s.smtp_use_ssl and srv.has_extn("starttls"):
                srv.starttls()
                srv.ehlo()
            if s.smtp_username:
                srv.login(s.smtp_username, s.smtp_password.get_secret_value())
            srv.quit()
            line(OK, "SMTP login succeeded")
        except Exception as exc:
            line(FAIL, f"SMTP failed: {type(exc).__name__}")
    print("\nRESULT:", "PROBLEMS FOUND" if failed else "all required checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
