"""File storage abstraction: local disk (default) or Cloudinary when credentials are configured."""
import logging
import re
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from urllib.parse import unquote, urlparse

from fastapi import UploadFile

from app.core.config import settings
from app.utils.uploads import read_image_upload

logger = logging.getLogger("app.storage")

CLOUDINARY_TIMEOUT_SECONDS = 60


class StorageError(RuntimeError):
    """Raised when the configured remote storage backend fails to store an asset."""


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
        try:
            res = cloudinary.uploader.upload(data, folder=f"afriva/{folder}", resource_type="image",
                                             timeout=CLOUDINARY_TIMEOUT_SECONDS)
        except Exception as exc:
            logger.exception("Cloudinary upload failed")
            raise StorageError("Cloudinary upload failed") from exc
        secure_url, public_id = res.get("secure_url"), res.get("public_id")
        if not secure_url or not public_id:
            raise StorageError("Cloudinary response did not include an image URL")
        return StoredFile(url=secure_url, public_id=public_id)

    def delete(self, public_id: str) -> None:
        import cloudinary.uploader
        response = cloudinary.uploader.destroy(public_id, resource_type="image", timeout=CLOUDINARY_TIMEOUT_SECONDS)
        if response.get("result") not in {"ok", "not found"}:
            raise StorageError("Cloudinary did not confirm image deletion")


def get_storage() -> StorageBackend:
    return CloudinaryStorage() if settings.cloudinary_configured else LocalStorage()


def _backend_for_url(url: str | None) -> StorageBackend | None:
    if not url:
        return None
    host = (urlparse(url).hostname or "").lower()
    if host == "res.cloudinary.com" or host.endswith(".res.cloudinary.com"):
        return CloudinaryStorage()
    return LocalStorage()


def safe_delete(public_id: str | None, url: str | None = None) -> None:
    if not public_id:
        return
    try:
        storage = _backend_for_url(url) or get_storage()
        storage.delete(public_id)
    except Exception:
        logger.exception("Failed to delete stored file")


def prepare_image_asset(file: UploadFile) -> tuple[bytes, str]:
    """Read and validate an uploaded image without storing it yet."""
    data, _content_type, ext = read_image_upload(file)
    return data, ext


def save_prepared_image(prepared: tuple[bytes, str], folder: str) -> StoredFile:
    data, ext = prepared
    try:
        return get_storage().save(data, folder, ext)
    except StorageError:
        raise
    except Exception as exc:
        logger.exception("Image storage upload failed")
        raise StorageError("Image storage upload failed") from exc


def save_image_asset(file: UploadFile, folder: str) -> StoredFile:
    return save_prepared_image(prepare_image_asset(file), folder)


def save_image(file: UploadFile, folder: str) -> str:
    """Compatibility wrapper for callers that only need a public URL."""
    return save_image_asset(file, folder).url


def _cloudinary_id_from_url(url: str) -> str | None:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if host != "res.cloudinary.com" and not host.endswith(".res.cloudinary.com"):
        return None
    parts = [unquote(part) for part in parsed.path.split("/") if part]
    try:
        upload_index = parts.index("upload")
    except ValueError:
        return None
    asset_parts = parts[upload_index + 1:]
    version_index = next((i for i, part in enumerate(asset_parts) if re.fullmatch(r"v\d+", part)), None)
    if version_index is not None:
        asset_parts = asset_parts[version_index + 1:]
    elif asset_parts and "," in asset_parts[0]:
        # The SDK emits versioned URLs. Without a version, only skip the single
        # leading transformation segment; more complex legacy URLs are ambiguous.
        asset_parts = asset_parts[1:]
    if not asset_parts:
        return None
    asset_parts[-1] = asset_parts[-1].rsplit(".", 1)[0]
    public_id = "/".join(asset_parts)
    return public_id or None


def delete_image(url: str | None, public_id: str | None = None) -> None:
    if not url:
        return
    backend = _backend_for_url(url)
    if backend is None:
        return
    if isinstance(backend, CloudinaryStorage):
        asset_id = public_id or _cloudinary_id_from_url(url)
        if not asset_id:
            logger.warning("Could not extract Cloudinary public ID from URL")
            return
        try:
            backend.delete(asset_id)
        except Exception:
            logger.exception("Failed to delete stored image")
        return
    if public_id:
        safe_delete(public_id, url)
        return
    path_parts = [unquote(part) for part in urlparse(url).path.split("/") if part]
    if len(path_parts) > 1 and path_parts[0] == "uploads":
        safe_delete("/".join(path_parts[1:]), url)
        return
    from app.utils.storage import delete_image as delete_local_image
    delete_local_image(url)
