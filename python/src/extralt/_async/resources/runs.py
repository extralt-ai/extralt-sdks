from __future__ import annotations

from typing import Any

from ..._base import NOT_GIVEN, Budget, NotGiven, Timestamp, budget_limit, json_body, update_body
from ..._jobs import RUN
from ..._operation import operation
from ...types import Cadence, Run, RunPage, RunSummary, Schedule, SchedulePage, Scope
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


class AsyncSchedules(AsyncResource):
    """Recurring Runs of a Store."""

    @operation("create_schedule")
    async def create(
        self,
        *,
        store_id: str,
        cadence: Cadence | dict[str, Any],
        budget: Budget,
        name: str | None = None,
        scope: Scope | dict[str, Any] | None = None,
        idempotency_key: str | None = None,
        timeout: float | None = None,
    ) -> Schedule:
        """Schedules Runs of a Store whose crawler is ready. `budget` and `scope` apply to each
        Run, as in `runs.create`."""
        return await self._call(
            "create_schedule",
            Schedule,
            json=json_body(
                {
                    "store_id": store_id,
                    "cadence": cadence,
                    "name": name,
                    "scope": scope,
                    "budget": budget_limit(budget),
                }
            ),
            idempotency_key=idempotency_key,
            timeout=timeout,
        )

    @operation("list_schedules")
    def list(
        self, *, limit: int | None = None, cursor: str | None = None
    ) -> AsyncPaginator[SchedulePage, Schedule]:
        return AsyncPaginator(
            self._http,
            "list_schedules",
            SchedulePage,
            items="data",
            params={"limit": limit, "cursor": cursor},
        )

    @operation("get_schedule")
    async def get(self, schedule_id: str, *, timeout: float | None = None) -> Schedule:
        return await self._call(
            "get_schedule", Schedule, path_params={"schedule_id": schedule_id}, timeout=timeout
        )

    @operation("update_schedule")
    async def update(
        self,
        schedule_id: str,
        *,
        store_id: str | NotGiven = NOT_GIVEN,
        cadence: Cadence | dict[str, Any] | NotGiven = NOT_GIVEN,
        name: str | NotGiven = NOT_GIVEN,
        scope: Scope | dict[str, Any] | NotGiven = NOT_GIVEN,
        budget: Budget | NotGiven = NOT_GIVEN,
        timeout: float | None = None,
    ) -> Schedule:
        """Changes only the arguments passed.

        `scope` replaces the whole Scope, `{}` for the whole store, and `budget="unlimited"`
        removes the limit.
        """
        return await self._call(
            "update_schedule",
            Schedule,
            path_params={"schedule_id": schedule_id},
            json=update_body(
                {
                    "store_id": store_id,
                    "cadence": cadence,
                    "name": name,
                    "scope": scope,
                    "budget": budget if isinstance(budget, NotGiven) else budget_limit(budget),
                }
            ),
            timeout=timeout,
        )

    @operation("pause_schedule")
    async def pause(self, schedule_id: str, *, timeout: float | None = None) -> Schedule:
        return await self._call(
            "pause_schedule", Schedule, path_params={"schedule_id": schedule_id}, timeout=timeout
        )

    @operation("resume_schedule")
    async def resume(self, schedule_id: str, *, timeout: float | None = None) -> Schedule:
        return await self._call(
            "resume_schedule", Schedule, path_params={"schedule_id": schedule_id}, timeout=timeout
        )

    @operation("delete_schedule")
    async def delete(self, schedule_id: str, *, timeout: float | None = None) -> None:
        await self._http.request(
            "delete_schedule", path_params={"schedule_id": schedule_id}, timeout=timeout
        )
