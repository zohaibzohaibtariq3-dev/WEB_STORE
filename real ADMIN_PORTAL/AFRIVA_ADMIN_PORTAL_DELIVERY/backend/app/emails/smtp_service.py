"""Gmail / standard SMTP email service with STARTTLS, HTML + plain-text fallback, and safe error handling."""
import logging
import smtplib
import socket
import ssl
from dataclasses import dataclass
from email.message import EmailMessage

from app.core.config import settings

logger = logging.getLogger("app.email")


class SMTPConfigurationError(RuntimeError):
    """Raised when required SMTP settings are missing or invalid."""


class SMTPDeliveryError(RuntimeError):
    """Raised when an email fails to deliver via SMTP."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class EmailDeliveryResult:
    success: bool
    message: str
    error_code: str | None = None


def _clean_app_password(password: str | None) -> str:
    return (password or "").replace(" ", "").strip()


def validate_smtp_config() -> None:
    """Ensure required SMTP settings are present and coherent before connecting."""
    if not settings.SMTP_HOST:
        raise SMTPConfigurationError("SMTP_HOST is not configured.")
    if not isinstance(settings.SMTP_PORT, int) or not (1 <= settings.SMTP_PORT <= 65535):
        raise SMTPConfigurationError("SMTP_PORT must be a valid TCP port (1-65535).")
    if settings.SMTP_USE_SSL and settings.SMTP_STARTTLS:
        raise SMTPConfigurationError("SMTP_USE_SSL and SMTP_STARTTLS cannot both be enabled.")
    if not settings.EMAIL_FROM or "@" not in settings.EMAIL_FROM:
        raise SMTPConfigurationError("EMAIL_FROM must be a valid email address.")
    if settings.SMTP_USERNAME and not _clean_app_password(settings.SMTP_PASSWORD):
        raise SMTPConfigurationError("SMTP_PASSWORD is required when SMTP_USERNAME is set.")


def build_mime_message(
    to_email: str,
    subject: str,
    text_body: str,
    html_body: str | None = None,
) -> EmailMessage:
    message = EmailMessage()
    message["From"] = settings.EMAIL_FROM
    message["To"] = to_email
    message["Subject"] = subject
    message.set_content(text_body)
    if html_body:
        message.add_alternative(html_body, subtype="html")
    return message


def send_smtp_email_or_raise(
    to_email: str,
    subject: str,
    text_body: str,
    html_body: str | None = None,
) -> None:
    """Connect to SMTP using STARTTLS/SSL, authenticate, send, and close the connection."""
    validate_smtp_config()
    mime = build_mime_message(to_email, subject, text_body, html_body)
    timeout = settings.SMTP_TIMEOUT_SECONDS
    tls_context = ssl.create_default_context()

    try:
        if settings.SMTP_USE_SSL:
            server: smtplib.SMTP = smtplib.SMTP_SSL(
                settings.SMTP_HOST,
                settings.SMTP_PORT,
                timeout=timeout,
                context=tls_context,
            )
        else:
            server = smtplib.SMTP(
                settings.SMTP_HOST,
                settings.SMTP_PORT,
                timeout=timeout,
            )

        with server:
            server.ehlo()
            if settings.SMTP_STARTTLS and not settings.SMTP_USE_SSL:
                server.starttls(context=tls_context)
                server.ehlo()
            if settings.SMTP_USERNAME:
                server.login(settings.SMTP_USERNAME, _clean_app_password(settings.SMTP_PASSWORD))
            server.send_message(mime)
    except smtplib.SMTPAuthenticationError as exc:
        logger.error("SMTP authentication failed for host=%s port=%s", settings.SMTP_HOST, settings.SMTP_PORT)
        raise SMTPDeliveryError("smtp_auth_failed", "SMTP authentication failed.") from exc
    except smtplib.SMTPConnectError as exc:
        logger.error("SMTP connection failed for host=%s port=%s", settings.SMTP_HOST, settings.SMTP_PORT)
        raise SMTPDeliveryError("smtp_connect_failed", "Could not connect to SMTP server.") from exc
    except smtplib.SMTPServerDisconnected as exc:
        logger.error("SMTP server disconnected unexpectedly for host=%s", settings.SMTP_HOST)
        raise SMTPDeliveryError("smtp_disconnected", "SMTP server disconnected unexpectedly.") from exc
    except (TimeoutError, socket.timeout) as exc:
        logger.error("SMTP connection timed out for host=%s port=%s", settings.SMTP_HOST, settings.SMTP_PORT)
        raise SMTPDeliveryError("smtp_timeout", "SMTP connection timed out.") from exc
    except smtplib.SMTPException as exc:
        logger.error("SMTP error while sending email to %s: %s", to_email, type(exc).__name__)
        raise SMTPDeliveryError("smtp_error", "Failed to send email via SMTP.") from exc
    except OSError as exc:
        logger.error("Network error while connecting to SMTP host=%s: %s", settings.SMTP_HOST, type(exc).__name__)
        raise SMTPDeliveryError("smtp_network_error", "Network error while sending email.") from exc


def send_smtp_email(
    to_email: str,
    subject: str,
    text_body: str,
    html_body: str | None = None,
) -> EmailDeliveryResult:
    """Send an email via SMTP and return a structured result without raising."""
    try:
        send_smtp_email_or_raise(to_email, subject, text_body, html_body)
        return EmailDeliveryResult(success=True, message="Email delivered successfully.")
    except SMTPConfigurationError as exc:
        logger.error("Invalid SMTP configuration: %s", exc)
        return EmailDeliveryResult(success=False, error_code="smtp_invalid_config", message=str(exc))
    except SMTPDeliveryError as exc:
        return EmailDeliveryResult(success=False, error_code=exc.code, message=exc.message)


async def send_email(
    to_email: str,
    subject: str,
    body: str,
    html_body: str | None = None,
) -> EmailDeliveryResult:
    """Async-compatible wrapper preserving the legacy smtp_service.send_email signature."""
    return send_smtp_email(to_email=to_email, subject=subject, text_body=body, html_body=html_body)
