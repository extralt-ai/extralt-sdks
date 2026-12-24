from __future__ import annotations

from decimal import Decimal

from ..._operation import operation
from ...types import (
    CountryCode,
    CurrencyCode,
    MarketFacets,
    MarketProduct,
    MarketProductPage,
    OfferCondition,
    ProductSort,
)
from .._pagination import AsyncPaginator
from .._resource import AsyncResource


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
        vertical_id: str | None = None,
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
        price_at: str | None = None,
        min_price: Decimal | float | str | None = None,
        max_price: Decimal | float | str | None = None,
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
        the Stores offering a row. `min_price` and `max_price` keep the rows priced from the one
        to below the other, by their lowest price in the market or at the `price_at` Store.
        `vertical_id` keeps a top-level category and all under it.

        `compare_from` compares every row from one Store, and `below_by` keeps the rows another
        Store, or one of `below_at`, prices at least that percentage below it. `stores` picks
        the cells returned; the figures count every Store.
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
                "vertical_id": vertical_id,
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

    @operation("get_product_facets")
    async def facets(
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
        limit: int | None = None,
        timeout: float | None = None,
    ) -> MarketFacets:
        """The filter choices of a market scope, the most Products first, `limit` per facet.

        The filters are those of `list()`. Every one narrows the brands; `vertical_id` and
        `category_id` do not narrow the verticals and categories, nor the Store filters the
        Stores. Currencies and conditions list the country's, countries the organization's.
        """
        return await self._call(
            "get_product_facets",
            MarketFacets,
            params={
                "country": country,
                "condition": condition,
                "currency": currency,
                "brand": brand,
                "vertical_id": vertical_id,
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
                "price_at": price_at,
                "min_price": min_price,
                "max_price": max_price,
                "limit": limit,
            },
            timeout=timeout,
        )
