"""Simple sliding-window rate limiter.

State is in-process memory: correct for a single worker. For multiple workers/instances swap
`InMemoryRateLimiter` for a Redis-backed implementation with the same `hit()` interface.
"""
import math
import threading
import time
from collections import deque

from fastapi import Request

from app.core.config import settings
from app.utils.exceptions import RateLimitError


class InMemoryRateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def hit(self, key: str, limit: int, window_seconds: int) -> None:
        now = time.monotonic()
        with self._lock:
            q = self._hits.setdefault(key, deque())
            while q and q[0] <= now - window_seconds:
                q.popleft()
            if len(q) >= limit:
                raise RateLimitError(
                    "Too many requests. Please try again later.",
                    retry_after=math.ceil(window_seconds - (now - q[0])))
            q.append(now)
            if len(self._hits) > 10_000:  # opportunistic cleanup
                for k in [k for k, v in self._hits.items() if not v or v[-1] <= now - window_seconds]:
                    self._hits.pop(k, None)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = InMemoryRateLimiter()


def client_ip(request: Request) -> str:
    if settings.TRUST_PROXY_HEADERS:
        fwd = request.headers.get("x-forwarded-for")
        if fwd:
            return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def check_rate_limit(key: str, limit: int, window_seconds: int) -> None:
    """Use from services for per-identity limits (e.g. per email)."""
    if settings.RATE_LIMIT_ENABLED:
        limiter.hit(key, limit, window_seconds)


def rate_limit(name: str, limit: int, window_seconds: int):
    """Dependency factory: per-IP limit for one endpoint."""
    def dependency(request: Request) -> None:
        check_rate_limit(f"{name}:ip:{client_ip(request)}", limit, window_seconds)
    return dependency
