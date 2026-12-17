"""Password hashing, JWT helpers and secure random tokens/OTPs."""
import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

TokenType = Literal["access", "refresh"]

_password_hasher = PasswordHash.recommended()  # Argon2id


class TokenError(Exception):
    """Raised when a JWT is invalid, expired or of the wrong type."""


# ---------- passwords ----------
def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return _password_hasher.verify(plain, hashed)
    except Exception:
        return False


# ---------- JWT ----------
def _create_token(
    subject: str | int, token_type: TokenType, expires_delta: timedelta,
    extra_claims: dict[str, Any] | None = None,
) -> tuple[str, str, datetime]:
    now = datetime.now(timezone.utc)
    expires_at = now + expires_delta
    jti = uuid.uuid4().hex
    payload: dict[str, Any] = {
        "sub": str(subject), "type": token_type, "jti": jti,
        "iat": now, "exp": expires_at,
    }
    if extra_claims:
        payload.update(extra_claims)
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return token, jti, expires_at


def create_access_token(subject: str | int, extra_claims: dict[str, Any] | None = None) -> str:
    token, _, _ = _create_token(
        subject, "access", timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES), extra_claims
    )
    return token


def create_refresh_token(
    subject: str | int, extra_claims: dict[str, Any] | None = None
) -> tuple[str, str, datetime]:
    """Returns (token, jti, expires_at). jti is stored server-side for rotation."""
    return _create_token(
        subject, "refresh", timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS), extra_claims)


def decode_token(token: str, expected_type: TokenType) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM],
            options={"require": ["exp", "sub", "type", "jti"]},
        )
    except jwt.PyJWTError as exc:
        raise TokenError(str(exc)) from exc
    if payload.get("type") != expected_type:
        raise TokenError("Wrong token type")
    return payload


# ---------- OTP / opaque tokens ----------
def generate_otp(length: int = 6) -> str:
    return "".join(secrets.choice("0123456789") for _ in range(length))


def generate_secure_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def hash_token(token: str) -> str:
    """Keyed HMAC-SHA256 for storing OTPs/reset tokens. Never stored in plain text, and a leaked
    table cannot be brute-forced offline (6-digit OTPs) without SECRET_KEY."""
    return hmac.new(settings.SECRET_KEY.encode(), token.encode(), hashlib.sha256).hexdigest()


def constant_time_equal(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode(), b.encode())
