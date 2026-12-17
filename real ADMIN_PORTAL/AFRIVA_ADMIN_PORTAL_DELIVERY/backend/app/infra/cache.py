"""Small Redis cache for hot, read-mostly endpoints (homepage, categories, product lists).

    from app.infra.cache import cached, invalidate

    @cached("homepage", ttl=60)
    def build_homepage(db): ...          # JSON-serialisable return value

    invalidate("homepage")               # call after an admin edits homepage content

Keys include the function arguments that are plain JSON types; non-serialisable args (like a DB
session) are ignored, so pass everything that changes the result as simple arguments.
Fails open: if Redis is down the function simply runs.
"""
from __future__ import annotations

import functools
import hashlib
import json
import logging
from typing import Any, Callable

from app.infra.redis_client import RedisProvider
from app.infra.settings import get_settings

log = logging.getLogger("afriva.infra.cache")
_provider: RedisProvider | None = None
PREFIX = "afriva:cache:"


def _redis() -> RedisProvider:
    global _provider
    if _provider is None:
        _provider = RedisProvider(get_settings())
    return _provider


def use_provider(provider: RedisProvider | None) -> None:  # tests / custom wiring
    global _provider
    _provider = provider


def _key(namespace: str, args: tuple, kwargs: dict) -> str:
    simple = [a for a in args if isinstance(a, (str, int, float, bool, type(None)))]
    simple_kw = {k: v for k, v in sorted(kwargs.items()) if isinstance(v, (str, int, float, bool, type(None)))}
    digest = hashlib.sha1(json.dumps([simple, simple_kw], sort_keys=True, default=str).encode()).hexdigest()[:16]
    return f"{PREFIX}{namespace}:{digest}"


def cached(namespace: str, ttl: int = 60) -> Callable:
    def deco(fn: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            key = _key(namespace, args, kwargs)
            try:
                hit = _redis().sync.get(key)
                if hit is not None:
                    return json.loads(hit)
            except Exception as exc:
                log.warning("cache read failed: %s", exc)
            value = fn(*args, **kwargs)
            try:
                _redis().sync.set(key, json.dumps(value, default=str), ex=ttl)
            except Exception as exc:
                log.warning("cache write failed: %s", exc)
            return value

        return wrapper

    return deco


def invalidate(namespace: str) -> int:
    r = _redis().sync
    n = 0
    for key in r.scan_iter(f"{PREFIX}{namespace}:*"):
        n += r.delete(key)
    return n
