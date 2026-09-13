"""The contract every backend implements."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class StoredFile:
    #: Opaque key. Written to photos.storage_path; never shown to a user.
    path: str
    #: What a browser should request. Relative to the API in development.
    url: str
    content_type: str
    size_bytes: int


@runtime_checkable
class StorageBackend(Protocol):
    async def save(self, *, key: str, data: bytes, content_type: str) -> StoredFile: ...

    async def delete(self, *, path: str) -> None: ...

    def url_for(self, path: str) -> str: ...
