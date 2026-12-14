import re
from typing import Annotated

from pydantic import AliasChoices, BaseModel, EmailStr, Field, field_validator, model_validator

from app.models.enums import AccountType
from app.schemas.base import StrictRequest

PHONE_RE = re.compile(r"^\+?[0-9][0-9\s\-()]{6,19}$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.]{3,30}$")

Password = Annotated[str, Field(min_length=8, max_length=128)]


def validate_password_strength(v: str) -> str:
    if not (re.search(r"[a-z]", v) and re.search(r"[A-Z]", v) and re.search(r"\d", v)):
        raise ValueError("Password must contain upper-case, lower-case and a digit")
    return v


class RegisterRequest(StrictRequest):
    email: EmailStr
    username: str
    brand_name: str = Field(min_length=1, max_length=120)
    account_type: AccountType = AccountType.PERSONAL
    country_id: int = Field(gt=0)
    phone_number: str
    password: Password
    confirm_password: str
    first_name: str | None = Field(default=None, max_length=80)
    last_name: str | None = Field(default=None, max_length=80)

    model_config = {**StrictRequest.model_config, "json_schema_extra": {"example": {
        "email": "amina@example.com", "username": "amina_k", "brand_name": "Amina Wear",
        "account_type": "personal", "country_id": 1, "phone_number": "+923001234567",
        "password": "Str0ngPass", "confirm_password": "Str0ngPass"}}}

    @field_validator("email")
    @classmethod
    def _lower_email(cls, v: str) -> str:
        return v.lower()

    @field_validator("username")
    @classmethod
    def _username(cls, v: str) -> str:
        if not USERNAME_RE.match(v):
            raise ValueError("Username must be 3-30 chars: letters, digits, underscore or dot")
        return v

    @field_validator("phone_number")
    @classmethod
    def _phone(cls, v: str) -> str:
        if not PHONE_RE.match(v):
            raise ValueError("Invalid phone number format")
        return v

    @field_validator("password")
    @classmethod
    def _strength(cls, v: str) -> str:
        return validate_password_strength(v)

    @model_validator(mode="after")
    def _match(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class VerifyEmailRequest(StrictRequest):
    email: EmailStr
    code: str = Field(pattern=r"^\d{6}$")

    @field_validator("email")
    @classmethod
    def _lower_email(cls, v: str) -> str:
        return v.lower()


class ResendVerificationRequest(StrictRequest):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def _lower_email(cls, v: str) -> str:
        return v.lower()


class LoginRequest(StrictRequest):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(StrictRequest):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="Access token lifetime in seconds")


class ForgotPasswordRequest(StrictRequest):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def _lower_email(cls, v: str) -> str:
        return v.lower()


class VerifyResetOtpRequest(StrictRequest):
    email: EmailStr
    otp: str = Field(pattern=r"^\d{6}$")

    @field_validator("email")
    @classmethod
    def _lower_email(cls, v: str) -> str:
        return v.lower()


class VerifyResetOtpResponse(BaseModel):
    message: str
    reset_token: str


class VerifyResetTokenRequest(StrictRequest):
    token: str


class ResetPasswordRequest(StrictRequest):
    token: str = Field(
        min_length=16,
        max_length=256,
        validation_alias=AliasChoices("reset_token", "token"),
    )
    new_password: Password
    confirm_password: str

    @field_validator("new_password")
    @classmethod
    def _strength(cls, v: str) -> str:
        return validate_password_strength(v)

    @model_validator(mode="after")
    def _match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class ChangePasswordRequest(StrictRequest):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: Password
    confirm_password: str

    @field_validator("new_password")
    @classmethod
    def _strength(cls, v: str) -> str:
        return validate_password_strength(v)

    @model_validator(mode="after")
    def _match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        if self.new_password == self.current_password:
            raise ValueError("New password must differ from the current password")
        return self


class RegisterResponse(BaseModel):
    message: str
    email: EmailStr
