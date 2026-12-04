from __future__ import annotations

# `Activity` and `Facets` are named through `types`: the sync rewrite drops the `Async` prefix of
# the resources, whose names would shadow them.
from ... import types
from ..._base import Timestamp
from ..._operation import operation
from ...types import (
    ActivityEventList,
    ActivityInterval,
    ActivityKind,
    AssortmentOverlapAnalysis,
    AvailabilityChangesAnalysis,
    Change,
    ChangeEntity,
    ChangeEvent,
    ChangePage,
    ChangeWindow,
    CountryCode,
    CoverageSummary,
    CurrencyCode,
    EntityKind,
    EntityLookup,
    HistoryInterval,
    MarketVariant,
    MarketVariantPage,
    MarketVariantSort,
    ObservedSort,
    OfferCondition,
    OfferPage,
    PriceMovementsAnalysis,
    PriceMovementSort,
    PricePositionAnalysis,
    Variant,
    VariantHistoryPage,
    VariantHistoryPoint,
    VariantPriceSeries,
)
from .._pagination import AsyncPaginator
from .._resource import AsyncResource


class AsyncActivity(AsyncResource):
    @operation("get_activity")
    async def get(
        self,
        *,
        from_: Timestamp,
        bucket: ActivityInterval,
        to: Timestamp | None = None,
        timeout: float | None = None,
    ) -> types.Activity:
        """Counts of price, availability and Listing events between `from_` and `to` (now), at
        most 90 days."""
        return await self._call(
            "get_activity",
            types.Activity,
            params={"from": from_, "to": to, "bucket": bucket},
            timeout=timeout,
        )

    @operation("list_activity_events")
    async def events(
        self,
        *,
        from_: Timestamp,
        kind: ActivityKind,
        to: Timestamp | None = None,
        store_id: str | None = None,
        limit: int | None = None,
        timeout: float | None = None,
    ) -> ActivityEventList:
        """The largest or latest events of one kind in the window, at most `limit`."""
        return await self._call(
            "list_activity_events",
            ActivityEventList,
            params={"from": from_, "to": to, "kind": kind, "store_id": store_id, "limit": limit},
            timeout=timeout,
        )


class AsyncAnalyses(AsyncResource):
    """Packaged Analyses. Each returns the Analysis: its summary, coverage and freshness describe
    the whole scope, and `data` holds up to `limit` evidence rows."""

    @operation("analyze_price_position")
    async def price_position(
        self,
        *,
        reference_store_id: str,
        country: CountryCode,
        currency: CurrencyCode,
        condition: OfferCondition | None = None,
        category_id: str | None = None,
        brand: str | None = None,
        max_staleness_days: int | None = None,
        limit: int | None = None,
        timeout: float | None = None,
    ) -> PricePositionAnalysis:
        """Each current Variant's price at the reference Store against its competitors."""
        return await self._call(
            "analyze_price_position",
            PricePositionAnalysis,
            params={
                "reference_store_id": reference_store_id,
                "country": country,
                "currency": currency,
                "condition": condition,
                "category_id": category_id,
                "brand": brand,
                "max_staleness_days": max_staleness_days,
                "limit": limit,
            },
            timeout=timeout,
        )

    @operation("analyze_price_movements")
    async def price_movements(
        self,
        *,
        from_: Timestamp,
        country: CountryCode,
        currency: CurrencyCode,
        condition: OfferCondition | None = None,
        store_id: str | None = None,
        category_id: str | None = None,
        brand: str | None = None,
        sort: PriceMovementSort | None = None,
        limit: int | None = None,
        timeout: float | None = None,
    ) -> PriceMovementsAnalysis:
        """Net price change of each Listing/seller series since `from_`, at most 90 days ago."""
        return await self._call(
            "analyze_price_movements",
            PriceMovementsAnalysis,
            params={
                "from": from_,
                "country": country,
                "currency": currency,
                "condition": condition,
                "store_id": store_id,
                "category_id": category_id,
                "brand": brand,
                "sort": sort,
                "limit": limit,
            },
            timeout=timeout,
        )

    @operation("analyze_availability_changes")
    async def availability_changes(
        self,
        *,
        from_: Timestamp,
        country: CountryCode,
        condition: OfferCondition | None = None,
        store_id: str | None = None,
        category_id: str | None = None,
        brand: str | None = None,
        limit: int | None = None,
        timeout: float | None = None,
    ) -> AvailabilityChangesAnalysis:
        """Current availability of each offer series and its net change since `from_`."""
        return await self._call(
            "analyze_availability_changes",
            AvailabilityChangesAnalysis,
            params={
                "from": from_,
                "country": country,
                "condition": condition,
                "store_id": store_id,
                "category_id": category_id,
                "brand": brand,
                "limit": limit,
            },
            timeout=timeout,
        )

    @operation("analyze_assortment_overlap")
    async def assortment_overlap(
        self,
        *,
        reference_store_id: str,
        comparison_store_id: str,
        country: CountryCode,
        category_id: str | None = None,
        brand: str | None = None,
        max_staleness_days: int | None = None,
        limit: int | None = None,
        timeout: float | None = None,
    ) -> AssortmentOverlapAnalysis:
        """Variants the two Stores share or carry alone, excluding stale Listings."""
        return await self._call(
            "analyze_assortment_overlap",
            AssortmentOverlapAnalysis,
            params={
                "reference_store_id": reference_store_id,
                "comparison_store_id": comparison_store_id,
                "country": country,
                "category_id": category_id,
                "brand": brand,
                "max_staleness_days": max_staleness_days,
                "limit": limit,
            },
            timeout=timeout,
        )


class AsyncChanges(AsyncResource):
    @operation("list_changes")
    def list(
        self,
        *,
        window: ChangeWindow,
        to: Timestamp | None = None,
        entity: ChangeEntity | None = None,
        event: ChangeEvent | None = None,
        exclude_added: bool | None = None,
        include_implied: bool | None = None,
        product_id: str | None = None,
        variant_id: str | None = None,
        listing_id: str | None = None,
        store_id: str | None = None,
        country: CountryCode | None = None,
        currency: CurrencyCode | None = None,
        condition: OfferCondition | None = None,
        sort: ObservedSort | None = None,
        summary_only: bool | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> AsyncPaginator[ChangePage, Change]:
        """Changes observed in the `window` ending at `to` (now).

        Every page carries the full-scope `count` and `summary`. Pass the first page's `to` to
        later calls to keep the window fixed. `exclude_added=True` leaves out additions, to show
        what changed on known Listings, SKUs and offers; `include_implied=True` adds the Changes
        a Listing's or SKU's own Change stands for.
        """
        return AsyncPaginator(
            self._http,
            "list_changes",
            ChangePage,
            items="data",
            params={
                "window": window,
                "to": to,
                "entity": entity,
                "event": event,
                "exclude_added": exclude_added,
                "include_implied": include_implied,
                "product_id": product_id,
                "variant_id": variant_id,
                "listing_id": listing_id,
                "store_id": store_id,
                "country": country,
                "currency": currency,
                "condition": condition,
                "sort": sort,
                "summary_only": summary_only,
                "limit": limit,
                "cursor": cursor,
            },
        )


class AsyncCoverage(AsyncResource):
    @operation("get_coverage")
    async def get(self, *, timeout: float | None = None) -> CoverageSummary:
        """Totals and coverage by country, category and Store."""
        return await self._call("get_coverage", CoverageSummary, timeout=timeout)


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


class AsyncFacets(AsyncResource):
    @operation("get_facets")
    async def get(
        self,
        *,
        country: CountryCode | None = None,
        currency: CurrencyCode | None = None,
        condition: OfferCondition | None = None,
        category_id: str | None = None,
        brand: str | None = None,
        store_id: str | None = None,
        limit: int | None = None,
        timeout: float | None = None,
    ) -> types.Facets:
        """Filter values available within a scope, `limit` per dimension."""
        return await self._call(
            "get_facets",
            types.Facets,
            params={
                "country": country,
                "currency": currency,
                "condition": condition,
                "category_id": category_id,
                "brand": brand,
                "store_id": store_id,
                "limit": limit,
            },
            timeout=timeout,
        )


class AsyncMarkets(AsyncResource):
    @operation("list_market_variants")
    def list(
        self,
        *,
        country: CountryCode | None = None,
        condition: OfferCondition | None = None,
        category_id: str | None = None,
        brand: str | None = None,
        store_id: str | None = None,
        variant_id: str | None = None,
        sort: MarketVariantSort | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> AsyncPaginator[MarketVariantPage, MarketVariant]:
        """Current Variants with their prices, availability and Store coverage.

        Pass `variant_id`, or `country` with at least one of `category_id`, `brand` and
        `store_id`.
        """
        return AsyncPaginator(
            self._http,
            "list_market_variants",
            MarketVariantPage,
            items="data",
            params={
                "country": country,
                "condition": condition,
                "category_id": category_id,
                "brand": brand,
                "store_id": store_id,
                "variant_id": variant_id,
                "sort": sort,
                "limit": limit,
                "cursor": cursor,
            },
        )


class AsyncVariants(AsyncResource):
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
        country: CountryCode,
        currency: CurrencyCode,
        condition: OfferCondition,
        listing_id: str | None = None,
        interval: HistoryInterval | None = None,
        sort: ObservedSort | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> AsyncPaginator[VariantHistoryPage, VariantHistoryPoint]:
        """Lowest-price evidence for one market of the Variant, at most 366 days."""
        return AsyncPaginator(
            self._http,
            "list_variant_history",
            VariantHistoryPage,
            items="data",
            path_params={"variant_id": variant_id},
            params={
                "from": from_,
                "to": to,
                "country": country,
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
        country: CountryCode,
        currency: CurrencyCode,
        condition: OfferCondition,
        listing_id: str | None = None,
        interval: HistoryInterval | None = None,
        timeout: float | None = None,
    ) -> VariantPriceSeries:
        """The complete lowest-price series for one market of the Variant, never truncated."""
        return await self._call(
            "get_variant_price_series",
            VariantPriceSeries,
            path_params={"variant_id": variant_id},
            params={
                "from": from_,
                "to": to,
                "country": country,
                "currency": currency,
                "condition": condition,
                "listing_id": listing_id,
                "interval": interval,
            },
            timeout=timeout,
        )
