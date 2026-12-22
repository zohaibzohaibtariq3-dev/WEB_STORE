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
         mock.patch("cloudinary.uploader.destroy", return_value={"result": "ok"}) as destroy:
        s = storage.get_storage()
        f = s.save(b"png", "avatars", ".png")
        s.delete(f.public_id)
    assert f.url == "https://c/x.png" and up.call_args.kwargs["folder"] == "afriva/avatars"
    destroy.assert_called_once_with("afriva/avatars/x", resource_type="image",
                                     timeout=storage.CLOUDINARY_TIMEOUT_SECONDS)


def test_upload_reader_limits(monkeypatch):
    from io import BytesIO
    from fastapi import UploadFile
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 10
    assert read_image_upload(UploadFile(BytesIO(png), filename="a.png"))[1] == "image/png"
    with pytest.raises(ValidationFailedError):
        read_image_upload(UploadFile(BytesIO(b"hello"), filename="a.png"))
    with pytest.raises(PayloadTooLargeError):
        read_image_upload(UploadFile(BytesIO(png + b"0" * 2_000_000), filename="a.png"), max_mb=1)


def test_storage_upload_and_delete_preserve_cloudinary_public_id(monkeypatch):
    from io import BytesIO

    from fastapi import UploadFile

    deleted = []

    class FakeStorage:
        def save(self, data, folder, ext):
            assert data.startswith(b"\x89PNG\r\n\x1a\n")
            assert (folder, ext) == ("products", ".png")
            return storage.StoredFile(
                "https://res.cloudinary.com/demo/image/upload/v123/afriva/products/test.png",
                "afriva/products/test",
            )

        def delete(self, public_id):
            deleted.append(public_id)
            return {"result": "ok"}

    monkeypatch.setattr(storage, "get_storage", lambda: FakeStorage())
    monkeypatch.setattr(
        storage.CloudinaryStorage,
        "delete",
        lambda _self, public_id: deleted.append(public_id),
    )
    png = b"\x89PNG\r\n\x1a\n" + b"test"
    uploaded = storage.save_image_asset(UploadFile(BytesIO(png), filename="test.png"), "products")
    assert uploaded.public_id == "afriva/products/test"
    storage.delete_image(uploaded.url, uploaded.public_id)
    assert deleted == ["afriva/products/test"]


def test_local_storage_deletes_absolute_upload_url(monkeypatch, tmp_path):
    monkeypatch.setattr(storage.settings, "UPLOAD_DIR", str(tmp_path))
    monkeypatch.setattr(storage.settings, "BACKEND_URL", "http://localhost:8000")
    stored = storage.LocalStorage().save(b"test", "products", ".png")
    assert (tmp_path / stored.public_id).is_file()
    storage.delete_image(stored.url)
    assert not (tmp_path / stored.public_id).exists()


def test_redis_rate_limit_outage_uses_local_fallback():
    import asyncio

    from app.infra.middleware import InfraMiddleware
    from app.infra.rate_limit import RateLimiter, build_rules
    from app.infra.redis_client import RedisProvider
    from app.infra.settings import InfraSettings

    class UnavailableRedis:
        def __init__(self):
            self.calls = 0

        def pipeline(self, **_kwargs):
            self.calls += 1
            return self

        def set(self, *_args, **_kwargs):
            return self

        def incr(self, *_args, **_kwargs):
            return self

        def ttl(self, *_args, **_kwargs):
            return self

        async def execute(self):
            raise ConnectionError("Redis unavailable")

    settings = InfraSettings(_env_file=None, secret_key="k" * 64, rate_limit_enabled=True)
    redis = RedisProvider(settings, async_client=UnavailableRedis())
    limiter = RateLimiter(build_rules([
        {"name": "login", "pattern": r"/auth/login", "limit": 1, "window": 60},
    ]), default=(10, 60))
    app_calls = []

    async def app(scope, receive, send):
        app_calls.append(scope["path"])
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    middleware = InfraMiddleware(app, settings, redis, limiter)
    scope = {
        "type": "http", "method": "POST", "path": "/api/v1/auth/login", "headers": [],
        "client": ("127.0.0.1", 12345), "query_string": b"", "scheme": "http",
        "server": ("testserver", 80), "http_version": "1.1",
    }

    async def request():
        sent = []

        async def send(message):
            sent.append(message)

        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        await middleware(scope, receive, send)
        return next(m["status"] for m in sent if m["type"] == "http.response.start")

    assert asyncio.run(request()) == 200
    assert asyncio.run(request()) == 429
    assert app_calls == ["/api/v1/auth/login"]
    assert redis.aio.calls == 1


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
