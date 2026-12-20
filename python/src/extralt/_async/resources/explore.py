from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from decimal import Decimal

from ..._base import Timestamp
from ..._operation import operation
from ...types import (
    ChangeGroup,
    ChangeGroupPage,
    ChangesGroupBy,
    ChangeSource,
    ChangesSort,
    ChangesSummary,
    CountryCode,
    CurrencyCode,
    EntityKind,
    EntityLookup,
    ExportFormat,
    HistoryInterval,
    MarketFacets,
    MarketProduct,
    MarketProductPage,
    MarketSort,
    MarketVariant,
    MarketVariantPage,
    ObservedSort,
    OfferCondition,
    OfferPage,
    ProductSort,
    Variant,
    VariantHistoryPage,
    VariantHistoryPoint,
    VariantPriceSeries,
)
from .._pagination import AsyncPaginator
from .._resource import AsyncResource
from .._streaming import AsyncBinaryStream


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
        category_id: str | None = None,
        source_kind: ChangeSource | None = None,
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
                "category_id": category_id,
                "source_kind": source_kind,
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
        category_id: str | None = None,
        source_kind: ChangeSource | None = None,
        limit: int | None = None,
        timeout: float | None = None,
    ) -> ChangesSummary:
        """Counts the Changes `list()` returns with the same range and filters, at most 92 days,
        by kind in `totals`.

        With `group_by`, also counts them by Store, category, brand or day: `groups` holds the
        `limit` keys with the most Changes, each by kind, and `group_count` every key.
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
                "category_id": category_id,
                "source_kind": source_kind,
            },
            timeout=timeout,
        )


class AsyncEntities(AsyncResource):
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


class AsyncProducts(AsyncResource):
    """The Products of one market, a country, condition and currency, with each Store's prices,
    stock and sales.

    The market defaults to that of `product_id`, else to the organization's market with the most
    Products at two Stores or more; every answer names it as `market`. Store filters take
    comma-separated Store ids, each of which must pass.
    """

    @operation("list_products")
    def list(
        self,
        *,
        country: CountryCode | None = None,
        condition: OfferCondition | None = None,
        currency: CurrencyCode | None = None,
        brand: str | None = None,
        category_id: str | None = None,
        q: str | None = None,
        product_id: str | None = None,
        carried_by: str | None = None,
        not_carried_by: str | None = None,
        in_stock_at: str | None = None,
        out_of_stock_at: str | None = None,
        on_sale_at: str | None = None,
        cheapest_at: str | None = None,
        not_cheapest_at: str | None = None,
        min_stores: int | None = None,
        max_stores: int | None = None,
        compare_from: str | None = None,
        below_by: Decimal | float | str | None = None,
        below_at: str | None = None,
        stores: str | None = None,
        sort: ProductSort | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> AsyncPaginator[MarketProductPage, MarketProduct]:
        """The market's Products, each with a cell per Store that offers it: its from price and
        its Variants offered, in stock, on sale, comparable and cheapest.

        `carried_by`, `in_stock_at`, `on_sale_at`, `cheapest_at` and their opposites keep what
        Stores carry, stock, discount or are cheapest on; `min_stores` and `max_stores` count
        the Stores offering a row. `compare_from` compares every row from one Store, and
        `below_by` keeps the rows another Store, or one of `below_at`, prices at least that
        percentage below it. `stores` picks the cells returned; the figures count every Store.
        Every page carries the full-scope `count` and `unmatched_sku_count`.
        """
        return AsyncPaginator(
            self._http,
            "list_products",
            MarketProductPage,
            items="data",
            params={
                "country": country,
                "condition": condition,
                "currency": currency,
                "brand": brand,
                "category_id": category_id,
                "q": q,
                "product_id": product_id,
                "carried_by": carried_by,
                "not_carried_by": not_carried_by,
                "in_stock_at": in_stock_at,
                "out_of_stock_at": out_of_stock_at,
                "on_sale_at": on_sale_at,
                "cheapest_at": cheapest_at,
                "not_cheapest_at": not_cheapest_at,
                "min_stores": min_stores,
                "max_stores": max_stores,
                "compare_from": compare_from,
                "below_by": below_by,
                "below_at": below_at,
                "stores": stores,
                "sort": sort,
                "limit": limit,
                "cursor": cursor,
            },
        )

    @operation("get_product_facets")
    async def facets(
        self,
        *,
        country: CountryCode | None = None,
        condition: OfferCondition | None = None,
        currency: CurrencyCode | None = None,
        brand: str | None = None,
        category_id: str | None = None,
        q: str | None = None,
        product_id: str | None = None,
        carried_by: str | None = None,
        limit: int | None = None,
        timeout: float | None = None,
    ) -> MarketFacets:
        """The filter choices of a market scope, the most Products first, `limit` per facet.

        Brands, verticals, categories and Stores are each narrowed by the other filters;
        currencies and conditions list the country's, countries the organization's.
        """
        return await self._call(
            "get_product_facets",
            MarketFacets,
            params={
                "country": country,
                "condition": condition,
                "currency": currency,
                "brand": brand,
                "category_id": category_id,
                "q": q,
                "product_id": product_id,
                "carried_by": carried_by,
                "limit": limit,
            },
            timeout=timeout,
        )


class AsyncVariants(AsyncResource):
    """The Variants of one market with each Store's price, stock and sale, and one Variant with
    its evidence, offers, history and price series."""

    @operation("list_variants")
    def list(
        self,
        *,
        country: CountryCode | None = None,
        condition: OfferCondition | None = None,
        currency: CurrencyCode | None = None,
        brand: str | None = None,
        category_id: str | None = None,
        q: str | None = None,
        product_id: str | None = None,
        variant_id: str | None = None,
        carried_by: str | None = None,
        not_carried_by: str | None = None,
        in_stock_at: str | None = None,
        out_of_stock_at: str | None = None,
        on_sale_at: str | None = None,
        cheapest_at: str | None = None,
        not_cheapest_at: str | None = None,
        min_stores: int | None = None,
        max_stores: int | None = None,
        compare_from: str | None = None,
        below_by: Decimal | float | str | None = None,
        below_at: str | None = None,
        stores: str | None = None,
        sort: MarketSort | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> AsyncPaginator[MarketVariantPage, MarketVariant]:
        """The Variants of one market, each with a cell per Store that offers it: its price,
        compare-at price, stock, sellers and evidence, whether it is cheapest, and with
        `compare_from` its gap to that Store.

        The market and the filters work as in `products.list()`, and Variants compare exactly.
        Every page carries the full-scope `count` and `unmatched_sku_count`.
        """
        return AsyncPaginator(
            self._http,
            "list_variants",
            MarketVariantPage,
            items="data",
            params={
                "country": country,
                "condition": condition,
                "currency": currency,
                "brand": brand,
                "category_id": category_id,
                "q": q,
                "product_id": product_id,
                "variant_id": variant_id,
                "carried_by": carried_by,
                "not_carried_by": not_carried_by,
                "in_stock_at": in_stock_at,
                "out_of_stock_at": out_of_stock_at,
                "on_sale_at": on_sale_at,
                "cheapest_at": cheapest_at,
                "not_cheapest_at": not_cheapest_at,
                "min_stores": min_stores,
                "max_stores": max_stores,
                "compare_from": compare_from,
                "below_by": below_by,
                "below_at": below_at,
                "stores": stores,
                "sort": sort,
                "limit": limit,
                "cursor": cursor,
            },
        )

    @operation("export_variants")
    @asynccontextmanager
    async def export(
        self,
        *,
        country: CountryCode | None = None,
        condition: OfferCondition | None = None,
        currency: CurrencyCode | None = None,
        brand: str | None = None,
        category_id: str | None = None,
        q: str | None = None,
        product_id: str | None = None,
        variant_id: str | None = None,
        carried_by: str | None = None,
        not_carried_by: str | None = None,
        in_stock_at: str | None = None,
        out_of_stock_at: str | None = None,
        on_sale_at: str | None = None,
        cheapest_at: str | None = None,
        not_cheapest_at: str | None = None,
        min_stores: int | None = None,
        max_stores: int | None = None,
        compare_from: str | None = None,
        below_by: Decimal | float | str | None = None,
        below_at: str | None = None,
        stores: str | None = None,
        format: ExportFormat | None = None,
        timeout: float | None = None,
    ) -> AsyncGenerator[AsyncBinaryStream]:
        """Streams the cells of `list()` with the same filters as Parquet or JSON Lines, a line
        per Variant and Store, in no particular order.

        A line holds the Variant's market and the Store's price, compare-at price, stock and
        seller; with `compare_from`, its gaps to that Store. Use it as a context manager and
        read the stream inside the block, for example with `write_to(path)`.
        """
        response = await self._http.request(
            "export_variants",
            params={
                "country": country,
                "condition": condition,
                "currency": currency,
                "brand": brand,
                "category_id": category_id,
                "q": q,
                "product_id": product_id,
                "variant_id": variant_id,
                "carried_by": carried_by,
                "not_carried_by": not_carried_by,
                "in_stock_at": in_stock_at,
                "out_of_stock_at": out_of_stock_at,
                "on_sale_at": on_sale_at,
                "cheapest_at": cheapest_at,
                "not_cheapest_at": not_cheapest_at,
                "min_stores": min_stores,
                "max_stores": max_stores,
                "compare_from": compare_from,
                "below_by": below_by,
                "below_at": below_at,
                "stores": stores,
                "format": format,
            },
            timeout=timeout,
            stream=True,
        )
        try:
            yield AsyncBinaryStream(response)
        finally:
            await response.aclose()

    @operation("get_variant")
    async def get(self, variant_id: str, *, timeout: float | None = None) -> Variant:
        """One Variant with its identity, lifecycle, field evidence and review signals."""
        return await self._call(
            "get_variant", Variant, path_params={"variant_id": variant_id}, timeout=timeout
        )

    @operation("list_variant_offers")
    async def offers(
        self, variant_id: str, *, limit: int | None = None, timeout: float | None = None
    ) -> OfferPage:
        """The Variant's current offers across Stores and sellers, at most `limit` (100 by
        default); `has_more` is true when there are more."""
        return await self._call(
            "list_variant_offers",
            OfferPage,
            path_params={"variant_id": variant_id},
            params={"limit": limit},
            timeout=timeout,
        )

    @operation("list_variant_history")
    def history(
        self,
        variant_id: str,
        *,
        from_: Timestamp,
        to: Timestamp,
        currency: CurrencyCode | None = None,
        condition: OfferCondition | None = None,
        listing_id: str | None = None,
        interval: HistoryInterval | None = None,
        sort: ObservedSort | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> AsyncPaginator[VariantHistoryPage, VariantHistoryPoint]:
        """Lowest-price evidence for one market of the Variant, at most 366 days.

        The market defaults to `new` in the currency the most Stores price it in now; pass
        `currency` when no Store offers it in that condition now.
        """
        return AsyncPaginator(
            self._http,
            "list_variant_history",
            VariantHistoryPage,
            items="data",
            path_params={"variant_id": variant_id},
            params={
                "from": from_,
                "to": to,
                "currency": currency,
                "condition": condition,
                "listing_id": listing_id,
                "interval": interval,
                "sort": sort,
                "limit": limit,
                "cursor": cursor,
            },
        )

    @operation("get_variant_price_series")
    async def price_series(
        self,
        variant_id: str,
        *,
        from_: Timestamp,
        to: Timestamp,
        currency: CurrencyCode | None = None,
        condition: OfferCondition | None = None,
        listing_id: str | None = None,
        interval: HistoryInterval | None = None,
        timeout: float | None = None,
    ) -> VariantPriceSeries:
        """The complete lowest-price series for one market of the Variant, never truncated; the
        market defaults as in `history()`."""
        return await self._call(
            "get_variant_price_series",
            VariantPriceSeries,
            path_params={"variant_id": variant_id},
            params={
                "from": from_,
                "to": to,
                "currency": currency,
                "condition": condition,
                "listing_id": listing_id,
                "interval": interval,
            },
            timeout=timeout,
        )
