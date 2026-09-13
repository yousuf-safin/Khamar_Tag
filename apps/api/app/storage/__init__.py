"""Photo storage behind a protocol, so S3 is a swap and not a rewrite."""

from app.storage.base import StorageBackend, StoredFile
from app.storage.local import LocalStorage
from app.storage.s3 import S3Storage, get_storage

__all__ = ["LocalStorage", "S3Storage", "StorageBackend", "StoredFile", "get_storage"]
