"""Call these from your existing auth code instead of sending SMTP inline.

    from app.infra.notifications import queue_otp_email, queue_password_reset_email

If the queue (Redis) is unreachable the email is sent from a background thread so a user is
never left waiting for a code just because the broker is down.
"""
from __future__ import annotations

import logging
import threading

from app.infra import emailer

log = logging.getLogger("afriva.infra.notify")


def _fallback(fn, *args) -> None:
    def run():
        try:
            fn(*args)
        except Exception as exc:
            log.error("direct email send failed: %s", exc)

    threading.Thread(target=run, daemon=True).start()


def queue_otp_email(to: str, code: str, minutes: int = 10, purpose: str = "verify your email") -> str:
    """Returns 'queued' or 'direct'."""
    try:
        from app.infra.tasks.email_tasks import send_otp_email_task

        send_otp_email_task.apply_async((to, code, minutes, purpose), expires=minutes * 60)
        return "queued"
    except Exception as exc:
        log.warning("queue unavailable, sending directly: %s", exc)
        subject, html_body, text_body = emailer.render_otp(code, minutes, purpose)
        _fallback(emailer.send_email, to, subject, html_body, text_body)
        return "direct"


def queue_password_reset_email(to: str, reset_url: str, minutes: int = 30) -> str:
    try:
        from app.infra.tasks.email_tasks import send_password_reset_email_task

        send_password_reset_email_task.apply_async((to, reset_url, minutes), expires=minutes * 60)
        return "queued"
    except Exception as exc:
        log.warning("queue unavailable, sending directly: %s", exc)
        subject, html_body, text_body = emailer.render_password_reset(reset_url, minutes)
        _fallback(emailer.send_email, to, subject, html_body, text_body)
        return "direct"
