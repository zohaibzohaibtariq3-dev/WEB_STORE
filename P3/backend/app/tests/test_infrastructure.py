import socket
import time
from unittest import mock

import pytest
from aiosmtpd.controller import Controller
from pydantic import ValidationError
from sqlalchemy import select

from app.cli import create_admin
from app.core import security
from app.core.config import Settings, settings
from app.emails import templates
from app.emails.sender import Email, SMTPSender
from app.middleware.rate_limit import InMemoryRateLimiter
from app.models import User
from app.services import storage
from app.utils.exceptions import PayloadTooLargeError, RateLimitError, ValidationFailedError
from app.utils.uploads import read_image_upload, sniff_image_type


def test_hash_token_is_keyed(monkeypatch):
    a = security.hash_token("123456")
    monkeypatch.setattr(settings, "SECRET_KEY", "x" * 64)
    assert security.hash_token("123456") != a  # unguessable without the server secret
    assert security.constant_time_equal("abc", "abc") and not security.constant_time_equal("abc", "abd")


def test_rate_limiter_sliding_window():
    rl = InMemoryRateLimiter()
    for _ in range(3):
        rl.hit("k", 3, 1)
    with pytest.raises(RateLimitError) as exc:
        rl.hit("k", 3, 1)
    assert exc.value.status_code == 429 and int(exc.value.headers["Retry-After"]) >= 1
    rl.hit("other", 3, 1)  # keys are independent
    time.sleep(1.05)
    rl.hit("k", 3, 1)      # window slid


def test_production_requires_smtp():
    kw = dict(_env_file=None, DATABASE_URL="postgresql://u:p@h/d", SECRET_KEY="k" * 64, ENVIRONMENT="production")
    with pytest.raises(ValidationError):
        Settings(**kw)
    assert Settings(**kw, SMTP_HOST="smtp.example.com").SMTP_HOST == "smtp.example.com"


def test_image_sniffing():
    assert sniff_image_type(b"\xff\xd8\xff\xe0") == "image/jpeg"
    assert sniff_image_type(b"\x89PNG\r\n\x1a\n") == "image/png"
    assert sniff_image_type(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == "image/webp"
    assert sniff_image_type(b"GIF89a") is None and sniff_image_type(b"<svg>") is None


def test_templates_escape_html():
    mail = templates.verification_email("a@b.com", "<script>alert(1)</script>", "123456", 15)
    assert "<script>" not in mail.html and "123456" in mail.text and mail.to == "a@b.com"


def test_local_storage_blocks_path_traversal(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    s = storage.LocalStorage()
    f = s.save(b"data", "avatars", ".png")
    assert (tmp_path / f.public_id).read_bytes() == b"data"
    outside = tmp_path.parent / "victim.txt"
    outside.write_text("keep")
    s.delete("../victim.txt")
    assert outside.exists()
    with pytest.raises(ValueError):
        s.save(b"x", "../escape", ".png")


def test_cloudinary_adapter_calls_sdk_correctly(monkeypatch):
    """Adapter logic only: the SDK is mocked, so this does NOT prove a live Cloudinary integration."""
    for k in ("CLOUDINARY_CLOUD_NAME", "CLOUDINARY_API_KEY", "CLOUDINARY_API_SECRET"):
        monkeypatch.setattr(settings, k, "x")
    assert isinstance(storage.get_storage(), storage.CloudinaryStorage)
    with mock.patch("cloudinary.uploader.upload", return_value={"secure_url": "https://c/x.png", "public_id": "afriva/avatars/x"}) as up, \
         mock.patch("cloudinary.uploader.destroy") as destroy:
        s = storage.get_storage()
        f = s.save(b"png", "avatars", ".png")
        s.delete(f.public_id)
    assert f.url == "https://c/x.png" and up.call_args.kwargs["folder"] == "afriva/avatars"
    destroy.assert_called_once_with("afriva/avatars/x", resource_type="image")


def test_upload_reader_limits(monkeypatch):
    from io import BytesIO
    from fastapi import UploadFile
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 10
    assert read_image_upload(UploadFile(BytesIO(png), filename="a.png"))[1] == "image/png"
    with pytest.raises(ValidationFailedError):
        read_image_upload(UploadFile(BytesIO(b"hello"), filename="a.png"))
    with pytest.raises(PayloadTooLargeError):
        read_image_upload(UploadFile(BytesIO(png + b"0" * 2_000_000), filename="a.png"), max_mb=1)


def test_real_smtp_delivery(monkeypatch):
    """SMTPSender talks to an actual SMTP server (aiosmtpd running locally)."""
    received = []

    class Handler:
        async def handle_DATA(self, server, session, envelope):
            received.append(envelope)
            return "250 OK"

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    controller = Controller(Handler(), hostname="127.0.0.1", port=port)
    controller.start()
    try:
        monkeypatch.setattr(settings, "SMTP_HOST", "127.0.0.1")
        monkeypatch.setattr(settings, "SMTP_PORT", port)
        monkeypatch.setattr(settings, "SMTP_STARTTLS", False)
        monkeypatch.setattr(settings, "SMTP_USERNAME", None)
        SMTPSender().send(Email("buyer@example.com", "Hello", "plain body 654321", "<b>html body</b>"))
    finally:
        controller.stop()
    assert len(received) == 1 and received[0].rcpt_tos == ["buyer@example.com"]
    content = received[0].content.decode()
    assert "Subject: Hello" in content and "plain body 654321" in content and "<b>html body</b>" in content


def test_send_email_swallows_and_logs_failures(monkeypatch, caplog):
    from app.emails import sender
    monkeypatch.setattr(settings, "SMTP_HOST", "127.0.0.1")
    monkeypatch.setattr(settings, "SMTP_PORT", 1)  # nothing listens here
    monkeypatch.setattr(sender, "get_sender", lambda: SMTPSender())
    sender.send_email(Email("a@b.com", "s", "t", "h"))  # must not raise
    assert "Failed to send email" in caplog.text


def test_create_admin_helper(db):
    admin = create_admin(db, "Root@Example.com", "root", "Str0ngPass1")
    row = db.scalar(select(User).where(User.id == admin.id))
    assert row.email == "root@example.com" and row.role.name == "admin" and row.is_active and row.is_email_verified
    with pytest.raises(SystemExit):
        create_admin(db, "root@example.com", "other", "Str0ngPass1")
    with pytest.raises(ValueError):
        create_admin(db, "weak@example.com", "weak", "weakpass")
