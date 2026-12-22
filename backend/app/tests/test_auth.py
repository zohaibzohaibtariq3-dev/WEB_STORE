from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.config import settings
from app.middleware.rate_limit import limiter
from app.models import EmailVerificationToken, PasswordResetToken, User
from app.tests.helpers import (PASSWORD, bearer, code_from, login, logged_in, phone_for, register,
                               reg_payload, token_from, verified_user)

A = "/api/v1/auth"


def _user(db, email):
    return db.scalar(select(User).where(User.email == email))


# ------------------------------------------------------------ registration
def test_register_creates_inactive_user_and_emails_code(api, db, outbox):
    payload, r = register(api, db)
    assert r.status_code == 201 and r.json()["email"] == payload["email"]
    u = _user(db, payload["email"])
    assert not u.is_active and not u.is_email_verified and u.role.name == "customer"
    assert u.hashed_password.startswith("$argon2") and "password" not in r.text
    assert len(outbox) == 1 and outbox[0].to == payload["email"] and len(code_from(outbox[0])) == 6


def test_register_phone_stored_in_e164_and_email_lowercased(api, db):
    payload, r = register(api, db, email="MiXed@Example.com")
    u = _user(db, "mixed@example.com")
    assert r.status_code == 201 and u.phone_number == phone_for("PK")


def test_register_conflicts(api, db):
    payload, _ = register(api, db)
    r = api.post(f"{A}/register", json=reg_payload(db, email=payload["email"]))
    assert r.status_code == 409 and r.json()["error"]["code"] == "email_exists"
    r = api.post(f"{A}/register", json=reg_payload(db, username=payload["username"].upper()))
    assert r.status_code == 409 and r.json()["error"]["code"] == "username_taken"


def test_register_validation_failures(api, db):
    assert api.post(f"{A}/register", json=reg_payload(db, country_id=99999999)).status_code == 422
    r = api.post(f"{A}/register", json=reg_payload(db, phone_number=phone_for("US")))  # US number, PK country
    assert r.status_code == 422 and r.json()["error"]["details"][0]["field"] == "phone_number"
    assert api.post(f"{A}/register", json=reg_payload(db, confirm_password="Different1")).status_code == 422
    assert api.post(f"{A}/register", json=reg_payload(db, password="weak", confirm_password="weak")).status_code == 422


def test_cannot_login_before_verification(api, db):
    payload, _ = register(api, db)
    r = login(api, payload["email"])
    assert r.status_code == 403 and r.json()["error"]["code"] == "email_not_verified"


# ------------------------------------------------------------ email verification
def test_verify_email_activates_account(api, db, outbox):
    payload, _ = register(api, db)
    r = api.post(f"{A}/verify-email", json={"email": payload["email"], "code": code_from(outbox[0])})
    assert r.status_code == 200
    u = _user(db, payload["email"])
    assert u.is_active and u.is_email_verified and u.email_verified_at
    assert login(api, payload["email"]).status_code == 200
    again = api.post(f"{A}/verify-email", json={"email": payload["email"], "code": code_from(outbox[0])})
    assert again.status_code == 400  # already verified / consumed


def test_wrong_code_counts_attempts_then_locks(api, db, outbox):
    payload, _ = register(api, db)
    good = code_from(outbox[0])
    bad = "000000" if good != "000000" else "111111"
    for _ in range(settings.OTP_MAX_ATTEMPTS):
        r = api.post(f"{A}/verify-email", json={"email": payload["email"], "code": bad})
        assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_code"
    locked = api.post(f"{A}/verify-email", json={"email": payload["email"], "code": good})
    assert locked.status_code == 400  # correct code no longer accepted: must request a new one


def test_expired_code_rejected(api, db, outbox):
    payload, _ = register(api, db)
    tok = db.scalar(select(EmailVerificationToken))
    tok.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()
    r = api.post(f"{A}/verify-email", json={"email": payload["email"], "code": code_from(outbox[0])})
    assert r.status_code == 400


def test_resend_verification_rules(api, db, outbox):
    payload, _ = register(api, db)
    first = code_from(outbox[0])
    # inside cooldown: same generic answer, no new email
    r = api.post(f"{A}/resend-verification", json={"email": payload["email"]})
    assert r.status_code == 200 and len(outbox) == 1
    # unknown email: identical response, nothing sent
    r2 = api.post(f"{A}/resend-verification", json={"email": "ghost@example.com"})
    assert r2.json() == r.json() and len(outbox) == 1
    # after cooldown: new code sent, old one invalidated
    tok = db.scalar(select(EmailVerificationToken))
    tok.created_at = datetime.now(timezone.utc) - timedelta(seconds=120)
    db.commit()
    api.post(f"{A}/resend-verification", json={"email": payload["email"]})
    assert len(outbox) == 2
    new = code_from(outbox[1])
    if new != first:
        assert api.post(f"{A}/verify-email", json={"email": payload["email"], "code": first}).status_code == 400
    assert api.post(f"{A}/verify-email", json={"email": payload["email"], "code": new}).status_code == 200


# ------------------------------------------------------------ login / tokens
def test_login_errors_do_not_reveal_which_part_was_wrong(api, db, outbox):
    payload = verified_user(api, db, outbox)
    wrong_pw = login(api, payload["email"], "Wrong1Password")
    unknown = login(api, "nobody@example.com")
    assert wrong_pw.status_code == unknown.status_code == 401
    assert wrong_pw.json()["error"]["message"] == unknown.json()["error"]["message"]


def test_me_and_token_checks(api, db, outbox):
    payload, tokens = logged_in(api, db, outbox)
    me = api.get(f"{A}/me", headers=bearer(tokens))
    assert me.status_code == 200 and me.json()["email"] == payload["email"] and me.json()["role"] == "customer"
    assert "hashed_password" not in me.text and "password" not in me.text
    assert api.get(f"{A}/me").status_code == 401
    assert api.get(f"{A}/me", headers={"Authorization": "Bearer garbage"}).status_code == 401
    # a refresh token must not work as an access token
    assert api.get(f"{A}/me", headers={"Authorization": f"Bearer {tokens['refresh_token']}"}).status_code == 401
    assert tokens["token_type"] == "bearer" and tokens["expires_in"] == settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60


def test_refresh_rotation_and_reuse_detection(api, db, outbox):
    _, t1 = logged_in(api, db, outbox)
    r = api.post(f"{A}/refresh", json={"refresh_token": t1["refresh_token"]})
    assert r.status_code == 200
    t2 = r.json()
    assert t2["refresh_token"] != t1["refresh_token"]
    assert api.get(f"{A}/me", headers=bearer(t2)).status_code == 200
    # replaying the OLD refresh token => theft assumed, whole family revoked
    replay = api.post(f"{A}/refresh", json={"refresh_token": t1["refresh_token"]})
    assert replay.status_code == 401 and replay.json()["error"]["code"] == "token_reuse"
    assert api.get(f"{A}/me", headers=bearer(t2)).status_code == 401
    assert api.post(f"{A}/refresh", json={"refresh_token": t2["refresh_token"]}).status_code == 401
    assert api.post(f"{A}/refresh", json={"refresh_token": "junk"}).status_code == 401


def test_logout_revokes_session_and_is_idempotent(api, db, outbox):
    _, t = logged_in(api, db, outbox)
    assert api.post(f"{A}/logout", json={"refresh_token": t["refresh_token"]}).status_code == 200
    assert api.get(f"{A}/me", headers=bearer(t)).status_code == 401
    assert api.post(f"{A}/refresh", json={"refresh_token": t["refresh_token"]}).status_code == 401
    assert api.post(f"{A}/logout", json={"refresh_token": t["refresh_token"]}).status_code == 200
    assert api.post(f"{A}/logout", json={"refresh_token": "junk"}).status_code == 200


def test_logout_all_ends_every_session(api, db, outbox):
    payload, t1 = logged_in(api, db, outbox)
    t2 = login(api, payload["email"]).json()
    assert api.post(f"{A}/logout-all", headers=bearer(t1)).status_code == 200
    assert api.get(f"{A}/me", headers=bearer(t1)).status_code == 401
    assert api.get(f"{A}/me", headers=bearer(t2)).status_code == 401


def test_disabled_account_cannot_use_existing_token(api, db, outbox):
    payload, t = logged_in(api, db, outbox)
    _user(db, payload["email"]).is_active = False
    db.commit()
    assert api.get(f"{A}/me", headers=bearer(t)).status_code == 403
    assert login(api, payload["email"]).json()["error"]["code"] == "account_disabled"


# ------------------------------------------------------------ password reset
def _request_reset_otp(api, outbox, email):
    n = len(outbox)
    r = api.post(f"{A}/forgot-password", json={"email": email})
    assert r.status_code == 200
    return code_from(outbox[-1]) if len(outbox) > n else None


def _verify_otp(api, email, otp):
    r = api.post(f"{A}/verify-reset-otp", json={"email": email, "otp": otp})
    assert r.status_code == 200, r.text
    return r.json()["reset_token"]


def test_forgot_password_does_not_reveal_accounts(api, db, outbox):
    payload = verified_user(api, db, outbox)
    n = len(outbox)
    a = api.post(f"{A}/forgot-password", json={"email": payload["email"]})
    b = api.post(f"{A}/forgot-password", json={"email": "ghost@example.com"})
    assert a.json() == b.json() and len(outbox) == n + 1
    msg = outbox[-1]
    assert msg.to == payload["email"]
    assert msg.subject == "Afriva - Password Reset Verification Code"
    assert len(code_from(msg)) == 6
    assert "5 minutes" in msg.text and "5 minutes" in msg.html


def test_full_reset_flow(api, db, outbox):
    payload, tokens = logged_in(api, db, outbox)
    otp = _request_reset_otp(api, outbox, payload["email"])
    assert api.post(f"{A}/verify-reset-otp", json={"email": payload["email"], "otp": "000000" if otp != "000000" else "111111"}).status_code == 400
    reset_token = _verify_otp(api, payload["email"], otp)
    # OTP cannot be verified twice
    assert api.post(f"{A}/verify-reset-otp", json={"email": payload["email"], "otp": otp}).status_code == 400
    assert api.post(f"{A}/verify-reset-token", json={"token": reset_token}).status_code == 200
    assert api.post(f"{A}/verify-reset-token", json={"token": "nope"}).status_code == 400
    new_pw = "Brand9NewPass"
    r = api.post(f"{A}/reset-password", json={"reset_token": reset_token, "new_password": new_pw, "confirm_password": new_pw})
    assert r.status_code == 200
    assert login(api, payload["email"], payload["password"]).status_code == 401
    assert login(api, payload["email"], new_pw).status_code == 200
    assert api.get(f"{A}/me", headers=bearer(tokens)).status_code == 401  # old sessions revoked
    assert "password was just changed" in outbox[-1].text
    again = api.post(f"{A}/reset-password", json={"reset_token": reset_token, "new_password": "Other7Passw0rd", "confirm_password": "Other7Passw0rd"})
    assert again.status_code == 400  # single use


def test_reset_otp_expiry_attempts_and_storage(api, db, outbox):
    payload = verified_user(api, db, outbox)
    otp = _request_reset_otp(api, outbox, payload["email"])
    row = db.scalar(select(PasswordResetToken))
    assert row.token_hash != otp  # only a hash is stored
    expires_at = row.expires_at
    if expires_at.tzinfo is None:  # SQLite drops timezone metadata on round-trip.
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    assert 4 <= (expires_at.astimezone(timezone.utc) - datetime.now(timezone.utc)).total_seconds() / 60 <= 5.1

    # Wrong OTP increments attempts and locks after OTP_MAX_ATTEMPTS
    bad_otp = "000000" if otp != "000000" else "111111"
    for _ in range(settings.OTP_MAX_ATTEMPTS):
        r = api.post(f"{A}/verify-reset-otp", json={"email": payload["email"], "otp": bad_otp})
        assert r.status_code == 400
    assert api.post(f"{A}/verify-reset-otp", json={"email": payload["email"], "otp": otp}).status_code == 400

    # Expired OTP is rejected
    row.attempts = 0
    row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()
    assert api.post(f"{A}/verify-reset-otp", json={"email": payload["email"], "otp": otp}).status_code == 400


def test_reset_blocks_password_reuse(api, db, outbox):
    payload = verified_user(api, db, outbox)
    otp = _request_reset_otp(api, outbox, payload["email"])
    reset_token = _verify_otp(api, payload["email"], otp)
    r = api.post(f"{A}/reset-password", json={"token": reset_token, "new_password": PASSWORD, "confirm_password": PASSWORD})
    assert r.status_code == 422 and r.json()["error"]["details"][0]["field"] == "new_password"


def test_reset_blocks_previously_used_password(api, db, outbox):
    payload, tokens = logged_in(api, db, outbox)
    second = "Second2Password"
    r = api.post("/api/v1/users/me/change-password", headers=bearer(tokens),
                 json={"current_password": PASSWORD, "new_password": second, "confirm_password": second})
    assert r.status_code == 200
    db.scalar(select(User).where(User.email == payload["email"]))  # keep session warm
    outbox.clear()
    otp = _request_reset_otp(api, outbox, payload["email"])
    reset_token = _verify_otp(api, payload["email"], otp)
    r = api.post(f"{A}/reset-password", json={"token": reset_token, "new_password": PASSWORD, "confirm_password": PASSWORD})
    assert r.status_code == 422  # the ORIGINAL password is in history


def test_forgot_password_cooldown_and_resend(api, db, outbox):
    payload = verified_user(api, db, outbox)
    first = _request_reset_otp(api, outbox, payload["email"])
    assert _request_reset_otp(api, outbox, payload["email"]) is None  # inside cooldown: no second email
    row = db.scalar(select(PasswordResetToken))
    row.created_at = datetime.now(timezone.utc) - timedelta(seconds=120)
    db.commit()
    second = _request_reset_otp(api, outbox, payload["email"])
    assert second is not None
    if second != first:
        assert api.post(f"{A}/verify-reset-otp", json={"email": payload["email"], "otp": first}).status_code == 400  # older OTP dead
    assert api.post(f"{A}/verify-reset-otp", json={"email": payload["email"], "otp": second}).status_code == 200


# ------------------------------------------------------------ authorization
def test_admin_only_route_authorization(db, outbox):
    from fastapi.testclient import TestClient
    from app.cli import create_admin
    from app.core.database import get_db
    from app.core.dependencies import AdminUser
    from app.main import create_app

    app = create_app()

    @app.get("/_probe/admin")
    def probe(user: AdminUser):
        return {"ok": user.email}

    app.dependency_overrides[get_db] = lambda: db
    c = TestClient(app)
    admin = create_admin(db, "boss@example.com", "boss", PASSWORD)
    admin_tokens = login(c, admin.email).json()
    payload, cust_tokens = logged_in(c, db, outbox)
    assert c.get("/_probe/admin").status_code == 401
    r = c.get("/_probe/admin", headers=bearer(cust_tokens))
    assert r.status_code == 403 and r.json()["error"]["code"] == "forbidden"
    assert c.get("/_probe/admin", headers=bearer(admin_tokens)).json() == {"ok": "boss@example.com"}


# ------------------------------------------------------------ rate limiting
def test_login_rate_limit_per_ip(api, monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)
    codes = [api.post(f"{A}/login", json={"email": f"x{i}@example.com", "password": "whatever1"}).status_code
             for i in range(21)]
    assert codes[:20] == [401] * 20 and codes[20] == 429
    r = api.post(f"{A}/login", json={"email": "y@example.com", "password": "whatever1"})
    assert r.status_code == 429 and int(r.headers["Retry-After"]) > 0
    assert r.json()["error"]["code"] == "rate_limited"


def test_login_rate_limit_per_email(api, monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)
    codes = [api.post(f"{A}/login", json={"email": "same@example.com", "password": "whatever1"}).status_code
             for _ in range(11)]
    assert codes[:10] == [401] * 10 and codes[10] == 429


def test_otp_endpoint_rate_limited(api, monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)
    codes = [api.post(f"{A}/verify-email", json={"email": "a@example.com", "code": "123456"}).status_code
             for _ in range(11)]
    assert codes[:10] == [400] * 10 and codes[10] == 429
