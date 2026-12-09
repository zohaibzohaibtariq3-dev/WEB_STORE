from datetime import datetime

from pydantic import Field

from app.schemas.auth import PHONE_RE
from app.schemas.base import ORMModel, StrictRequest
from pydantic import field_validator


class AddressBase(StrictRequest):
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    company_name: str | None = Field(default=None, max_length=120)
    street_address: str = Field(min_length=1, max_length=255)
    apartment: str | None = Field(default=None, max_length=120)
    city: str = Field(min_length=1, max_length=120)
    state: str | None = Field(default=None, max_length=120)
    country_id: int = Field(gt=0)
    postal_code: str = Field(min_length=2, max_length=20)
    phone_number: str

    @field_validator("phone_number")
    @classmethod
    def _phone(cls, v):
        if not PHONE_RE.match(v):
            raise ValueError("Invalid phone number format")
        return v


class AddressCreate(AddressBase):
    is_default: bool = False


class AddressUpdate(StrictRequest):
    first_name: str | None = Field(default=None, min_length=1, max_length=80)
    last_name: str | None = Field(default=None, min_length=1, max_length=80)
    company_name: str | None = Field(default=None, max_length=120)
    street_address: str | None = Field(default=None, min_length=1, max_length=255)
    apartment: str | None = Field(default=None, max_length=120)
    city: str | None = Field(default=None, min_length=1, max_length=120)
    state: str | None = Field(default=None, max_length=120)
    country_id: int | None = Field(default=None, gt=0)
    postal_code: str | None = Field(default=None, min_length=2, max_length=20)
    phone_number: str | None = None
    is_default: bool | None = None


class AddressRead(ORMModel, AddressBase):
    id: int
    is_default: bool
    created_at: datetime
