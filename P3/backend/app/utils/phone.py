import phonenumbers
from phonenumbers import PhoneNumberFormat

from app.utils.exceptions import ValidationFailedError


def _fail(message: str) -> ValidationFailedError:
    return ValidationFailedError(message, details=[{"field": "phone_number", "message": message}])


def normalize_phone(raw: str, iso2: str) -> str:
    """Validate `raw` as a real phone number of country `iso2`; return it in E.164 format."""
    try:
        number = phonenumbers.parse(raw, iso2.upper())
    except phonenumbers.NumberParseException:
        raise _fail("Invalid phone number") from None
    if not phonenumbers.is_valid_number(number):
        raise _fail("Phone number is not valid for the selected country")
    if phonenumbers.region_code_for_number(number) != iso2.upper():
        raise _fail("Phone number does not match the selected country")
    return phonenumbers.format_number(number, PhoneNumberFormat.E164)
