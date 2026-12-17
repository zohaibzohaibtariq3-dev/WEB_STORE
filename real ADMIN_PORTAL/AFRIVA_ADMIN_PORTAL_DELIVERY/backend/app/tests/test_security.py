import time

import jwt
import pytest

from app.core import security
from app.core.config import settings


def test_password_hash_and_verify():
    h = security.hash_password("S3cure!pass")
    assert h != "S3cure!pass" and h.startswith("$argon2")
    assert security.verify_password("S3cure!pass", h)
    assert not security.verify_password("wrong", h)
    assert not security.verify_password("x", "not-a-hash")


def test_access_token_roundtrip():
    t = security.create_access_token(42, {"role": "admin"})
    p = security.decode_token(t, "access")
    assert p["sub"] == "42" and p["role"] == "admin"


def test_refresh_token_has_jti_and_wrong_type_rejected():
    token, jti, exp = security.create_refresh_token(7)
    assert security.decode_token(token, "refresh")["jti"] == jti
    with pytest.raises(security.TokenError):
        security.decode_token(token, "access")


def test_tampered_and_expired_tokens_rejected():
    t = security.create_access_token(1)
    with pytest.raises(security.TokenError):
        security.decode_token(t[:-2] + "xx", "access")
    expired = jwt.encode({"sub": "1", "type": "access", "jti": "a", "exp": int(time.time()) - 10},
                         settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    with pytest.raises(security.TokenError):
        security.decode_token(expired, "access")


def test_otp_and_token_helpers():
    otp = security.generate_otp()
    assert len(otp) == 6 and otp.isdigit()
    tok = security.generate_secure_token()
    assert len(tok) >= 40
    assert security.hash_token(tok) == security.hash_token(tok) != tok
