from __future__ import annotations

from contextlib import AbstractAsyncContextManager
from decimal import Decimal

from ..._base import Timestamp
from ..._operation import operation
from ...types import (
    CountryCode,
    CurrencyCode,
    ExportFormat,
    HistoryInterval,
    MarketSort,
    MarketVariant,
    MarketVariantPage,
    ObservedSort,
    OfferCondition,
    OfferPage,
    Variant,
    VariantHistoryPage,
    VariantHistoryPoint,
    VariantPriceSeries,
)
from .._pagination import AsyncPaginator
from .._resource import AsyncResource
from .._streaming import AsyncBinaryStream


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
        vertical_id: str | None = None,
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
        price_at: str | None = None,
        min_price: Decimal | float | str | None = None,
        max_price: Decimal | float | str | None = None,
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
                "vertical_id": vertical_id,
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
                "price_at": price_at,
                "min_price": min_price,
                "max_price": max_price,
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
    def export(
        self,
        *,
        country: CountryCode | None = None,
        condition: OfferCondition | None = None,
        currency: CurrencyCode | None = None,
        brand: str | None = None,
        vertical_id: str | None = None,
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
        price_at: str | None = None,
        min_price: Decimal | float | str | None = None,
        max_price: Decimal | float | str | None = None,
        compare_from: str | None = None,
        below_by: Decimal | float | str | None = None,
        below_at: str | None = None,
        stores: str | None = None,
        format: ExportFormat | None = None,
        timeout: float | None = None,
    ) -> AbstractAsyncContextManager[AsyncBinaryStream]:
        """Streams the cells of `list()` with the same filters as Parquet or JSON Lines, a line
        per Variant and Store, in no particular order.

        A line holds the Variant's market and the Store's price, compare-at price, stock and
        seller; with `compare_from`, its gaps to that Store. Use it as a context manager and
        read the stream inside the block, for example with `write_to(path)`.
        """
        return self._download(
            "export_variants",
            params={
                "country": country,
                "condition": condition,
                "currency": currency,
                "brand": brand,
                "vertical_id": vertical_id,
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
                "price_at": price_at,
                "min_price": min_price,
                "max_price": max_price,
                "compare_from": compare_from,
                "below_by": below_by,
                "below_at": below_at,
                "stores": stores,
                "format": format,
            },
            timeout=timeout,
        )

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
