from datetime import datetime, timezone

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.models import EmailVerificationToken, PasswordHistory, PasswordResetToken, UserSession
from app.models.enums import VerificationPurpose


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ---- email OTP tokens ----
def latest_email_token(db: Session, user_id: int, purpose: VerificationPurpose) -> EmailVerificationToken | None:
    return db.scalar(select(EmailVerificationToken).where(
        EmailVerificationToken.user_id == user_id, EmailVerificationToken.purpose == purpose,
        EmailVerificationToken.consumed_at.is_(None)).order_by(EmailVerificationToken.id.desc()).limit(1))


def latest_email_token_any(db: Session, user_id: int, purpose: VerificationPurpose) -> EmailVerificationToken | None:
    return db.scalar(select(EmailVerificationToken).where(
        EmailVerificationToken.user_id == user_id, EmailVerificationToken.purpose == purpose
    ).order_by(EmailVerificationToken.id.desc()).limit(1))


def consume_all_email_tokens(db: Session, user_id: int, purpose: VerificationPurpose) -> None:
    db.execute(update(EmailVerificationToken).where(
        EmailVerificationToken.user_id == user_id, EmailVerificationToken.purpose == purpose,
        EmailVerificationToken.consumed_at.is_(None)).values(consumed_at=_now()))


# ---- password reset tokens ----
def get_reset_by_hash(db: Session, token_hash: str) -> PasswordResetToken | None:
    return db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash))


def get_reset_by_reset_token_hash(db: Session, reset_token_hash: str) -> PasswordResetToken | None:
    return db.scalar(select(PasswordResetToken).where(PasswordResetToken.reset_token_hash == reset_token_hash))


def latest_reset_token(db: Session, user_id: int) -> PasswordResetToken | None:
    return db.scalar(select(PasswordResetToken).where(PasswordResetToken.user_id == user_id)
                     .order_by(PasswordResetToken.id.desc()).limit(1))


def latest_active_reset_otp(db: Session, user_id: int) -> PasswordResetToken | None:
    return db.scalar(select(PasswordResetToken).where(
        PasswordResetToken.user_id == user_id,
        PasswordResetToken.used_at.is_(None),
        PasswordResetToken.verified_at.is_(None),
    ).order_by(PasswordResetToken.id.desc()).limit(1))


def invalidate_reset_tokens(db: Session, user_id: int) -> None:
    db.execute(update(PasswordResetToken).where(
        PasswordResetToken.user_id == user_id, PasswordResetToken.used_at.is_(None)).values(used_at=_now()))


# ---- sessions (refresh tokens) ----
def get_session_for_update(db: Session, jti: str) -> UserSession | None:
    return db.scalar(select(UserSession).where(UserSession.refresh_jti == jti).with_for_update())


def family_active(db: Session, family_id: str) -> bool:
    return db.scalar(select(UserSession.id).where(
        UserSession.family_id == family_id, UserSession.revoked_at.is_(None),
        UserSession.expires_at > _now()).limit(1)) is not None


def revoke_family(db: Session, family_id: str) -> None:
    db.execute(update(UserSession).where(
        UserSession.family_id == family_id, UserSession.revoked_at.is_(None)).values(revoked_at=_now()))


def revoke_user_sessions(db: Session, user_id: int, except_family: str | None = None) -> None:
    stmt = update(UserSession).where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
    if except_family:
        stmt = stmt.where(UserSession.family_id != except_family)
    db.execute(stmt.values(revoked_at=_now()))


def active_sessions(db: Session, user_id: int) -> list[UserSession]:
    return list(db.scalars(select(UserSession).where(
        UserSession.user_id == user_id, UserSession.revoked_at.is_(None),
        UserSession.expires_at > _now()).order_by(UserSession.id.desc())))


# ---- password history ----
def recent_password_hashes(db: Session, user_id: int, limit: int) -> list[str]:
    return list(db.scalars(select(PasswordHistory.hashed_password).where(
        PasswordHistory.user_id == user_id).order_by(PasswordHistory.id.desc()).limit(limit)))


def prune_password_history(db: Session, user_id: int, keep: int) -> None:
    keep_ids = select(PasswordHistory.id).where(PasswordHistory.user_id == user_id).order_by(
        PasswordHistory.id.desc()).limit(keep)
    db.execute(delete(PasswordHistory).where(
        PasswordHistory.user_id == user_id, PasswordHistory.id.not_in(keep_ids)))
