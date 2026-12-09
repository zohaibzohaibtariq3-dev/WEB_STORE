"""File storage abstraction: local disk (default) or Cloudinary when credentials are configured."""
import logging
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from app.core.config import settings

logger = logging.getLogger("app.storage")


@dataclass
class StoredFile:
    url: str
    public_id: str


class StorageBackend(Protocol):
    def save(self, data: bytes, folder: str, ext: str) -> StoredFile: ...
    def delete(self, public_id: str) -> None: ...


class LocalStorage:
    def __init__(self) -> None:
        self.root = Path(settings.UPLOAD_DIR).resolve()

    def save(self, data: bytes, folder: str, ext: str) -> StoredFile:
        rel = f"{folder}/{uuid.uuid4().hex}{ext}"
        target = (self.root / rel).resolve()
        if self.root not in target.parents:  # path traversal guard
            raise ValueError("Invalid storage path")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return StoredFile(url=f"{settings.BACKEND_URL.rstrip('/')}/uploads/{rel}", public_id=rel)

    def delete(self, public_id: str) -> None:
        target = (self.root / public_id).resolve()
        if self.root in target.parents and target.is_file():
            target.unlink()


class CloudinaryStorage:
    """Needs real Cloudinary credentials. Not exercised against the live service in this repo's tests."""
    def __init__(self) -> None:
        import cloudinary
        cloudinary.config(cloud_name=settings.CLOUDINARY_CLOUD_NAME, api_key=settings.CLOUDINARY_API_KEY,
                          api_secret=settings.CLOUDINARY_API_SECRET, secure=True)

    def save(self, data: bytes, folder: str, ext: str) -> StoredFile:
        import cloudinary.uploader
        res = cloudinary.uploader.upload(data, folder=f"afriva/{folder}", resource_type="image")
        return StoredFile(url=res["secure_url"], public_id=res["public_id"])

    def delete(self, public_id: str) -> None:
        import cloudinary.uploader
        cloudinary.uploader.destroy(public_id, resource_type="image")


def get_storage() -> StorageBackend:
    return CloudinaryStorage() if settings.cloudinary_configured else LocalStorage()


def safe_delete(public_id: str | None) -> None:
    if not public_id:
        return
    try:
        get_storage().delete(public_id)
    except Exception:
        logger.exception("Failed to delete stored file %s", public_id)
