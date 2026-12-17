"""Email jobs. Retries with exponential backoff; results are NOT stored (they carry OTP codes)."""
from __future__ import annotations

from app.infra import emailer
from app.infra.celery_app import celery_app


@celery_app.task(
    name="afriva.email.send",
    bind=True,
    ignore_result=True,
    autoretry_for=(OSError,),
    retry_backoff=10,
    retry_backoff_max=300,
    retry_jitter=True,
    max_retries=5,
)
def send_email_task(self, to, subject, html_body, text_body):
    emailer.send_email(to, subject, html_body, text_body)


@celery_app.task(name="afriva.email.otp", bind=True, ignore_result=True, autoretry_for=(OSError,), retry_backoff=10, max_retries=5)
def send_otp_email_task(self, to, code, minutes=10, purpose="verify your email"):
    subject, html_body, text_body = emailer.render_otp(code, minutes, purpose)
    emailer.send_email(to, subject, html_body, text_body)


@celery_app.task(name="afriva.email.password_reset", bind=True, ignore_result=True, autoretry_for=(OSError,), retry_backoff=10, max_retries=5)
def send_password_reset_email_task(self, to, reset_url, minutes=30):
    subject, html_body, text_body = emailer.render_password_reset(reset_url, minutes)
    emailer.send_email(to, subject, html_body, text_body)
