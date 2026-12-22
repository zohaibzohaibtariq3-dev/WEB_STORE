"""Application exceptions. Services raise these; handlers turn them into JSON."""
from typing import Any


class AppError(Exception):
    status_code = 400
    code = "bad_request"

    def __init__(self, message: str, *, details: Any | None = None,
                 code: str | None = None, status_code: int | None = None,
                 headers: dict[str, str] | None = None):
        super().__init__(message)
        self.message = message
        self.details = details
        self.headers = headers
        if code:
            self.code = code
        if status_code:
            self.status_code = status_code


class NotFoundError(AppError):
    status_code, code = 404, "not_found"


class ConflictError(AppError):
    status_code, code = 409, "conflict"


class UnauthorizedError(AppError):
    status_code, code = 401, "unauthorized"


class ForbiddenError(AppError):
    status_code, code = 403, "forbidden"


class ValidationFailedError(AppError):
    status_code, code = 422, "validation_error"


class UnsupportedMediaTypeError(ValidationFailedError):
    status_code, code = 415, "unsupported_media_type"


class RateLimitError(AppError):
    status_code, code = 429, "rate_limited"

    def __init__(self, message: str = "Too many requests", *, retry_after: int = 60):
        super().__init__(message, headers={"Retry-After": str(max(1, int(retry_after)))})


class PayloadTooLargeError(AppError):
    status_code, code = 413, "payload_too_large"
