"""Tiny in-process event bus. Phase 8 (notifications) subscribes to these events:

  order.placed, order.status_changed, payment.paid, payment.failed

Handlers run after the DB transaction commits; a failing handler never breaks the request.
"""
import logging
from collections import defaultdict
from typing import Callable

logger = logging.getLogger(__name__)
_subscribers: dict[str, list[Callable]] = defaultdict(list)


def subscribe(event: str, handler: Callable) -> None:
    _subscribers[event].append(handler)


def clear_subscribers() -> None:
    _subscribers.clear()


def emit(event: str, **context) -> None:
    for handler in list(_subscribers.get(event, [])):
        try:
            handler(**context)
        except Exception:  # noqa: BLE001
            logger.exception("event handler failed for %s", event)
