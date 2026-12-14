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


def password_reset_email(to: str, name: str | None, otp: str, minutes: int) -> Email:
    greeting = _hello(name)
    text = (
        f"{greeting}\n\n"
        f"We received a request to reset your {BRAND} account password.\n\n"
        f"Your 6-digit password reset verification code is: {otp}\n\n"
        f"This code expires in {minutes} minutes.\n\n"
        f"Security notice: Never share this code with anyone. {BRAND} staff will never ask for your verification code.\n"
        f"If you did not request a password reset, you can safely ignore this email — your password will remain unchanged.\n"
    )
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{BRAND} - Password Reset Verification Code</title>
</head>
<body style="margin:0;padding:0;background-color:#f4f5f7;font-family:Arial,Helvetica,sans-serif;color:#1a1a1a;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color:#f4f5f7;padding:32px 16px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:540px;background-color:#ffffff;border-radius:16px;overflow:hidden;border:1px solid #e5e7eb;">
          <tr>
            <td style="background-color:#1a1a1a;padding:24px 32px;text-align:left;">
              <span style="font-size:22px;font-weight:700;letter-spacing:1px;color:#ffffff;">AFRIVA</span>
              <span style="display:inline-block;width:8px;height:8px;border-radius:50%;background-color:#7ac143;margin-left:4px;vertical-align:middle;"></span>
            </td>
          </tr>
          <tr>
            <td style="padding:32px;">
              <h1 style="margin:0 0 12px 0;font-size:22px;line-height:1.3;color:#1a1a1a;">Password Reset Verification Code</h1>
              <p style="margin:0 0 16px 0;font-size:15px;line-height:1.6;color:#4b5563;">{escape(greeting)}</p>
              <p style="margin:0 0 24px 0;font-size:15px;line-height:1.6;color:#4b5563;">
                We received a request to reset the password for your {BRAND} account. Enter the 6-digit verification code below to continue:
              </p>
              <div style="background-color:#f2f8e9;border:1px solid #cde5b0;border-radius:12px;padding:20px;text-align:center;margin:0 0 24px 0;">
                <span style="font-size:32px;font-weight:700;letter-spacing:8px;color:#1a1a1a;font-family:'Courier New',Courier,monospace;">{escape(otp)}</span>
              </div>
              <p style="margin:0 0 16px 0;font-size:14px;line-height:1.5;color:#1a1a1a;">
                <strong>Expires in {minutes} minutes.</strong> For your security, this code can only be used once.
              </p>
              <div style="background-color:#fff8ed;border-left:4px solid #f59e0b;padding:12px 16px;border-radius:6px;margin:0 0 20px 0;">
                <p style="margin:0;font-size:13px;line-height:1.5;color:#78350f;">
                  <strong>Security warning:</strong> Never share this code with anyone. {BRAND} support will never ask you for your verification code or password.
                </p>
              </div>
              <p style="margin:0;font-size:13px;line-height:1.6;color:#6b7280;">
                If you did not request a password reset, please ignore this email. Your account remains secure and no changes have been made.
              </p>
            </td>
          </tr>
          <tr>
            <td style="background-color:#f9fafb;padding:18px 32px;border-top:1px solid #e5e7eb;text-align:center;">
              <p style="margin:0;font-size:12px;color:#9ca3af;">&copy; {BRAND}. All rights reserved.</p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""
    return Email(to, f"{BRAND} - Password Reset Verification Code", text, html)


def password_changed_notice(to: str, name: str | None) -> Email:
    text = (f"{_hello(name)}\n\nYour {BRAND} password was just changed and all sessions were signed out. "
            "If this wasn't you, reset your password immediately.")
    html = _wrap("Password changed", f"<p>{escape(text)}</p>")
    return Email(to, f"{BRAND}: your password was changed", text, html)
