from __future__ import annotations

from typing import Any

from ..._base import NOT_GIVEN, Budget, NotGiven, budget_limit, json_body, update_body
from ..._operation import operation
from ...types import Cadence, Schedule, SchedulePage, Scope
from .._pagination import AsyncPaginator
from .._resource import AsyncResource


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
