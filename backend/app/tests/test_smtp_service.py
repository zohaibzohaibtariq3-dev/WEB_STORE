import smtplib
from unittest.mock import MagicMock

from app.core.config import settings
from app.emails import smtp_service


def test_smtp_config_validation_rejects_missing_host(monkeypatch):
    monkeypatch.setattr(settings, "SMTP_HOST", None)
    res = smtp_service.send_smtp_email("user@example.com", "Subj", "Body")
    assert not res.success
    assert res.error_code == "smtp_invalid_config"


def test_smtp_starttls_html_and_plain_fallback(monkeypatch):
    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.gmail.com")
    monkeypatch.setattr(settings, "SMTP_PORT", 587)
    monkeypatch.setattr(settings, "SMTP_STARTTLS", True)
    monkeypatch.setattr(settings, "SMTP_USE_SSL", False)
    monkeypatch.setattr(settings, "SMTP_USERNAME", "sender@gmail.com")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "abcd efgh ijkl mnop")
    monkeypatch.setattr(settings, "EMAIL_FROM", "sender@gmail.com")

    server = MagicMock()
    server.__enter__.return_value = server
    smtp_cls = MagicMock(return_value=server)
    monkeypatch.setattr(smtplib, "SMTP", smtp_cls)

    res = smtp_service.send_smtp_email(
        "user@example.com",
        "Afriva - Password Reset Verification Code",
        "Your code is 123456",
        "<p>Your code is <b>123456</b></p>",
    )
    assert res.success
    smtp_cls.assert_called_once_with("smtp.gmail.com", 587, timeout=settings.SMTP_TIMEOUT_SECONDS)
    server.starttls.assert_called_once()
    server.login.assert_called_once_with("sender@gmail.com", "abcdefghijklmnop")
    sent_msg = server.send_message.call_args[0][0]
    assert sent_msg["Subject"] == "Afriva - Password Reset Verification Code"
    assert sent_msg.is_multipart()


def test_smtp_handles_auth_connect_disconnect_and_timeout(monkeypatch):
    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.gmail.com")
    monkeypatch.setattr(settings, "SMTP_PORT", 587)
    monkeypatch.setattr(settings, "SMTP_STARTTLS", True)
    monkeypatch.setattr(settings, "SMTP_USE_SSL", False)
    monkeypatch.setattr(settings, "SMTP_USERNAME", "sender@gmail.com")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "app-pass")
    monkeypatch.setattr(settings, "EMAIL_FROM", "sender@gmail.com")

    for exc, expected_code in [
        (smtplib.SMTPAuthenticationError(535, b"Bad credentials"), "smtp_auth_failed"),
        (smtplib.SMTPConnectError(421, b"Cannot connect"), "smtp_connect_failed"),
        (smtplib.SMTPServerDisconnected("Connection unexpectedly closed"), "smtp_disconnected"),
        (TimeoutError("timed out"), "smtp_timeout"),
    ]:
        server = MagicMock()
        server.__enter__.return_value = server
        server.login.side_effect = exc
        monkeypatch.setattr(smtplib, "SMTP", MagicMock(return_value=server))
        res = smtp_service.send_smtp_email("user@example.com", "Subj", "Body")
        assert not res.success
        assert res.error_code == expected_code
