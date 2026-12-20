from __future__ import annotations

from decimal import Decimal

from ..._base import json_body
from ..._jobs import STORE
from ..._operation import operation
from ...types import CountryCode, CurrencyCode, MarketStores, OfferCondition, Store, StorePage
from .._pagination import AsyncPaginator
from .._resource import AsyncResource


class AsyncStores(AsyncResource):
    """A store's website in one country, named `{host}-{COUNTRY}` such as
    `example-store.com-US`. Its crawler reads the store's pages for its Runs."""

    @operation("create_store")
    async def create(
        self,
        *,
        url: str,
        country: CountryCode,
        own: bool | None = None,
        wait: bool = True,
        timeout: float | None = None,
        idempotency_key: str | None = None,
    ) -> Store:
        """Adds the Store of a page's host and country, or returns the existing one, once its
        crawler is built.

        A new Store starts its crawler's build, as does one whose crawler failed or was never
        built. The call waits for it, up to `timeout` seconds (one hour by default), and raises
        `JobFailedError` if it fails, including when it refuses the store: the crawler's
        `refusal` then says why. `own=True` marks it as one of the organization's own stores.
        Pass `wait=False` to return the Store as added.
        """
        return await self._start(
            STORE,
            "create_store",
            wait=wait,
            timeout=timeout,
            json=json_body({"url": url, "country": country, "own": own}),
            idempotency_key=idempotency_key,
        )

    @operation("list_stores")
    def list(
        self,
        *,
        max_staleness_days: int | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> AsyncPaginator[StorePage, Store]:
        """Lists the tracked Stores, newest first, with their crawler and current state.

        `max_staleness_days` is how far a Listing's latest read may trail the Store's newest
        before it counts in `stale_listings`; 30 by default. `summary()` compares the Stores of
        one market.
        """
        return AsyncPaginator(
            self._http,
            "list_stores",
            StorePage,
            items="data",
            params={"max_staleness_days": max_staleness_days, "limit": limit, "cursor": cursor},
        )

    @operation("get_stores_summary")
    async def summary(
        self,
        *,
        country: CountryCode | None = None,
        condition: OfferCondition | None = None,
        currency: CurrencyCode | None = None,
        brand: str | None = None,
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
        timeout: float | None = None,
    ) -> MarketStores:
        """How the Stores of one market compare, the most Variants first: each Store's Products
        and Variants, those only it offers, its stock and sales, how often it is cheapest, where
        it prices against the market and its price index.

        The market and the filters work as in `products.list()`. With `compare_from`, each
        Store's `compared` holds its comparison with that Store.
        """
        return await self._call(
            "get_stores_summary",
            MarketStores,
            params={
                "country": country,
                "condition": condition,
                "currency": currency,
                "brand": brand,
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
            },
            timeout=timeout,
        )

    @operation("get_store")
    async def get(
        self,
        store_id: str,
        *,
        max_staleness_days: int | None = None,
        timeout: float | None = None,
    ) -> Store:
        """One Store, tracked or not, with its crawler and current state."""
        return await self._call(
            "get_store",
            Store,
            path_params={"store_id": store_id},
            params={"max_staleness_days": max_staleness_days},
            timeout=timeout,
        )

    @operation("update_store")
    async def update(self, store_id: str, *, own: bool, timeout: float | None = None) -> Store:
        """Marks the Store as one of the organization's own stores, or clears the mark."""
        return await self._call(
            "update_store",
            Store,
            path_params={"store_id": store_id},
            json={"own": own},
            timeout=timeout,
        )

    @operation("untrack_store")
    async def untrack(self, store_id: str, *, timeout: float | None = None) -> Store:
        """Hides the Store from the list and removes its Schedules. Its data stays, and adding
        the Store again tracks it again."""
        return await self._call(
            "untrack_store", Store, path_params={"store_id": store_id}, timeout=timeout
        )

    async def wait(
        self, store_id: str, *, timeout: float | None = None, poll_interval: float | None = None
    ) -> Store:
        """Waits while the Store's crawler is pending or building, and returns the Store.

        Raises `JobFailedError` if the build failed. A Store with no build under way, whose
        crawler is `none`, is returned as it is.
        """
        return await self._wait(STORE, store_id, timeout=timeout, poll_interval=poll_interval)
