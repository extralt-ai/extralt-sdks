from __future__ import annotations

# `Activity` and `Facets` are named through `types`: the sync rewrite drops the `Async` prefix of
# the resources, whose names would shadow them.
from ... import types
from ..._base import Timestamp
from ..._operation import operation
from ...types import (
    ActivityEvent,
    ActivityEventPage,
    ActivityInterval,
    ActivityKind,
    AssortmentOverlapAnalysis,
    AvailabilityChangesAnalysis,
    ChangeEntity,
    ChangeEvent,
    ChangeGroup,
    ChangeGroupPage,
    CountryCode,
    CoverageSummary,
    CurrencyCode,
    EntityKind,
    EntityLookup,
    HistoryInterval,
    ObservedSort,
    OfferCondition,
    OfferPage,
    PriceMovementsAnalysis,
    PriceMovementSort,
    PricePositionAnalysis,
    ProductMarket,
    ProductPage,
    ProductSort,
    Variant,
    VariantHistoryPage,
    VariantHistoryPoint,
    VariantMarket,
    VariantPage,
    VariantPriceSeries,
    VariantSort,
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
    def events(
        self,
        *,
        from_: Timestamp,
        kind: ActivityKind,
        to: Timestamp | None = None,
        store_id: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> AsyncPaginator[ActivityEventPage, ActivityEvent]:
        """The events of one kind between `from_` and `to` (now), at most 90 days: price kinds
        largest first, the others newest first, `limit` per page.

        Every page carries the window its first page read, in `from_` and `to`.
        """
        return AsyncPaginator(
            self._http,
            "list_activity_events",
            ActivityEventPage,
            items="data",
            params={
                "from": from_,
                "to": to,
                "kind": kind,
                "store_id": store_id,
                "limit": limit,
                "cursor": cursor,
            },
        )


class AsyncAnalyses(AsyncResource):
    """Packaged Analyses. Each returns the Analysis: its summary, coverage and freshness describe
    the whole scope, and `data` holds up to `limit` groups of evidence rows.

    A group is the rows that differ only in their options, such as a Product's Variants with the
    same result: its `count` rows, `options_shared` and `options_varying`, and the first 1,000
    rows as `members`.
    """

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
        from_: Timestamp | None = None,
        to: Timestamp | None = None,
        run_id: str | None = None,
        import_id: str | None = None,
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
    ) -> AsyncPaginator[ChangeGroupPage, ChangeGroup]:
        """Changes observed between `from_` and `to` (now), at most 30 days, or in one Run or
        Import, grouped by observation.

        Pass `from_`, or `run_id` or `import_id` (not both) for that source's Changes with no
        range needed. A group is the Changes one read or check observed on a Listing that share
        an entity, an event and, for offers, the market: its `count` Changes, the first 1,000 as
        `members`. `limit` counts groups. Every page carries the range its first page read, the
        full-scope `count` of groups, `change_count` and `summary`. `exclude_added=True` leaves
        out additions, to show what changed on known Listings, SKUs and offers;
        `include_implied=True` adds the Changes a Listing's or SKU's own Change stands for.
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


class AsyncProducts(AsyncResource):
    @operation("list_products")
    def list(
        self,
        *,
        country: CountryCode | None = None,
        condition: OfferCondition | None = None,
        category_id: str | None = None,
        brand: str | None = None,
        store_id: str | None = None,
        product_id: str | None = None,
        sort: ProductSort | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> AsyncPaginator[ProductPage, ProductMarket]:
        """Current Products, one row per country and currency their Variants are offered in, with
        their Variant count, lowest and highest prices and Store count.

        Pass `product_id`, or `country` with at least one of `category_id`, `brand` and
        `store_id`. Every page carries the full-scope `count`, `variant_count` and
        `unmatched_sku_count`.
        """
        return AsyncPaginator(
            self._http,
            "list_products",
            ProductPage,
            items="data",
            params={
                "country": country,
                "condition": condition,
                "category_id": category_id,
                "brand": brand,
                "store_id": store_id,
                "product_id": product_id,
                "sort": sort,
                "limit": limit,
                "cursor": cursor,
            },
        )


class AsyncVariants(AsyncResource):
    @operation("list_variants")
    def list(
        self,
        *,
        country: CountryCode | None = None,
        condition: OfferCondition | None = None,
        category_id: str | None = None,
        brand: str | None = None,
        store_id: str | None = None,
        product_id: str | None = None,
        sort: VariantSort | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> AsyncPaginator[VariantPage, VariantMarket]:
        """Current Variants, one row per country and currency, with their prices, availability
        and Store coverage.

        Pass `product_id` for one Product's Variants, or `country` with at least one of
        `category_id`, `brand` and `store_id`.
        """
        return AsyncPaginator(
            self._http,
            "list_variants",
            VariantPage,
            items="data",
            params={
                "country": country,
                "condition": condition,
                "category_id": category_id,
                "brand": brand,
                "store_id": store_id,
                "product_id": product_id,
                "sort": sort,
                "limit": limit,
                "cursor": cursor,
            },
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
