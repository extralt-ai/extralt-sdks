from __future__ import annotations

import mimetypes
import os
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

from ..._jobs import IMPORT
from ..._operation import operation
from ...types import CountryCode, Import, LanguageCode
from .._resource import AsyncResource

CHUNK_SIZE = 1024 * 1024


class AsyncImports(AsyncResource):
    """Catalog files read into a Store as PDPs."""

    @operation("create_import")
    async def create(
        self,
        file: bytes | str | os.PathLike[str],
        *,
        store_host: str,
        country: CountryCode | None = None,
        language: LanguageCode | None = None,
        file_name: str | None = None,
        content_type: str | None = None,
        wait: bool = True,
        timeout: float | None = None,
        idempotency_key: str | None = None,
    ) -> Import:
        """Uploads a catalog file and returns the finished Import. Paths are streamed from disk.

        Every record belongs to the Store of `store_host`, a website or hostname, and `country`.
        The Import adds the Store when the organization has none, and fails on records that name
        another host. The call waits up to `timeout` seconds (one hour by default) and raises
        `JobFailedError` if the Import fails or its file is rejected. Pass `wait=False` to
        return at once.
        """
        if isinstance(file, bytes):
            content: Any = file
        else:
            path = Path(file)
            file_name = file_name or path.name

            def content() -> AsyncIterator[bytes]:
                return _read_chunks(path)

        guessed = mimetypes.guess_type(file_name)[0] if file_name else None
        return await self._start(
            IMPORT,
            "create_import",
            wait=wait,
            timeout=timeout,
            params={
                "store_host": store_host,
                "country": country,
                "language": language,
                "file_name": file_name,
            },
            content=content,
            headers={"Content-Type": content_type or guessed or "application/octet-stream"},
            idempotency_key=idempotency_key,
        )

    @operation("get_import")
    async def get(self, import_id: str, *, timeout: float | None = None) -> Import:
        return await self._call(
            "get_import", Import, path_params={"import_id": import_id}, timeout=timeout
        )

    async def wait(
        self, import_id: str, *, timeout: float | None = None, poll_interval: float | None = None
    ) -> Import:
        """Waits until the Import is completed. Raises `JobFailedError` if it failed."""
        return await self._wait(IMPORT, import_id, timeout=timeout, poll_interval=poll_interval)


async def _read_chunks(path: Path) -> AsyncIterator[bytes]:
    with path.open("rb") as file:
        while chunk := file.read(CHUNK_SIZE):
            yield chunk
