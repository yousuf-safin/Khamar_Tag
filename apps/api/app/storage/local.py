"""Disk under apps/api/media/. What development and a single VPS both use."""

from __future__ import annotations

import asyncio
from pathlib import Path

from app.core.config import settings
from app.storage.base import StoredFile


class LocalStorage:
    """Writes under MEDIA_ROOT and serves the files back from /media."""

    url_prefix = "/media"

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or settings.media_path

    def _absolute(self, key: str) -> Path:
        # Keys are built by the route, never by the client, but refuse traversal anyway.
        target = (self.root / key).resolve()
        if not str(target).startswith(str(self.root.resolve())):
            raise ValueError("refusing to write outside the media root")
        return target

    async def save(self, *, key: str, data: bytes, content_type: str) -> StoredFile:
        target = self._absolute(key)

        def _write() -> None:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)

        await asyncio.to_thread(_write)
        return StoredFile(
            path=key,
            url=self.url_for(key),
            content_type=content_type,
            size_bytes=len(data),
        )

    async def delete(self, *, path: str) -> None:
        target = self._absolute(path)
        await asyncio.to_thread(lambda: target.unlink(missing_ok=True))

    def url_for(self, path: str) -> str:
        return f"{self.url_prefix}/{path.lstrip('/')}"
