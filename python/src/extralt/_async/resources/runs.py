from __future__ import annotations

from typing import Any

from ..._base import Budget, Timestamp, budget_limit, json_body
from ..._jobs import RUN
from ..._operation import operation
from ...types import Run, RunPage, RunSummary, Scope
from .._pagination import AsyncPaginator
from .._resource import AsyncResource


class AsyncRuns(AsyncResource):
    """Reads of a Store's products, each publishing PDPs."""

    @operation("create_run")
    async def create(
        self,
        *,
        store_id: str,
        budget: Budget,
        scope: Scope | dict[str, Any] | None = None,
        wait: bool = True,
        timeout: float | None = None,
        idempotency_key: str | None = None,
    ) -> Run:
        """Runs a Store whose crawler is ready and returns the finished Run.

        `budget` is the most PDPs to publish, or `"unlimited"` to crawl until the store is done
        or credits run out. `scope` narrows which of the Store's products the Run reads; the
        whole store when left out. The call waits up to `timeout` seconds (one hour by default)
        and raises `JobFailedError` if the Run fails. Pass `wait=False` to return the started
        Run at once.
        """
        return await self._start(
            RUN,
            "create_run",
            wait=wait,
            timeout=timeout,
            json=json_body({"store_id": store_id, "scope": scope, "budget": budget_limit(budget)}),
            idempotency_key=idempotency_key,
        )

    @operation("list_runs")
    def list(
        self,
        *,
        finished_since: Timestamp | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> AsyncPaginator[RunPage, RunSummary]:
        """Lists Runs, newest first.

        With `finished_since`, lists only the Runs finished at or after that time, oldest finish
        first: pass the last `finished_at` you processed to pick up what finished since.
        """
        return AsyncPaginator(
            self._http,
            "list_runs",
            RunPage,
            items="data",
            params={"finished_since": finished_since, "limit": limit, "cursor": cursor},
        )

    @operation("get_run")
    async def get(self, run_id: str, *, timeout: float | None = None) -> Run:
        return await self._call("get_run", Run, path_params={"run_id": run_id}, timeout=timeout)

    @operation("restart_run")
    async def restart(
        self,
        run_id: str,
        *,
        budget: int | None = None,
        wait: bool = True,
        timeout: float | None = None,
        idempotency_key: str | None = None,
    ) -> Run:
        """Restarts a stopped or failed Run before its `restartable_until`, optionally with a new
        budget, and returns it finished again.

        `budget` is the most PDPs the Run publishes across its executions; left out, it keeps its
        budget. Waits and raises like `create()`; pass `wait=False` to return at once.
        """
        return await self._start(
            RUN,
            "restart_run",
            wait=wait,
            timeout=timeout,
            path_params={"run_id": run_id},
            json=json_body({"budget": budget}),
            idempotency_key=idempotency_key,
        )

    @operation("stop_run")
    async def stop(self, run_id: str, *, timeout: float | None = None) -> Run:
        """Requests cancellation. The Run may finish its current work before it is `stopped`."""
        return await self._call("stop_run", Run, path_params={"run_id": run_id}, timeout=timeout)

    async def wait(
        self, run_id: str, *, timeout: float | None = None, poll_interval: float | None = None
    ) -> Run:
        """Waits until the Run is completed or stopped. Raises `JobFailedError` if it failed."""
        return await self._wait(RUN, run_id, timeout=timeout, poll_interval=poll_interval)
