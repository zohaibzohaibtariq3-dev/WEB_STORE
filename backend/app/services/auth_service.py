"""Registration, email verification, login, token rotation, logout and password reset."""
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (TokenError, constant_time_equal, create_access_token,
                               create_refresh_token, decode_token, generate_otp,
                               generate_secure_token, hash_password, hash_token, verify_password)
from app.emails import templates
from app.emails.sender import Email
from app.middleware.rate_limit import check_rate_limit
from app.models import (EmailVerificationToken, PasswordHistory, PasswordResetToken, User,
                        UserSession)
from app.models.enums import VerificationPurpose
from app.repositories import country_repo, token_repo, user_repo
from app.schemas.auth import RegisterRequest, TokenResponse
from app.utils.exceptions import (AppError, ConflictError, ForbiddenError, RateLimitError,
                                  UnauthorizedError, ValidationFailedError)
from app.utils.phone import normalize_phone

INVALID_CODE = "Invalid or expired verification code"
INVALID_RESET = "Invalid or expired reset token"
_DUMMY_HASH = hash_password("timing-equalizer-not-a-real-password")  # so unknown emails cost the same


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _name(user: User) -> str | None:
    return user.first_name or user.username


# ---------------------------------------------------------------- OTP helpers
def issue_email_code(db: Session, user: User, purpose: VerificationPurpose, target_email: str,
                     outbox: list[Email], *, raise_on_cooldown: bool) -> bool:
    """Create a fresh OTP (invalidating older ones) and queue the email. Returns False if in cooldown."""
    last = token_repo.latest_email_token_any(db, user.id, purpose)
    if last and (_now() - _aware(last.created_at)).total_seconds() < settings.EMAIL_RESEND_COOLDOWN_SECONDS:
        wait = settings.EMAIL_RESEND_COOLDOWN_SECONDS - int((_now() - _aware(last.created_at)).total_seconds())
        if raise_on_cooldown:
            raise RateLimitError("Please wait before requesting another code", retry_after=wait)
        return False
    token_repo.consume_all_email_tokens(db, user.id, purpose)
    code = generate_otp()
    db.add(EmailVerificationToken(
        user_id=user.id, purpose=purpose, target_email=target_email, code_hash=hash_token(code),
        expires_at=_now() + timedelta(minutes=settings.EMAIL_VERIFICATION_EXPIRE_MINUTES)))
    minutes = settings.EMAIL_VERIFICATION_EXPIRE_MINUTES
    outbox.append(templates.verification_email(target_email, _name(user), code, minutes)
                  if purpose == VerificationPurpose.SIGNUP
                  else templates.email_change_email(target_email, _name(user), code, minutes))
    return True


def check_email_code(db: Session, token: EmailVerificationToken | None, code: str) -> EmailVerificationToken:
    """Validate an OTP against its token; counts failed attempts; raises a generic error."""
    bad = AppError(INVALID_CODE, code="invalid_code", status_code=400)
    if token is None or _aware(token.expires_at) <= _now() or token.attempts >= settings.OTP_MAX_ATTEMPTS:
        raise bad
    if not constant_time_equal(token.code_hash, hash_token(code)):
        token.attempts += 1
        db.commit()  # persist the failed attempt before raising
        raise bad
    return token


# ---------------------------------------------------------------- registration
def register(db: Session, data: RegisterRequest, outbox: list[Email]) -> User:
    email = data.email.lower()
    country = country_repo.get_country(db, data.country_id)
    if country is None:
        raise ValidationFailedError("Invalid country", details=[{"field": "country_id", "message": "Unknown country"}])
    phone = normalize_phone(data.phone_number, country.iso2)
    if user_repo.get_by_email(db, email):
        raise ConflictError("Email already registered", code="email_exists")
    if user_repo.get_by_username(db, data.username):
        raise ConflictError("Username already taken", code="username_taken")
    user = User(
        email=email, username=data.username, brand_name=data.brand_name, first_name=data.first_name,
        last_name=data.last_name, account_type=data.account_type, country_id=country.id,
        phone_number=phone, hashed_password=hash_password(data.password),
        role_id=user_repo.get_role(db, "customer").id, is_active=False, is_email_verified=False)
    try:
        db.add(user)
        db.flush()
    except IntegrityError:
        db.rollback()
        raise ConflictError("Email or username already registered", code="duplicate_account") from None
    issue_email_code(db, user, VerificationPurpose.SIGNUP, email, outbox, raise_on_cooldown=False)
    db.commit()
    return user


def verify_email(db: Session, email: str, code: str) -> None:
    check_rate_limit(f"verify:email:{email.lower()}", 10, 900)
    user = user_repo.get_by_email(db, email)
    if user is None or user.is_email_verified:
        raise AppError(INVALID_CODE, code="invalid_code", status_code=400)
    token = check_email_code(db, token_repo.latest_email_token(db, user.id, VerificationPurpose.SIGNUP), code)
    token.consumed_at = _now()
    user.is_email_verified = True
    user.is_active = True
    user.email_verified_at = _now()
    db.commit()


def resend_verification(db: Session, email: str, outbox: list[Email]) -> None:
    """Always succeeds from the caller's view (no account enumeration)."""
    check_rate_limit(f"resend:email:{email.lower()}", 5, 900)
    user = user_repo.get_by_email(db, email)
    if user is None or user.is_email_verified:
        return
    if issue_email_code(db, user, VerificationPurpose.SIGNUP, user.email, outbox, raise_on_cooldown=False):
        db.commit()


# ---------------------------------------------------------------- sessions / tokens
def _start_session(db: Session, user: User, user_agent: str | None, ip: str | None,
                   family_id: str | None = None) -> TokenResponse:
    family_id = family_id or uuid.uuid4().hex
    refresh, jti, expires_at = create_refresh_token(user.id, {"fam": family_id})
    db.add(UserSession(user_id=user.id, refresh_jti=jti, family_id=family_id,
                       user_agent=(user_agent or "")[:300] or None, ip_address=ip, expires_at=expires_at))
    access = create_access_token(user.id, {"fam": family_id})
    return TokenResponse(access_token=access, refresh_token=refresh,
                         expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60)


def login(db: Session, email: str, password: str, user_agent: str | None, ip: str | None) -> TokenResponse:
    email = email.lower()
    check_rate_limit(f"login:email:{email}", 10, 900)
    user = user_repo.get_by_email(db, email)
    if user is None:
        verify_password(password, _DUMMY_HASH)
        raise UnauthorizedError("Invalid email or password", code="invalid_credentials")
    if not verify_password(password, user.hashed_password):
        raise UnauthorizedError("Invalid email or password", code="invalid_credentials")
    if not user.is_email_verified:
        raise ForbiddenError("Please verify your email before logging in", code="email_not_verified")
    if not user.is_active:
        raise ForbiddenError("This account is disabled", code="account_disabled")
    tokens = _start_session(db, user, user_agent, ip)
    user.last_login_at = _now()
    db.commit()
    return tokens


def refresh(db: Session, refresh_token: str, user_agent: str | None, ip: str | None) -> TokenResponse:
    try:
        payload = decode_token(refresh_token, "refresh")
    except TokenError:
        raise UnauthorizedError("Invalid refresh token", code="invalid_token") from None
    session = token_repo.get_session_for_update(db, payload["jti"])
    if session is None:
        raise UnauthorizedError("Invalid refresh token", code="invalid_token")
    if session.revoked_at is not None:
        # A rotated/revoked token was presented again => assume theft, kill the whole family.
        token_repo.revoke_family(db, session.family_id)
        db.commit()
        raise UnauthorizedError("Refresh token reuse detected; please log in again", code="token_reuse")
    if _aware(session.expires_at) <= _now():
        raise UnauthorizedError("Refresh token expired", code="token_expired")
    user = user_repo.get_by_id(db, session.user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("Account unavailable", code="invalid_token")
    session.revoked_at = _now()
    tokens = _start_session(db, user, user_agent, ip, family_id=session.family_id)
    db.commit()
    return tokens


def logout(db: Session, refresh_token: str) -> None:
    """Idempotent: revokes the session family of the given refresh token."""
    try:
        payload = decode_token(refresh_token, "refresh")
    except TokenError:
        return
    session = token_repo.get_session_for_update(db, payload["jti"])
    if session is not None:
        token_repo.revoke_family(db, session.family_id)
        db.commit()


def logout_all(db: Session, user: User) -> None:
    token_repo.revoke_user_sessions(db, user.id)
    db.commit()


# ---------------------------------------------------------------- password reset
def forgot_password(db: Session, email: str, outbox: list[Email]) -> None:
    """Issue a 6-digit password reset OTP (5 min expiry). Always succeeds from caller's view."""
    normalized_email = email.lower()
    check_rate_limit(f"forgot:email:{normalized_email}", 5, 3600)
    user = user_repo.get_by_email(db, normalized_email)
    if user is None or not user.is_active or not user.is_email_verified:
        return
    last = token_repo.latest_reset_token(db, user.id)
    if last and (_now() - _aware(last.created_at)).total_seconds() < settings.EMAIL_RESEND_COOLDOWN_SECONDS:
        return
    token_repo.invalidate_reset_tokens(db, user.id)
    otp = generate_otp(6)
    otp_minutes = settings.PASSWORD_RESET_OTP_EXPIRE_MINUTES
    db.add(PasswordResetToken(
        user_id=user.id,
        token_hash=hash_token(f"reset-otp:{user.id}:{otp}"),
        attempts=0,
        expires_at=_now() + timedelta(minutes=otp_minutes),
    ))
    outbox.append(templates.password_reset_email(user.email, _name(user), otp, otp_minutes))
    db.commit()


def verify_reset_otp(db: Session, email: str, otp: str) -> str:
    """Verify a 6-digit password reset OTP and issue a single-use reset authorization token."""
    normalized_email = email.lower()
    check_rate_limit(f"verify:reset-otp:{normalized_email}", 10, 900)
    bad = AppError(INVALID_CODE, code="invalid_code", status_code=400)
    user = user_repo.get_by_email(db, normalized_email)
    if user is None or not user.is_active or not user.is_email_verified:
        raise bad
    token = token_repo.latest_active_reset_otp(db, user.id)
    if token is None or _aware(token.expires_at) <= _now() or token.attempts >= settings.OTP_MAX_ATTEMPTS:
        raise bad
    if not constant_time_equal(token.token_hash, hash_token(f"reset-otp:{user.id}:{otp}")):
        token.attempts += 1
        db.commit()
        raise bad
    raw_reset_token = generate_secure_token(32)
    token.verified_at = _now()
    token.reset_token_hash = hash_token(raw_reset_token)
    token.expires_at = _now() + timedelta(minutes=15)
    db.commit()
    return raw_reset_token


def _valid_reset_token(db: Session, raw: str) -> PasswordResetToken:
    token = token_repo.get_reset_by_reset_token_hash(db, hash_token(raw))
    if (
        token is None
        or token.verified_at is None
        or token.used_at is not None
        or _aware(token.expires_at) <= _now()
    ):
        raise AppError(INVALID_RESET, code="invalid_token", status_code=400)
    return token


def verify_reset_token(db: Session, raw: str) -> None:
    _valid_reset_token(db, raw)


def assert_password_not_reused(db: Session, user: User, new_password: str) -> None:
    hashes = [user.hashed_password, *token_repo.recent_password_hashes(db, user.id, settings.PASSWORD_HISTORY_LIMIT)]
    if any(verify_password(new_password, h) for h in hashes):
        raise ValidationFailedError(
            "You cannot reuse a recent password",
            details=[{"field": "new_password", "message": "You cannot reuse a recent password"}])


def set_password(db: Session, user: User, new_password: str) -> None:
    """Archive the old hash, store the new one. Caller commits."""
    db.add(PasswordHistory(user_id=user.id, hashed_password=user.hashed_password))
    user.hashed_password = hash_password(new_password)
    user.password_changed_at = _now()
    db.flush()
    token_repo.prune_password_history(db, user.id, settings.PASSWORD_HISTORY_LIMIT)


def reset_password(db: Session, raw_token: str, new_password: str, outbox: list[Email]) -> None:
    token = _valid_reset_token(db, raw_token)
    user = user_repo.get_by_id(db, token.user_id)
    if user is None:
        raise AppError(INVALID_RESET, code="invalid_token", status_code=400)
    assert_password_not_reused(db, user, new_password)
    set_password(db, user, new_password)
    token_repo.invalidate_reset_tokens(db, user.id)
    token_repo.revoke_user_sessions(db, user.id)
    outbox.append(templates.password_changed_notice(user.email, _name(user)))
    db.commit()
