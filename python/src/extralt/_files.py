"""File I/O that differs between the clients: the async client goes through anyio, so that reading
an upload or writing a download never blocks the event loop."""

from __future__ import annotations

import os
from collections.abc import AsyncIterable, AsyncIterator, Iterable, Iterator

import anyio

CHUNK_SIZE = 1024 * 1024


def read_chunks(path: str | os.PathLike[str]) -> Iterator[bytes]:
    with open(path, "rb") as file:
        while chunk := file.read(CHUNK_SIZE):
            yield chunk


async def aread_chunks(path: str | os.PathLike[str]) -> AsyncIterator[bytes]:
    async with await anyio.open_file(path, "rb") as file:
        while chunk := await file.read(CHUNK_SIZE):
            yield chunk


def write_chunks(path: str | os.PathLike[str], chunks: Iterable[bytes]) -> None:
    with open(path, "wb") as file:
        for chunk in chunks:
            file.write(chunk)


async def awrite_chunks(path: str | os.PathLike[str], chunks: AsyncIterable[bytes]) -> None:
    async with await anyio.open_file(path, "wb") as file:
        async for chunk in chunks:
            await file.write(chunk)
