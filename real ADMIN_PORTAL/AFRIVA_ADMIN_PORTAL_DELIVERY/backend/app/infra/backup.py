"""Verified PostgreSQL and file backups with retention.

* Database: ``pg_dump --format=custom`` (password passed via PGPASSWORD, never on the command line),
  then verified with ``pg_restore --list`` and a SHA-256 sidecar file.
* Files: tar.gz of the uploads directory, verified by reading the archive back.
* Retention: delete files older than BACKUP_RETENTION_DAYS but always keep the newest BACKUP_KEEP_MIN.
Only backups that pass verification are reported as successful.
"""
from __future__ import annotations

import hashlib
import logging
import os
import subprocess
import tarfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from app.infra.settings import InfraSettings
from app.infra.tracking import P

log = logging.getLogger("afriva.infra.backup")


class BackupError(RuntimeError):
    pass


def _stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _pg_env_args(database_url: str) -> tuple[dict[str, str], list[str]]:
    u = urlparse(database_url.replace("+psycopg2", "").replace("+asyncpg", "").replace("+psycopg", ""))
    if u.scheme not in ("postgresql", "postgres"):
        raise BackupError("database backups need a PostgreSQL DATABASE_URL")
    env = {**os.environ, "PGPASSWORD": unquote(u.password or "")}
    args = ["-h", u.hostname or "localhost", "-p", str(u.port or 5432), "-U", unquote(u.username or "postgres"), "-d", (u.path or "/").lstrip("/")]
    return env, args


def backup_database(s: InfraSettings) -> dict[str, Any]:
    out_dir = Path(s.backup_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"db_{_stamp()}.dump"
    env, args = _pg_env_args(s.database_url)
    started = time.monotonic()
    proc = subprocess.run(
        ["pg_dump", "--format=custom", "--no-owner", "--no-privileges", "--file", str(target), *args],
        env=env, capture_output=True, text=True, timeout=3600,
    )
    if proc.returncode != 0:
        target.unlink(missing_ok=True)
        raise BackupError(f"pg_dump failed: {proc.stderr.strip()[:500]}")
    check = subprocess.run(["pg_restore", "--list", str(target)], capture_output=True, text=True, timeout=300)
    if check.returncode != 0 or not check.stdout.strip():
        target.unlink(missing_ok=True)
        raise BackupError(f"backup verification failed: {check.stderr.strip()[:300]}")
    digest = _sha256(target)
    Path(f"{target}.sha256").write_text(f"{digest}  {target.name}\n")
    removed = prune(out_dir, "db_*.dump", s.backup_retention_days, s.backup_keep_min)
    return {
        "kind": "database", "file": target.name, "bytes": target.stat().st_size, "sha256": digest,
        "seconds": round(time.monotonic() - started, 1), "pruned": removed,
    }


def backup_files(s: InfraSettings) -> dict[str, Any]:
    src = Path(s.uploads_dir)
    if not src.is_dir():
        raise BackupError(f"uploads directory not found: {src}")
    out_dir = Path(s.backup_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"files_{_stamp()}.tar.gz"
    started = time.monotonic()
    with tarfile.open(target, "w:gz") as tar:
        tar.add(src, arcname=src.name)
    try:
        with tarfile.open(target, "r:gz") as tar:
            members = len(tar.getnames())
    except (tarfile.TarError, OSError) as exc:
        target.unlink(missing_ok=True)
        raise BackupError(f"archive verification failed: {exc}") from exc
    digest = _sha256(target)
    Path(f"{target}.sha256").write_text(f"{digest}  {target.name}\n")
    removed = prune(out_dir, "files_*.tar.gz", s.backup_retention_days, s.backup_keep_min)
    return {
        "kind": "files", "file": target.name, "bytes": target.stat().st_size, "sha256": digest,
        "entries": members, "seconds": round(time.monotonic() - started, 1), "pruned": removed,
    }


def prune(directory: Path, pattern: str, retention_days: int, keep_min: int) -> list[str]:
    files = sorted(directory.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
    cutoff = time.time() - retention_days * 86400
    removed = []
    for f in files[keep_min:]:
        if f.stat().st_mtime < cutoff:
            f.unlink(missing_ok=True)
            Path(f"{f}.sha256").unlink(missing_ok=True)
            removed.append(f.name)
    return removed


def list_backups(s: InfraSettings) -> list[dict[str, Any]]:
    d = Path(s.backup_dir)
    if not d.is_dir():
        return []
    rows = []
    for f in sorted(d.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        if f.suffix == ".sha256" or not f.is_file():
            continue
        st = f.stat()
        rows.append({"file": f.name, "bytes": st.st_size, "modified": datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat()})
    return rows


def record_result(r, result: dict[str, Any] | None, error: str | None, kind: str) -> None:
    """Persist outcome in Redis so the dashboard, metrics and alerts all read the same truth."""
    now = time.time()
    entry = {"kind": kind, "ts": now, "ok": error is None, "error": error, **(result or {})}
    import json

    pipe = r.pipeline()
    pipe.lpush(f"{P}backup:history", json.dumps(entry))
    pipe.ltrim(f"{P}backup:history", 0, 49)
    if error is None:
        pipe.hset(f"{P}backup:last_ok", mapping={f"{kind}_ts": now, f"{kind}_file": result["file"], f"{kind}_bytes": result["bytes"]})
    pipe.execute()
