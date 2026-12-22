"""Profile management for the authenticated user."""
import secrets
from datetime import datetime, timezone

from fastapi import UploadFile
from sqlalchemy import delete, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.emails import templates
from app.emails.sender import Email
from app.models import Address, Cart, NewsletterSubscriber, Notification, User, Wishlist
from app.models.enums import SubscriptionStatus, VerificationPurpose
from app.repositories import country_repo, token_repo, user_repo
from app.schemas.user import UserUpdate
from app.services import auth_service
from app.services.storage import get_storage, safe_delete
from app.utils.exceptions import ConflictError, UnauthorizedError, ValidationFailedError
from app.utils.phone import normalize_phone
from app.utils.uploads import read_image_upload


def _now() -> datetime:
    return datetime.now(timezone.utc)


def update_profile(db: Session, user: User, data: UserUpdate) -> User:
    changes = data.model_dump(exclude_unset=True)
    if "username" in changes and changes["username"] is not None:
        other = user_repo.get_by_username(db, changes["username"])
        if other is not None and other.id != user.id:
            raise ConflictError("Username already taken", code="username_taken")
        user.username = changes["username"]
    for field in ("first_name", "last_name", "brand_name"):
        if field in changes:
            setattr(user, field, changes[field])

    country = user.country
    if changes.get("country_id") is not None:
        country = country_repo.get_country(db, changes["country_id"])
        if country is None:
            raise ValidationFailedError("Invalid country",
                                        details=[{"field": "country_id", "message": "Unknown country"}])
    if "phone_number" in changes or changes.get("country_id") is not None:
        phone = changes.get("phone_number", user.phone_number)
        if phone is not None:
            if country is None:
                raise ValidationFailedError("Select a country before setting a phone number",
                                            details=[{"field": "country_id", "message": "Country required"}])
            user.phone_number = normalize_phone(phone, country.iso2)  # also re-validates on country change
        elif "phone_number" in changes:
            user.phone_number = None
        if country is not None:
            user.country_id = country.id
    db.commit()
    db.refresh(user)
    return user


# ---------------------------------------------------------------- email change
def request_email_change(db: Session, user: User, new_email: str, password: str, outbox: list[Email]) -> None:
    new_email = new_email.lower()
    if not verify_password(password, user.hashed_password):
        raise UnauthorizedError("Incorrect password", code="invalid_credentials")
    if new_email == user.email:
        raise ValidationFailedError("New email is the same as the current one",
                                    details=[{"field": "new_email", "message": "Same as current email"}])
    if user_repo.get_by_email(db, new_email):
        raise ConflictError("Email already registered", code="email_exists")
    user.pending_email = new_email
    auth_service.issue_email_code(db, user, VerificationPurpose.EMAIL_CHANGE, new_email, outbox,
                                  raise_on_cooldown=True)
    db.commit()


def confirm_email_change(db: Session, user: User, code: str, outbox: list[Email]) -> User:
    token = auth_service.check_email_code(
        db, token_repo.latest_email_token(db, user.id, VerificationPurpose.EMAIL_CHANGE), code)
    new_email = token.target_email
    if user.pending_email != new_email:
        raise ValidationFailedError("No pending email change")
    if user_repo.get_by_email(db, new_email):
        raise ConflictError("Email already registered", code="email_exists")
    old_email = user.email
    token.consumed_at = _now()
    user.email = new_email
    user.pending_email = None
    user.is_email_verified = True
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError("Email already registered", code="email_exists") from None
    outbox.append(templates.email_changed_notice(old_email, user.first_name or user.username, new_email))
    db.refresh(user)
    return user


# ---------------------------------------------------------------- password
def change_password(db: Session, user: User, current: str, new: str, keep_family: str | None,
                    outbox: list[Email]) -> None:
    if not verify_password(current, user.hashed_password):
        raise UnauthorizedError("Current password is incorrect", code="invalid_credentials")
    auth_service.assert_password_not_reused(db, user, new)
    auth_service.set_password(db, user, new)
    token_repo.revoke_user_sessions(db, user.id, except_family=keep_family)  # other devices are signed out
    outbox.append(templates.password_changed_notice(user.email, user.first_name or user.username))
    db.commit()


# ---------------------------------------------------------------- profile picture
def set_profile_picture(db: Session, user: User, file: UploadFile) -> User:
    data, _content_type, ext = read_image_upload(file)
    stored = get_storage().save(data, "avatars", ext)
    old = user.profile_picture_public_id
    old_url = user.profile_picture_url
    user.profile_picture_url = stored.url
    user.profile_picture_public_id = stored.public_id
    try:
        db.commit()
    except Exception:
        db.rollback()
        safe_delete(stored.public_id, stored.url)
        raise
    safe_delete(old, old_url)
    db.refresh(user)
    return user


def remove_profile_picture(db: Session, user: User) -> User:
    old = user.profile_picture_public_id
    old_url = user.profile_picture_url
    user.profile_picture_url = None
    user.profile_picture_public_id = None
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    safe_delete(old, old_url)
    db.refresh(user)
    return user


# ---------------------------------------------------------------- delete account
def delete_account(db: Session, user: User, password: str) -> None:
    """Soft delete + anonymise: order/payment history must stay intact for accounting."""
    if not verify_password(password, user.hashed_password):
        raise UnauthorizedError("Incorrect password", code="invalid_credentials")
    old_picture = user.profile_picture_public_id
    old_picture_url = user.profile_picture_url
    token_repo.revoke_user_sessions(db, user.id)
    for model in (Address, Cart, Wishlist, Notification):
        db.execute(delete(model).where(model.user_id == user.id))
    db.execute(update(NewsletterSubscriber).where(NewsletterSubscriber.email == user.email.lower()).values(
        status="unsubscribed", unsubscribed_at=_now()))
    user.email = f"deleted-{user.id}@deleted.invalid"
    user.username = f"deleted_{user.id}"
    user.first_name = user.last_name = user.brand_name = user.phone_number = None
    user.pending_email = None
    user.profile_picture_url = user.profile_picture_public_id = None
    user.hashed_password = hash_password(secrets.token_urlsafe(48))  # random => account unusable
    user.is_active = False
    user.deleted_at = _now()
    db.commit()
    safe_delete(old_picture, old_picture_url)
