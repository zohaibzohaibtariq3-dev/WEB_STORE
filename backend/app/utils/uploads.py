"""Safe image upload handling: size limit + magic-byte sniffing (client content-type/filename ignored)."""
from fastapi import UploadFile

from app.core.config import settings
from app.utils.exceptions import PayloadTooLargeError, UnsupportedMediaTypeError, ValidationFailedError

EXT_BY_TYPE = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


def sniff_image_type(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def read_image_upload(file: UploadFile, max_mb: int | None = None) -> tuple[bytes, str, str]:
    """Returns (bytes, content_type, extension). Raises 413 / 422 on bad uploads."""
    limit = (max_mb or settings.MAX_UPLOAD_SIZE_MB) * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise PayloadTooLargeError(f"File exceeds the {max_mb or settings.MAX_UPLOAD_SIZE_MB} MB limit")
    if not data:
        raise ValidationFailedError("Uploaded file is empty")
    content_type = sniff_image_type(data)
    if content_type is None:
        raise UnsupportedMediaTypeError("Only JPEG, PNG or WebP images are allowed")
    return data, content_type, EXT_BY_TYPE[content_type]
