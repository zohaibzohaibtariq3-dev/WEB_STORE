"""SMTP delivery + the three transactional templates (OTP, password reset, alert)."""
from __future__ import annotations

import html
import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from app.infra.settings import InfraSettings, get_settings

log = logging.getLogger("afriva.infra.email")


class EmailNotConfigured(RuntimeError):
    pass


def send_email(to: str | list[str], subject: str, html_body: str, text_body: str, settings: InfraSettings | None = None) -> None:
    s = settings or get_settings()
    if not (s.smtp_host and s.email_from):
        raise EmailNotConfigured("SMTP_HOST and EMAIL_FROM must be set")
    recipients = [to] if isinstance(to, str) else list(to)
    if not recipients:
        raise ValueError("no recipients")
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = s.email_from, ", ".join(recipients), subject.replace("\n", " ")
    msg["Date"], msg["Message-ID"] = formatdate(localtime=False), make_msgid()
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")
    ctx = ssl.create_default_context()
    if s.smtp_use_ssl:
        server: smtplib.SMTP = smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, timeout=20, context=ctx)
    else:
        server = smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=20)
    try:
        server.ehlo()
        if not s.smtp_use_ssl and server.has_extn("starttls"):
            server.starttls(context=ctx)
            server.ehlo()
        if s.smtp_username:
            server.login(s.smtp_username, s.smtp_password.get_secret_value().replace(" ", "").strip())
        server.send_message(msg)
    finally:
        try:
            server.quit()
        except smtplib.SMTPException:
            pass
    log.info("email sent", extra={"subject": subject, "recipients": len(recipients)})


def _shell(title: str, body_html: str) -> str:
    return (
        '<div style="font-family:Arial,Helvetica,sans-serif;max-width:520px;margin:auto;padding:24px;'
        'border:1px solid #e5e5e5;border-radius:8px">'
        f'<h2 style="margin:0 0 16px">{html.escape(title)}</h2>{body_html}'
        '<p style="color:#888;font-size:12px;margin-top:24px">Afriva &mdash; if you did not request this, '
        "you can ignore this email.</p></div>"
    )


def render_otp(code: str, minutes: int = 10, purpose: str = "verify your email") -> tuple[str, str, str]:
    c = html.escape(code)
    subject = f"Your Afriva verification code: {code}"
    body = _shell(
        "Verification code",
        f"<p>Use this code to {html.escape(purpose)}. It expires in {minutes} minutes.</p>"
        f'<p style="font-size:32px;letter-spacing:6px;font-weight:bold">{c}</p>'
        "<p>Never share this code with anyone.</p>",
    )
    return subject, body, f"Your Afriva code to {purpose} is {code}. It expires in {minutes} minutes."


def render_password_reset(reset_url: str, minutes: int = 30) -> tuple[str, str, str]:
    u = html.escape(reset_url, quote=True)
    body = _shell(
        "Reset your password",
        f'<p>We received a request to reset your password. This link expires in {minutes} minutes.</p>'
        f'<p><a href="{u}" style="background:#111;color:#fff;padding:12px 20px;border-radius:6px;text-decoration:none">'
        "Reset password</a></p>"
        f'<p style="word-break:break-all;color:#555;font-size:12px">{u}</p>',
    )
    return "Reset your Afriva password", body, f"Reset your Afriva password (expires in {minutes} minutes): {reset_url}"


def render_alert(name: str, detail: str, firing: bool = True) -> tuple[str, str, str]:
    state = "ALERT" if firing else "RESOLVED"
    subject = f"[Afriva {state}] {name}"
    body = _shell(f"{state}: {name}", f"<p>{html.escape(detail)}</p>")
    return subject, body, f"{state}: {name}\n{detail}"
