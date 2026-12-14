from fastapi import APIRouter, BackgroundTasks, Depends, Request, status

from app.core.dependencies import CurrentUser, DBSession
from app.emails.sender import Email, send_email
from app.middleware.rate_limit import client_ip, rate_limit
from app.schemas.auth import (ForgotPasswordRequest, LoginRequest, RefreshRequest, RegisterRequest,
                              RegisterResponse, ResendVerificationRequest, ResetPasswordRequest,
                              TokenResponse, VerifyEmailRequest, VerifyResetOtpRequest,
                              VerifyResetOtpResponse, VerifyResetTokenRequest)
from app.schemas.common import ErrorResponse, MessageResponse
from app.schemas.user import UserRead
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])
ERR = {400: {"model": ErrorResponse}, 401: {"model": ErrorResponse}, 429: {"model": ErrorResponse}}


def _enqueue(background: BackgroundTasks, outbox: list[Email]) -> None:
    for message in outbox:
        background.add_task(send_email, message)


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(rate_limit("register", 10, 3600))],
             responses={409: {"model": ErrorResponse}, 422: {"model": ErrorResponse}, 429: {"model": ErrorResponse}},
             summary="Create an account and email a verification code")
def register(data: RegisterRequest, db: DBSession, background: BackgroundTasks):
    outbox: list[Email] = []
    user = auth_service.register(db, data, outbox)
    _enqueue(background, outbox)
    return RegisterResponse(message="Account created. Check your email for the verification code.", email=user.email)


@router.post("/verify-email", response_model=MessageResponse, responses=ERR,
             dependencies=[Depends(rate_limit("verify-email", 20, 900))],
             summary="Verify email with the 6-digit code and activate the account")
def verify_email(data: VerifyEmailRequest, db: DBSession):
    auth_service.verify_email(db, data.email, data.code)
    return MessageResponse(message="Email verified. You can now log in.")


@router.post("/resend-verification", response_model=MessageResponse, responses={429: {"model": ErrorResponse}},
             dependencies=[Depends(rate_limit("resend-verification", 5, 900))],
             summary="Resend the verification code",
             description="Always returns the same response so account existence is not revealed.")
def resend_verification(data: ResendVerificationRequest, db: DBSession, background: BackgroundTasks):
    outbox: list[Email] = []
    auth_service.resend_verification(db, data.email, outbox)
    _enqueue(background, outbox)
    return MessageResponse(message="If the account exists and is unverified, a new code has been sent.")


@router.post("/login", response_model=TokenResponse, responses={**ERR, 403: {"model": ErrorResponse}},
             dependencies=[Depends(rate_limit("login", 20, 900))], summary="Log in with email and password")
def login(data: LoginRequest, request: Request, db: DBSession):
    return auth_service.login(db, data.email, data.password, request.headers.get("user-agent"), client_ip(request))


@router.post("/refresh", response_model=TokenResponse, responses=ERR,
             dependencies=[Depends(rate_limit("refresh", 60, 60))],
             summary="Rotate the refresh token and get a new access token",
             description="The submitted refresh token is single-use. Re-using an old one revokes the whole session.")
def refresh(data: RefreshRequest, request: Request, db: DBSession):
    return auth_service.refresh(db, data.refresh_token, request.headers.get("user-agent"), client_ip(request))


@router.post("/logout", response_model=MessageResponse, summary="Log out this session (idempotent)")
def logout(data: RefreshRequest, db: DBSession):
    auth_service.logout(db, data.refresh_token)
    return MessageResponse(message="Logged out")


@router.post("/logout-all", response_model=MessageResponse, responses={401: {"model": ErrorResponse}},
             summary="Log out from all devices")
def logout_all(user: CurrentUser, db: DBSession):
    auth_service.logout_all(db, user)
    return MessageResponse(message="Logged out from all sessions")


@router.get("/me", response_model=UserRead, responses={401: {"model": ErrorResponse}},
            summary="Current authenticated user")
def me(user: CurrentUser):
    return user


@router.post("/forgot-password", response_model=MessageResponse, responses={429: {"model": ErrorResponse}},
             dependencies=[Depends(rate_limit("forgot-password", 10, 3600))],
             summary="Email a 6-digit password reset OTP",
             description="Always returns the same response. Calling it again resends a new OTP (60 s cooldown).")
def forgot_password(data: ForgotPasswordRequest, db: DBSession, background: BackgroundTasks):
    outbox: list[Email] = []
    auth_service.forgot_password(db, data.email, outbox)
    _enqueue(background, outbox)
    return MessageResponse(message="If an account exists for that email, a verification code has been sent.")


@router.post("/verify-reset-otp", response_model=VerifyResetOtpResponse, responses=ERR,
             dependencies=[Depends(rate_limit("verify-reset-otp", 20, 900))],
             summary="Verify the 6-digit password reset OTP")
def verify_reset_otp(data: VerifyResetOtpRequest, db: DBSession):
    reset_token = auth_service.verify_reset_otp(db, data.email, data.otp)
    return VerifyResetOtpResponse(message="Verification code verified.", reset_token=reset_token)


@router.post("/verify-reset-token", response_model=MessageResponse, responses={400: {"model": ErrorResponse}},
             dependencies=[Depends(rate_limit("verify-reset-token", 30, 900))],
             summary="Check that a reset authorization token is valid")
def verify_reset_token(data: VerifyResetTokenRequest, db: DBSession):
    auth_service.verify_reset_token(db, data.token)
    return MessageResponse(message="Token is valid")


@router.post("/reset-password", response_model=MessageResponse, responses={400: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
             dependencies=[Depends(rate_limit("reset-password", 10, 3600))],
             summary="Set a new password using a reset token")
def reset_password(data: ResetPasswordRequest, db: DBSession, background: BackgroundTasks):
    outbox: list[Email] = []
    auth_service.reset_password(db, data.token, data.new_password, outbox)
    _enqueue(background, outbox)
    return MessageResponse(message="Password updated. Please log in with your new password.")
