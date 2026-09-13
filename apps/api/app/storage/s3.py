"""S3 backend — stubbed until there is a reason to pay for it.

Left here so the shape of the swap is visible: implement these three methods,
add boto3, and change one line in `get_storage`.
"""

from __future__ import annotations

from app.storage.base import StorageBackend, StoredFile
from app.storage.local import LocalStorage


class S3Storage:
    """Not implemented. Photos are small and a VPS disk is cheaper for now."""

    def __init__(self, bucket: str, prefix: str = "", base_url: str | None = None) -> None:
        self.bucket = bucket
        self.prefix = prefix
        self.base_url = base_url

    async def save(self, *, key: str, data: bytes, content_type: str) -> StoredFile:
        raise NotImplementedError("S3 storage is not wired up yet")

    async def delete(self, *, path: str) -> None:
        raise NotImplementedError("S3 storage is not wired up yet")

    def url_for(self, path: str) -> str:
        raise NotImplementedError("S3 storage is not wired up yet")


_backend: StorageBackend | None = None


def get_storage() -> StorageBackend:
    global _backend
    if _backend is None:
        _backend = LocalStorage()
    return _backend
