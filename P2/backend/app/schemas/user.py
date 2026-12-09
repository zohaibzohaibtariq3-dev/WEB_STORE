from datetime import datetime

from pydantic import EmailStr, Field, field_validator

from app.models.enums import AccountType
from app.schemas.auth import PHONE_RE, USERNAME_RE
from app.schemas.base import ORMModel, StrictRequest


class CountryRead(ORMModel):
    id: int
    name: str
    iso2: str
    iso3: str | None
    dial_code: str | None


class UserRead(ORMModel):
    """Never includes password hash, tokens or internal flags."""
    id: int
    email: EmailStr
    username: str
    brand_name: str | None
    first_name: str | None
    last_name: str | None
    account_type: AccountType
    country_id: int | None
    phone_number: str | None
    profile_picture_url: str | None
    is_email_verified: bool
    role: str
    created_at: datetime

    @field_validator("role", mode="before")
    @classmethod
    def _role_name(cls, v):
        return getattr(v, "name", v)


class UserUpdate(StrictRequest):
    first_name: str | None = Field(default=None, max_length=80)
    last_name: str | None = Field(default=None, max_length=80)
    username: str | None = None
    brand_name: str | None = Field(default=None, max_length=120)
    phone_number: str | None = None
    country_id: int | None = Field(default=None, gt=0)

    @field_validator("username")
    @classmethod
    def _username(cls, v):
        if v is not None and not USERNAME_RE.match(v):
            raise ValueError("Username must be 3-30 chars: letters, digits, underscore or dot")
        return v

    @field_validator("phone_number")
    @classmethod
    def _phone(cls, v):
        if v is not None and not PHONE_RE.match(v):
            raise ValueError("Invalid phone number format")
        return v


class EmailChangeRequest(StrictRequest):
    new_email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class EmailChangeConfirm(StrictRequest):
    code: str = Field(pattern=r"^\d{6}$")


class DeleteAccountRequest(StrictRequest):
    password: str = Field(min_length=1, max_length=128)


class SessionRead(ORMModel):
    id: int
    user_agent: str | None
    ip_address: str | None
    created_at: datetime
    expires_at: datetime
