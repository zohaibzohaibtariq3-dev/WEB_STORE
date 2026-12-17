"""Email delivery. SMTP in real deployments; console logging only for local development."""
import logging
from dataclasses import dataclass, field
from typing import Protocol

from app.core.config import settings
from app.emails.smtp_service import send_smtp_email_or_raise

logger = logging.getLogger("app.email")


@dataclass
class Email:
    to: str
    subject: str
    text: str
    html: str


class EmailSender(Protocol):
    def send(self, message: Email) -> None: ...


class SMTPSender:
    def send(self, message: Email) -> None:
        send_smtp_email_or_raise(
            to_email=message.to,
            subject=message.subject,
            text_body=message.text,
            html_body=message.html,
        )


class ConsoleSender:
    """Development fallback when SMTP_HOST is not set. Does NOT deliver anything."""
    def send(self, message: Email) -> None:
        logger.warning("EMAIL NOT DELIVERED (SMTP_HOST unset) to=%s subject=%r\n%s",
                       message.to, message.subject, message.text)


@dataclass
class MemorySender:
    """Collects emails in memory (used by tests)."""
    sent: list[Email] = field(default_factory=list)

    def send(self, message: Email) -> None:
        self.sent.append(message)


def get_sender() -> EmailSender:
    return SMTPSender() if settings.SMTP_HOST else ConsoleSender()


def send_email(message: Email) -> None:
    """Called from background tasks; failures are logged, never raised to the client."""
    try:
        get_sender().send(message)
    except Exception:
        logger.exception("Failed to send email to %s (%s)", message.to, message.subject)
