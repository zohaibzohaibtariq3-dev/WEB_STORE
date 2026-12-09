from html import escape

from app.core.config import settings
from app.emails.sender import Email

BRAND = "Afriva"


def _wrap(title: str, body_html: str) -> str:
    return (f'<div style="font-family:Arial,sans-serif;max-width:520px;margin:auto">'
            f'<h2>{escape(title)}</h2>{body_html}'
            f'<p style="color:#888;font-size:12px">{BRAND}</p></div>')


def _hello(name: str | None) -> str:
    return f"Hi {name}," if name else "Hi,"


def verification_email(to: str, name: str | None, code: str, minutes: int) -> Email:
    text = (f"{_hello(name)}\n\nYour {BRAND} verification code is: {code}\n"
            f"It expires in {minutes} minutes. If you did not sign up, ignore this email.")
    html = _wrap("Verify your email", f"<p>{escape(_hello(name))}</p><p>Your verification code:</p>"
                 f'<p style="font-size:28px;letter-spacing:6px"><b>{escape(code)}</b></p>'
                 f"<p>It expires in {minutes} minutes.</p>")
    return Email(to, f"{BRAND}: your verification code", text, html)


def email_change_email(to: str, name: str | None, code: str, minutes: int) -> Email:
    text = (f"{_hello(name)}\n\nUse this code to confirm your new {BRAND} email address: {code}\n"
            f"It expires in {minutes} minutes.")
    html = _wrap("Confirm your new email", f"<p>{escape(_hello(name))}</p>"
                 f'<p style="font-size:28px;letter-spacing:6px"><b>{escape(code)}</b></p>')
    return Email(to, f"{BRAND}: confirm your new email", text, html)


def email_changed_notice(to: str, name: str | None, new_email: str) -> Email:
    text = (f"{_hello(name)}\n\nThe email on your {BRAND} account was changed to {new_email}. "
            "If this wasn't you, contact support immediately.")
    html = _wrap("Your email was changed", f"<p>{escape(text)}</p>")
    return Email(to, f"{BRAND}: your account email was changed", text, html)


def password_reset_email(to: str, name: str | None, token: str, minutes: int) -> Email:
    link = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={token}"
    text = (f"{_hello(name)}\n\nReset your {BRAND} password using this link (valid {minutes} minutes):\n"
            f"{link}\n\nIf you didn't request this, ignore this email.")
    html = _wrap("Reset your password", f"<p>{escape(_hello(name))}</p>"
                 f'<p><a href="{escape(link)}">Reset password</a> (valid {minutes} minutes)</p>'
                 "<p>If you didn't request this, ignore this email.</p>")
    return Email(to, f"{BRAND}: reset your password", text, html)


def password_changed_notice(to: str, name: str | None) -> Email:
    text = (f"{_hello(name)}\n\nYour {BRAND} password was just changed and all sessions were signed out. "
            "If this wasn't you, reset your password immediately.")
    html = _wrap("Password changed", f"<p>{escape(text)}</p>")
    return Email(to, f"{BRAND}: your password was changed", text, html)
