from __future__ import annotations

from decimal import Decimal

from ..._operation import operation
from ...types import (
    CompareGroups,
    CompareRange,
    CompareStores,
    CountryCode,
    CurrencyCode,
    OfferCondition,
    RangeGroupBy,
    RangeSide,
    StoreGroupBy,
)
from .._resource import AsyncResource


class AsyncCompare(AsyncResource):
    """How the Stores of one market compare, with each other or with one Store, `compare_from`:
    their ranges, stock, sales and prices.

    The country defaults to that of `compare_from`; the rest of the market and the filters work
    as in `products.list()`. `limit` caps the `groups` returned, and `group_count` counts them all.
    """

    @operation("compare_stores")
    async def stores(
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
        compare_from: str | None = None,
        below_by: Decimal | float | str | None = None,
        below_at: str | None = None,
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
        timeout: float | None = None,
    ) -> CompareStores:
        """Every Store of the market, the most Variants first: its Products and Variants, those
        only it offers, its stock and sales, how often it is cheapest and its price index.

        With `compare_from`, each Store's `compared` holds its comparison with that Store: the
        Products each offers that the other lacks, its depth, the Variants both price and the
        median gap.
        """
        return await self._call(
            "compare_stores",
            CompareStores,
            params={
                "country": country,
                "condition": condition,
                "currency": currency,
                "brand": brand,
                "vertical_id": vertical_id,
                "category_id": category_id,
                "q": q,
                "product_id": product_id,
                "compare_from": compare_from,
                "below_by": below_by,
                "below_at": below_at,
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
            },
            timeout=timeout,
        )

    @operation("compare_store")
    async def store(
        self,
        store_id: str,
        *,
        country: CountryCode | None = None,
        condition: OfferCondition | None = None,
        currency: CurrencyCode | None = None,
        brand: str | None = None,
        vertical_id: str | None = None,
        category_id: str | None = None,
        q: str | None = None,
        product_id: str | None = None,
        compare_from: str | None = None,
        below_by: Decimal | float | str | None = None,
        below_at: str | None = None,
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
        group_by: StoreGroupBy | None = None,
        price_bands: str | None = None,
        limit: int | None = None,
        timeout: float | None = None,
    ) -> CompareGroups:
        """One Store against `compare_from`, whole in `data` and by vertical, category, brand or
        price band in `groups`, the groups with the most of their Products first.

        `group_by` defaults to `"vertical"`, or `"category"` within a vertical or category.
        `price_bands` sets the lower bounds of `group_by="price"`, comma-separated and ascending,
        such as `"25,50,100"`. The country defaults to the Store's.
        """
        return await self._call(
            "compare_store",
            CompareGroups,
            path_params={"store_id": store_id},
            params={
                "country": country,
                "condition": condition,
                "currency": currency,
                "brand": brand,
                "vertical_id": vertical_id,
                "category_id": category_id,
                "q": q,
                "product_id": product_id,
                "compare_from": compare_from,
                "below_by": below_by,
                "below_at": below_at,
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
                "group_by": group_by,
                "price_bands": price_bands,
                "limit": limit,
            },
            timeout=timeout,
        )

    @operation("compare_range")
    async def range(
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
        compare_from: str,
        only: RangeSide | None = None,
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
        group_by: RangeGroupBy | None = None,
        limit: int | None = None,
        timeout: float | None = None,
    ) -> CompareRange:
        """What the other Stores offer that `compare_from` does not: `lacked` counts those
        Products, each once, with the 10 the most Stores offer, and `groups` splits them by
        vertical, category or brand, the groups where it lacks the most first.

        `only="yours"` reads the other side: what `compare_from` offers, and what it alone does.
        """
        return await self._call(
            "compare_range",
            CompareRange,
            params={
                "country": country,
                "condition": condition,
                "currency": currency,
                "brand": brand,
                "vertical_id": vertical_id,
                "category_id": category_id,
                "q": q,
                "product_id": product_id,
                "compare_from": compare_from,
                "only": only,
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
                "group_by": group_by,
                "limit": limit,
            },
            timeout=timeout,
        )

    @operation("compare_prices")
    async def prices(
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
        compare_from: str | None = None,
        below_by: Decimal | float | str | None = None,
        below_at: str | None = None,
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
        group_by: StoreGroupBy | None = None,
        price_bands: str | None = None,
        limit: int | None = None,
        timeout: float | None = None,
    ) -> CompareGroups:
        """Where each Store prices against `compare_from`, by vertical, category, brand or price
        band: on the Variants both price, how many it is cheaper, equal or dearer on, and its
        median gap. Without `compare_from`, each Store's price index there.

        `group_by` and `price_bands` work as in `store()`.
        """
        return await self._call(
            "compare_prices",
            CompareGroups,
            params={
                "country": country,
                "condition": condition,
                "currency": currency,
                "brand": brand,
                "vertical_id": vertical_id,
                "category_id": category_id,
                "q": q,
                "product_id": product_id,
                "compare_from": compare_from,
                "below_by": below_by,
                "below_at": below_at,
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
                "group_by": group_by,
                "price_bands": price_bands,
                "limit": limit,
            },
            timeout=timeout,
        )
