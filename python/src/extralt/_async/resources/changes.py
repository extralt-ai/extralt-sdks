from __future__ import annotations

from ..._base import Timestamp
from ..._operation import operation
from ...types import (
    ChangeGrain,
    ChangeGroup,
    ChangeGroupPage,
    ChangesGroupBy,
    ChangeSource,
    ChangesSort,
    ChangesSummary,
    CountryCode,
    CurrencyCode,
    OfferCondition,
)
from .._pagination import AsyncPaginator
from .._resource import AsyncResource


class AsyncChanges(AsyncResource):
    """Price, sale, availability, catalog and content Changes, and their counts."""

    @operation("list_changes")
    def list(
        self,
        *,
        from_: Timestamp | None = None,
        to: Timestamp | None = None,
        run_id: str | None = None,
        import_id: str | None = None,
        kind: str | None = None,
        include_implied: bool | None = None,
        product_id: str | None = None,
        variant_id: str | None = None,
        listing_id: str | None = None,
        store_id: str | None = None,
        country: CountryCode | None = None,
        currency: CurrencyCode | None = None,
        condition: OfferCondition | None = None,
        brand: str | None = None,
        vertical_id: str | None = None,
        category_id: str | None = None,
        source_kind: ChangeSource | None = None,
        not_carried_by: str | None = None,
        grain: ChangeGrain | None = None,
        sort: ChangesSort | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> AsyncPaginator[ChangeGroupPage, ChangeGroup]:
        """Changes observed between `from_` and `to` (now), at most 92 days, or in one Run or
        Import, grouped by observation.

        Pass `from_`, or `run_id` or `import_id` (not both) for that source's Changes with no
        range needed. A group is the Changes one read or check observed on a Listing that share
        a kind and, for offers, the market: its `count` Changes, the first 1,000 as `members`.
        `limit` counts groups, and every page carries the range its first page read. `kind`
        keeps some kinds, comma-separated, such as `"price_decrease,sale_started"`, and
        `store_id` some Stores; `include_implied=True` adds the Changes a Listing's or SKU's
        own Change stands for. `summary()` counts the range's Changes.

        `grain="product"` keeps the Listing additions, removals and returns that change whether
        the Store offers the Product, and `not_carried_by` the Changes of Products none of these
        Stores offers now. What a Store offered when first read all through does not count as
        added: `stores_without_additions` names the Stores not read all through yet.
        """
        return AsyncPaginator(
            self._http,
            "list_changes",
            ChangeGroupPage,
            items="data",
            params={
                "from": from_,
                "to": to,
                "run_id": run_id,
                "import_id": import_id,
                "kind": kind,
                "include_implied": include_implied,
                "product_id": product_id,
                "variant_id": variant_id,
                "listing_id": listing_id,
                "store_id": store_id,
                "country": country,
                "currency": currency,
                "condition": condition,
                "brand": brand,
                "vertical_id": vertical_id,
                "category_id": category_id,
                "source_kind": source_kind,
                "not_carried_by": not_carried_by,
                "grain": grain,
                "sort": sort,
                "limit": limit,
                "cursor": cursor,
            },
        )

    @operation("get_changes_summary")
    async def summary(
        self,
        *,
        from_: Timestamp | None = None,
        to: Timestamp | None = None,
        group_by: ChangesGroupBy | None = None,
        run_id: str | None = None,
        import_id: str | None = None,
        kind: str | None = None,
        include_implied: bool | None = None,
        product_id: str | None = None,
        variant_id: str | None = None,
        listing_id: str | None = None,
        store_id: str | None = None,
        country: CountryCode | None = None,
        currency: CurrencyCode | None = None,
        condition: OfferCondition | None = None,
        brand: str | None = None,
        vertical_id: str | None = None,
        category_id: str | None = None,
        source_kind: ChangeSource | None = None,
        not_carried_by: str | None = None,
        grain: ChangeGrain | None = None,
        limit: int | None = None,
        timeout: float | None = None,
    ) -> ChangesSummary:
        """Counts the Changes `list()` returns with the same range and filters, at most 92 days,
        by kind in `totals`.

        With `group_by`, also counts them by Store, vertical, category, brand or day: `groups`
        holds the `limit` keys with the most Changes, each by kind, and `group_count` every key.
        """
        return await self._call(
            "get_changes_summary",
            ChangesSummary,
            params={
                "from": from_,
                "to": to,
                "group_by": group_by,
                "limit": limit,
                "run_id": run_id,
                "import_id": import_id,
                "kind": kind,
                "include_implied": include_implied,
                "product_id": product_id,
                "variant_id": variant_id,
                "listing_id": listing_id,
                "store_id": store_id,
                "country": country,
                "currency": currency,
                "condition": condition,
                "brand": brand,
                "vertical_id": vertical_id,
                "category_id": category_id,
                "source_kind": source_kind,
                "not_carried_by": not_carried_by,
                "grain": grain,
            },
            timeout=timeout,
        )
