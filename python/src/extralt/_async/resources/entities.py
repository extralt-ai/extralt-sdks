from __future__ import annotations

from ..._operation import operation
from ...types import EntityKind, EntityLookup
from .._resource import AsyncResource


class AsyncEntities(AsyncResource):
    """Store, Product, Variant or Listing ids found by name or id."""

    @operation("search_entities")
    async def search(
        self,
        *,
        kind: EntityKind,
        search: str | None = None,
        id: str | None = None,
        variant_id: str | None = None,
        timeout: float | None = None,
    ) -> EntityLookup:
        """Finds Store, Product, Variant or Listing ids by text, or resolves one `id`."""
        return await self._call(
            "search_entities",
            EntityLookup,
            params={"kind": kind, "search": search, "id": id, "variant_id": variant_id},
            timeout=timeout,
        )
