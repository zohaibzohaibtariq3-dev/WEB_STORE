"""Pure-ASGI middleware: request id, rate limiting, metrics, visitor tracking, error capture.

Written as raw ASGI (not BaseHTTPMiddleware) so streaming responses and background tasks
keep working and the overhead stays at one pipelined Redis round-trip per request.
"""
from __future__ import annotations

import json
import logging
import time
import traceback
import uuid
from typing import Any

import jwt

from app.infra import metrics, tracking
from app.infra.rate_limit import Decision, RateLimiter
from app.infra.redis_client import RedisProvider
from app.infra.settings import InfraSettings
from app.middleware.rate_limit import InMemoryRateLimiter
from app.utils.exceptions import RateLimitError

log = logging.getLogger("afriva.infra")
access_log = logging.getLogger("afriva.access")
_last_warn = 0.0
_REDIS_RETRY_SECONDS = 5.0


def _warn_throttled(msg: str, exc: Exception) -> None:
    global _last_warn
    now = time.monotonic()
    if now - _last_warn > 60:
        _last_warn = now
        log.warning("%s: %s", msg, exc)


class InfraMiddleware:
    def __init__(self, app, settings: InfraSettings, redis: RedisProvider, limiter: RateLimiter, extra_excluded: tuple[str, ...] = ()):
        self.app, self.s, self.redis, self.limiter = app, settings, redis, limiter
        self._excluded = settings.excluded_prefixes + tuple(extra_excluded)
        self._secret = settings.secret_key.get_secret_value()
        self._fallback_limiter = InMemoryRateLimiter()
        self._redis_cooldown_until = 0.0

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _headers(scope) -> dict[str, str]:
        return {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", [])}

    def _client_ip(self, scope, headers: dict[str, str]) -> str:
        if self.s.trust_proxy:
            real = headers.get("x-real-ip")
            if real:
                return real.strip()
            fwd = headers.get("x-forwarded-for")
            if fwd:
                return fwd.split(",")[0].strip()
        client = scope.get("client")
        return client[0] if client else "unknown"

    def _user_id(self, headers: dict[str, str]) -> str | None:
        auth = headers.get("authorization", "")
        if not auth.lower().startswith("bearer ") or not self._secret:
            return None
        try:
            claims = jwt.decode(
                auth[7:].strip(), self._secret, algorithms=[self.s.jwt_algorithm], options={"verify_aud": False}
            )
        except jwt.PyJWTError:
            return None
        sub = claims.get("sub")
        return str(sub) if sub is not None else None

    # ------------------------------------------------------------------ ASGI
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path, method = scope["path"], scope["method"]
        headers = self._headers(scope)
        request_id = (headers.get("x-request-id") or uuid.uuid4().hex)[:64]
        ip = self._client_ip(scope, headers)
        ua = headers.get("user-agent", "")
        tracked = not path.startswith(self._excluded)
        ip_key = tracking.visitor_hash(self._secret, ip, "")

        # ---- rate limit (before any application work) ---------------------------
        if self.s.rate_limit_enabled and method != "OPTIONS":
            try:
                if time.monotonic() < self._redis_cooldown_until:
                    raise ConnectionError("Redis is in the temporary cooldown window")
                decision = await self.limiter.check(self.redis.aio, method, path, ip_key)
            except Exception as exc:
                decision = None
                self._redis_cooldown_until = time.monotonic() + _REDIS_RETRY_SECONDS
                _warn_throttled("Redis rate limiter unavailable; using in-process fallback", exc)
                matched = self.limiter.match(method, path)
                if matched:
                    name, limit, window = matched
                    try:
                        self._fallback_limiter.hit(f"{name}:{ip_key}", limit, window)
                    except RateLimitError as limit_exc:
                        retry_after = int((limit_exc.headers or {}).get("Retry-After", "1"))
                        decision = Decision(False, limit, 0, retry_after, name)
            if decision is not None and not decision.allowed:
                metrics.RATE_LIMITED.labels(rule=decision.rule).inc()
                body = json.dumps(
                    {"detail": "Too many requests. Please slow down and try again shortly.", "retry_after": decision.reset_in}
                ).encode()
                await send(
                    {
                        "type": "http.response.start",
                        "status": 429,
                        "headers": [
                            (b"content-type", b"application/json"),
                            (b"content-length", str(len(body)).encode()),
                            (b"retry-after", str(decision.reset_in).encode()),
                            (b"x-ratelimit-limit", str(decision.limit).encode()),
                            (b"x-ratelimit-remaining", b"0"),
                            (b"x-request-id", request_id.encode()),
                        ],
                    }
                )
                await send({"type": "http.response.body", "body": body})
                access_log.info(
                    "rate limited",
                    extra={"request_id": request_id, "method": method, "path": path, "status": 429, "rule": decision.rule},
                )
                return

        # ---- instrumented call ----------------------------------------------------
        state: dict[str, Any] = {"status": 500, "bytes_out": 0, "bytes_in": 0}
        exc_info: BaseException | None = None
        started = time.perf_counter()
        metrics.HTTP_IN_PROGRESS.inc()

        async def recv_wrapper():
            message = await receive()
            if message["type"] == "http.request":
                state["bytes_in"] += len(message.get("body", b""))
            return message

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                state["status"] = message["status"]
                message.setdefault("headers", [])
                message["headers"] = list(message["headers"]) + [(b"x-request-id", request_id.encode())]
            elif message["type"] == "http.response.body":
                state["bytes_out"] += len(message.get("body", b""))
            await send(message)

        try:
            await self.app(scope, recv_wrapper, send_wrapper)
        except BaseException as exc:  # noqa: BLE001 - recorded then re-raised untouched
            exc_info = exc
            state["status"] = 500
            raise
        finally:
            metrics.HTTP_IN_PROGRESS.dec()
            duration = time.perf_counter() - started
            route_obj = scope.get("route")
            route = getattr(route_obj, "path", None) or ("unmatched" if state["status"] == 404 else path)
            await self._record(
                scope, headers, request_id, ip, ua, method, path, route, state, duration, exc_info, tracked
            )

    async def _record(self, scope, headers, request_id, ip, ua, method, path, route, state, duration, exc, tracked):
        status, ms = state["status"], duration * 1000
        if tracked:
            metrics.HTTP_REQUESTS.labels(method=method, route=route, status=str(status)).inc()
            metrics.HTTP_DURATION.labels(method=method, route=route).observe(duration)
            metrics.HTTP_BYTES_IN.labels(route=route).inc(state["bytes_in"])
            metrics.HTTP_BYTES_OUT.labels(route=route).inc(state["bytes_out"])
        user_id = self._user_id(headers) if tracked else None
        if exc is not None:
            metrics.EXCEPTIONS.labels(route=route, exception=type(exc).__name__).inc()
        access_log.info(
            "request",
            extra={
                "request_id": request_id, "method": method, "path": path, "route": route, "status": status,
                "duration_ms": round(ms, 1), "bytes_out": state["bytes_out"], "user_id": user_id,
                "client": tracking.visitor_hash(self._secret, ip, ""),
            },
        )
        if exc is not None:
            log.error("unhandled exception", exc_info=exc, extra={"request_id": request_id, "route": route})
        if not tracked:
            return
        if time.monotonic() < self._redis_cooldown_until:
            return
        now = tracking.utcnow()
        device = tracking.classify_device(ua)
        visitor = tracking.visitor_hash(self._secret, ip, ua, (headers.get("x-visitor-id") or "")[:64] or None)
        try:
            r = self.redis.aio
            await tracking.record_request(
                r, now=now, route=route, status=status, duration_ms=ms, bytes_in=state["bytes_in"],
                bytes_out=state["bytes_out"], visitor=visitor, device=device, user_id=user_id,
                active_window=self.s.visitor_active_window_seconds, count_visitor=device != "bot",
            )
            event = {"ts": now.isoformat(), "request_id": request_id, "method": method, "path": path, "route": route, "status": status}
            if status >= 500:
                event.update(
                    exception=type(exc).__name__ if exc else None,
                    message=(str(exc)[:300] if exc else None),
                    traceback="".join(traceback.format_exception(exc))[-4000:] if exc else None,
                    user_id=user_id,
                )
                await tracking.push_event(r, "errors", event, 500)
                await tracking.count_error_type(r, now.strftime("%Y%m%d"), type(exc).__name__ if exc else f"HTTP {status}")
            elif ms >= self.s.slow_request_ms:
                event["duration_ms"] = round(ms, 1)
                await tracking.push_event(r, "slow", event, 200)
        except Exception as e:  # tracking must never break a request
            self._redis_cooldown_until = time.monotonic() + _REDIS_RETRY_SECONDS
            _warn_throttled("Redis tracking unavailable; temporarily skipping tracking", e)
