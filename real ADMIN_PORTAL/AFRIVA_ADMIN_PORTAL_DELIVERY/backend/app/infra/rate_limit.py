"""Redis fixed-window rate limiter (per client IP, shared across workers/replicas).

Sensitive auth routes get tight limits; everything under /api/ gets a generous default.
Fails OPEN if Redis is unreachable (logged + counted) so an outage never blocks the shop.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from app.infra.tracking import P


@dataclass(frozen=True)
class Rule:
    name: str
    pattern: re.Pattern[str]
    limit: int
    window: int
    methods: tuple[str, ...] = ("POST",)


DEFAULT_RULES: list[dict[str, Any]] = [
    {"name": "login", "pattern": r"/auth/login", "limit": 10, "window": 60},
    {"name": "register", "pattern": r"/auth/register", "limit": 10, "window": 3600},
    {"name": "otp", "pattern": r"/auth/(verify|resend|otp)", "limit": 6, "window": 600},
    {"name": "password-reset", "pattern": r"/auth/(forgot|reset)", "limit": 5, "window": 900},
    {"name": "refresh", "pattern": r"/auth/refresh", "limit": 30, "window": 60},
    {"name": "newsletter", "pattern": r"/newsletter", "limit": 5, "window": 600},
]


def build_rules(overrides: list[dict[str, Any]] | None) -> list[Rule]:
    rules = []
    for d in overrides or DEFAULT_RULES:
        rules.append(
            Rule(
                name=d["name"],
                pattern=re.compile(d["pattern"]),
                limit=int(d["limit"]),
                window=int(d["window"]),
                methods=tuple(m.upper() for m in d.get("methods", ["POST"])),
            )
        )
    return rules


def parse_default(value: str) -> tuple[int, int]:
    limit, _, window = value.partition("/")
    return int(limit), int(window or 60)


@dataclass
class Decision:
    allowed: bool
    limit: int
    remaining: int
    reset_in: int
    rule: str


class RateLimiter:
    def __init__(self, rules: list[Rule], default: tuple[int, int]):
        self.rules = rules
        self.default = default

    def match(self, method: str, path: str) -> tuple[str, int, int] | None:
        for rule in self.rules:
            if method in rule.methods and rule.pattern.search(path):
                return rule.name, rule.limit, rule.window
        if path.startswith("/api/"):
            return "default", self.default[0], self.default[1]
        return None

    async def check(self, r, method: str, path: str, client_key: str) -> Decision | None:
        matched = self.match(method, path)
        if not matched:
            return None
        name, limit, window = matched
        key = f"{P}rl:{name}:{client_key}"
        pipe = r.pipeline(transaction=True)
        pipe.set(key, 0, ex=window, nx=True)
        pipe.incr(key)
        pipe.ttl(key)
        _, count, ttl = await pipe.execute()
        if ttl is None or ttl < 0:  # key lost its expiry (should not happen) -> repair
            await r.expire(key, window)
            ttl = window
        allowed = count <= limit
        if not allowed:
            blocked = f"{P}rl:blocked:{name}"
            p2 = r.pipeline(transaction=False)
            p2.hincrby(blocked, _today_field(), 1)
            p2.expire(blocked, 8 * 86400)
            await p2.execute()
        return Decision(allowed, limit, max(0, limit - count), int(ttl), name)


def _today_field() -> str:
    from app.infra.tracking import utcnow

    return utcnow().strftime("%Y%m%d")
