"""Email delivery. SMTP in real deployments; console logging only for local development."""
import logging
import smtplib
import ssl
from dataclasses import dataclass, field
from email.message import EmailMessage as MIMEMessage
from typing import Protocol

from app.core.config import settings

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
        mime = MIMEMessage()
        mime["From"] = settings.EMAIL_FROM
        mime["To"] = message.to
        mime["Subject"] = message.subject
        mime.set_content(message.text)
        mime.add_alternative(message.html, subtype="html")
        if settings.SMTP_USE_SSL:
            server: smtplib.SMTP = smtplib.SMTP_SSL(
                settings.SMTP_HOST, settings.SMTP_PORT, timeout=15, context=ssl.create_default_context())
        else:
            server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15)
        with server:
            if settings.SMTP_STARTTLS and not settings.SMTP_USE_SSL:
                server.starttls(context=ssl.create_default_context())
            if settings.SMTP_USERNAME:
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD or "")
            server.send_message(mime)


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
