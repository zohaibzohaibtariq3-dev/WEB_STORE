"""Live server metrics via psutil (CPU, RAM, disk, network)."""
from __future__ import annotations

import os
import time
from typing import Any

import psutil

psutil.cpu_percent(interval=None)  # prime the counter so later calls are meaningful
_PROC = psutil.Process(os.getpid())


def _disk(path: str) -> dict[str, Any] | None:
    try:
        u = psutil.disk_usage(path)
    except OSError:
        return None
    return {"path": path, "total": u.total, "used": u.used, "free": u.free, "percent": u.percent}


def snapshot(extra_path: str | None = None) -> dict[str, Any]:
    vm, sw, net = psutil.virtual_memory(), psutil.swap_memory(), psutil.net_io_counters()
    disks = [d for d in (_disk("/"), _disk(extra_path) if extra_path and extra_path != "/" else None) if d]
    getloadavg = getattr(os, "getloadavg", None)
    try:
        load = [round(x, 2) for x in getloadavg()] if getloadavg else None
    except OSError:
        load = None
    return {
        "cpu": {
            "percent": psutil.cpu_percent(interval=None),
            "per_core": psutil.cpu_percent(interval=None, percpu=True),
            "cores_logical": psutil.cpu_count(logical=True),
            "cores_physical": psutil.cpu_count(logical=False),
            "load_avg": load,
        },
        "memory": {
            "total": vm.total,
            "used": vm.total - vm.available,
            "available": vm.available,
            "percent": vm.percent,
            "swap_total": sw.total,
            "swap_used": sw.used,
            "swap_percent": sw.percent,
        },
        "disks": disks,
        "network": {
            "bytes_sent": net.bytes_sent,
            "bytes_recv": net.bytes_recv,
            "packets_sent": net.packets_sent,
            "packets_recv": net.packets_recv,
            "errin": net.errin,
            "errout": net.errout,
            "dropin": net.dropin,
            "dropout": net.dropout,
        },
        "uptime_seconds": int(time.time() - psutil.boot_time()),
        "process": {"pid": os.getpid(), "rss": _PROC.memory_info().rss, "threads": _PROC.num_threads()},
    }


def net_rates(r, prefix: str = "afriva:") -> dict[str, float | None]:
    """Bandwidth in bytes/second computed from the delta between two samples kept in Redis."""
    now, net = time.time(), psutil.net_io_counters()
    key = f"{prefix}net:last"
    prev = r.hgetall(key)
    r.hset(key, mapping={"ts": now, "sent": net.bytes_sent, "recv": net.bytes_recv})
    r.expire(key, 3600)
    if not prev:
        return {"sent_per_sec": None, "recv_per_sec": None, "interval_seconds": None}
    dt = now - float(prev["ts"])
    if dt < 0.5 or net.bytes_sent < int(prev["sent"]) or net.bytes_recv < int(prev["recv"]):
        return {"sent_per_sec": None, "recv_per_sec": None, "interval_seconds": round(dt, 2)}
    return {
        "sent_per_sec": round((net.bytes_sent - int(prev["sent"])) / dt, 1),
        "recv_per_sec": round((net.bytes_recv - int(prev["recv"])) / dt, 1),
        "interval_seconds": round(dt, 2),
    }


def top_processes(n: int = 5) -> list[dict[str, Any]]:
    rows = []
    for p in psutil.process_iter(["pid", "name", "memory_info", "cpu_percent"]):
        try:
            rows.append({"pid": p.info["pid"], "name": p.info["name"], "rss": p.info["memory_info"].rss})
        except (psutil.NoSuchProcess, psutil.AccessDenied, AttributeError):
            continue
    return sorted(rows, key=lambda x: x["rss"], reverse=True)[:n]
