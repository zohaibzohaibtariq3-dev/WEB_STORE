from fastapi import APIRouter, BackgroundTasks, File, UploadFile

from app.core.dependencies import CurrentFamily, CurrentUser, DBSession
from app.emails.sender import Email, send_email
from app.repositories import token_repo
from app.schemas.common import ErrorResponse, MessageResponse
from app.schemas.user import (DeleteAccountRequest, EmailChangeConfirm, EmailChangeRequest, SessionRead,
                              UserRead, UserUpdate)
from app.schemas.auth import ChangePasswordRequest
from app.services import auth_service, user_service

router = APIRouter(prefix="/users", tags=["Users & Profile"])
AUTH = {401: {"model": ErrorResponse}}


def _enqueue(background: BackgroundTasks, outbox: list[Email]) -> None:
    for message in outbox:
        background.add_task(send_email, message)


@router.get("/me", response_model=UserRead, responses=AUTH, summary="Get my profile")
def get_me(user: CurrentUser):
    return user


@router.patch("/me", response_model=UserRead, responses={**AUTH, 409: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
              summary="Update name, username, brand, phone or country")
def update_me(data: UserUpdate, user: CurrentUser, db: DBSession):
    return user_service.update_profile(db, user, data)


@router.post("/me/email-change", response_model=MessageResponse, responses={**AUTH, 409: {"model": ErrorResponse}, 429: {"model": ErrorResponse}},
             summary="Start an email change: sends a code to the NEW address")
def request_email_change(data: EmailChangeRequest, user: CurrentUser, db: DBSession, background: BackgroundTasks):
    outbox: list[Email] = []
    user_service.request_email_change(db, user, data.new_email, data.password, outbox)
    _enqueue(background, outbox)
    return MessageResponse(message="A verification code was sent to your new email address.")


@router.post("/me/email-change/confirm", response_model=UserRead, responses={**AUTH, 400: {"model": ErrorResponse}},
             summary="Confirm the email change with the emailed code")
def confirm_email_change(data: EmailChangeConfirm, user: CurrentUser, db: DBSession, background: BackgroundTasks):
    outbox: list[Email] = []
    updated = user_service.confirm_email_change(db, user, data.code, outbox)
    _enqueue(background, outbox)
    return updated


@router.post("/me/change-password", response_model=MessageResponse, responses={**AUTH, 422: {"model": ErrorResponse}},
             summary="Change password (signs out all OTHER devices)")
def change_password(data: ChangePasswordRequest, user: CurrentUser, family: CurrentFamily, db: DBSession,
                    background: BackgroundTasks):
    outbox: list[Email] = []
    user_service.change_password(db, user, data.current_password, data.new_password, family, outbox)
    _enqueue(background, outbox)
    return MessageResponse(message="Password changed")


@router.post("/me/profile-picture", response_model=UserRead,
             responses={**AUTH, 413: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
             summary="Upload a profile picture (JPEG/PNG/WebP, max 5 MB)")
def upload_profile_picture(user: CurrentUser, db: DBSession, file: UploadFile = File(...)):
    return user_service.set_profile_picture(db, user, file)


@router.delete("/me/profile-picture", response_model=UserRead, responses=AUTH, summary="Remove profile picture")
def delete_profile_picture(user: CurrentUser, db: DBSession):
    return user_service.remove_profile_picture(db, user)


@router.get("/me/sessions", response_model=list[SessionRead], responses=AUTH, summary="My active sessions")
def my_sessions(user: CurrentUser, db: DBSession):
    return token_repo.active_sessions(db, user.id)


@router.post("/me/logout-all", response_model=MessageResponse, responses=AUTH, summary="Log out from all devices")
def logout_all(user: CurrentUser, db: DBSession):
    auth_service.logout_all(db, user)
    return MessageResponse(message="Logged out from all sessions")


@router.delete("/me", response_model=MessageResponse, responses={**AUTH},
               summary="Delete my account (requires password)",
               description="Soft delete: personal data is anonymised, order history is retained for accounting.")
def delete_me(data: DeleteAccountRequest, user: CurrentUser, db: DBSession):
    user_service.delete_account(db, user, data.password)
    return MessageResponse(message="Account deleted")
