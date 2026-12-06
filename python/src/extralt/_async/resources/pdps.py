from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from ..._operation import operation
from ...types import ExportFormat, Pdp, PdpBodyList, PdpCount, PdpPage, PdpRaw
from .._pagination import AsyncPaginator
from .._resource import AsyncResource
from .._streaming import AsyncBinaryStream


class AsyncPdps(AsyncResource):
    """Product detail pages as each read recorded them: content, SKUs, offers and raw bodies."""

    @operation("list_pdps")
    def list(
        self,
        *,
        run_id: str | None = None,
        import_id: str | None = None,
        store_id: str | None = None,
        listing_id: str | None = None,
        url: str | None = None,
        latest: bool | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> AsyncPaginator[PdpPage, Pdp]:
        """Lists PDPs oldest first, optionally from one Run or Import, one Store or one Listing.

        `latest=True` keeps each Listing's latest PDP, the page as it is now. `url` finds the
        Listings a URL reached, one per Store.
        """
        return AsyncPaginator(
            self._http,
            "list_pdps",
            PdpPage,
            items="data",
            params={
                "run_id": run_id,
                "import_id": import_id,
                "store_id": store_id,
                "listing_id": listing_id,
                "url": url,
                "latest": latest,
                "limit": limit,
                "cursor": cursor,
            },
        )

    @operation("count_pdps")
    async def count(
        self,
        *,
        run_id: str | None = None,
        import_id: str | None = None,
        store_id: str | None = None,
        listing_id: str | None = None,
        url: str | None = None,
        latest: bool | None = None,
        timeout: float | None = None,
    ) -> int:
        """Counts the PDPs `list()` returns with the same filters; with `latest=True`, the
        number of Listings."""
        result = await self._call(
            "count_pdps",
            PdpCount,
            params={
                "run_id": run_id,
                "import_id": import_id,
                "store_id": store_id,
                "listing_id": listing_id,
                "url": url,
                "latest": latest,
            },
            timeout=timeout,
        )
        return result.count

    @operation("export_pdps")
    @asynccontextmanager
    async def export(
        self,
        *,
        run_id: str | None = None,
        import_id: str | None = None,
        format: ExportFormat | None = None,
        include_raw: bool | None = None,
        timeout: float | None = None,
    ) -> AsyncGenerator[AsyncBinaryStream]:
        """Streams every PDP of a Run or Import as Parquet (default) or JSON Lines.

        `include_raw=True` adds every raw body's text, which makes the file much larger. Use it
        as a context manager and read the stream inside the block, for example with
        `write_to(path)`.
        """
        response = await self._http.request(
            "export_pdps",
            params={
                "run_id": run_id,
                "import_id": import_id,
                "format": format,
                "include_raw": include_raw,
            },
            timeout=timeout,
            stream=True,
        )
        try:
            yield AsyncBinaryStream(response)
        finally:
            await response.aclose()

    @operation("get_pdp")
    async def get(self, pdp_id: str, *, timeout: float | None = None) -> Pdp:
        return await self._call("get_pdp", Pdp, path_params={"pdp_id": pdp_id}, timeout=timeout)

    @operation("list_pdp_raw")
    async def list_raw(self, pdp_id: str, *, timeout: float | None = None) -> PdpBodyList:
        """The bodies the PDP was read from, without their text, such as the page as fetched or
        an Import's record."""
        return await self._call(
            "list_pdp_raw", PdpBodyList, path_params={"pdp_id": pdp_id}, timeout=timeout
        )

    @operation("get_pdp_raw")
    async def get_raw(self, pdp_id: str, name: str, *, timeout: float | None = None) -> PdpRaw:
        """One body the PDP was read from, by the name `list_raw()` lists it under, such as
        `page`."""
        return await self._call(
            "get_pdp_raw", PdpRaw, path_params={"pdp_id": pdp_id, "name": name}, timeout=timeout
        )
