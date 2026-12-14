"""Lazy Redis clients (async for request path, sync for collectors/tasks)."""
from __future__ import annotations

import redis
import redis.asyncio as aredis

from app.infra.settings import InfraSettings


class RedisProvider:
    """Holds one async and one sync client. Both can be injected for tests."""

    def __init__(self, settings: InfraSettings, async_client=None, sync_client=None):
        self._settings = settings
        self._async = async_client
        self._sync = sync_client

    @property
    def aio(self) -> aredis.Redis:
        if self._async is None:
            self._async = aredis.from_url(
                self._settings.redis_url,
                decode_responses=True,
                socket_timeout=0.5,
                socket_connect_timeout=0.5,
                health_check_interval=30,
            )
        return self._async

    @property
    def sync(self) -> redis.Redis:
        if self._sync is None:
            self._sync = redis.from_url(
                self._settings.redis_url,
                decode_responses=True,
                socket_timeout=1.5,
                socket_connect_timeout=1.5,
                health_check_interval=30,
            )
        return self._sync
