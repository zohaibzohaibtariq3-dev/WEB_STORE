"""Local image storage with safe validation.

Cloudinary is NOT implemented here. To switch later, replace save_image/delete_image
with a Cloudinary-backed version that keeps the same signatures.
"""
import os
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "uploads"))
MAX_BYTES = int(os.getenv("MAX_UPLOAD_MB", "5")) * 1024 * 1024
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}


def _sniff(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


def save_image(file: UploadFile, folder: str) -> str:
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only JPEG, PNG or WebP images are allowed")
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, f"Image exceeds {MAX_BYTES // (1024 * 1024)} MB")
    ext = _sniff(data)
    if ext is None:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "File content is not a valid image")
    dest_dir = UPLOAD_DIR / folder
    dest_dir.mkdir(parents=True, exist_ok=True)
    name = f"{uuid4().hex}{ext}"
    (dest_dir / name).write_bytes(data)
    return f"/uploads/{folder}/{name}"


def delete_image(url: str | None) -> None:
    if not url or not url.startswith("/uploads/"):
        return
    root = UPLOAD_DIR.resolve()
    path = (UPLOAD_DIR / url[len("/uploads/"):]).resolve()
    if root in path.parents:
        path.unlink(missing_ok=True)
