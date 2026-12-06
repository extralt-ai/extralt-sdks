"""The jobs a call can wait for: a Store's crawler build, a Run and an Import.

Each kind says how to fetch the job by id and how to read where it stands, so that the wait loop
in `_resource.py` treats them all alike.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Generic, Protocol, TypeVar

from .types import Import, Run, Store


class Identified(Protocol):
    @property
    def id(self) -> str: ...


J = TypeVar("J", bound=Identified)


@dataclass(frozen=True)
class JobKind(Generic[J]):
    name: str
    """Names the job in progress logs and errors, followed by its id."""
    model: type[J]
    get_operation: str
    """The operation that fetches the job by id."""
    path_param: str
    """The id's path parameter in `get_operation`."""
    status: Callable[[J], str]
    """Where the job stands, in words for logs and errors."""
    finished: Callable[[J], bool]
    failed: Callable[[J], bool]
    """Whether a finished job failed, which raises `JobFailedError`."""
    reason: Callable[[J], str | None]
    """Why a failed job failed."""


FAILED_STATUSES = frozenset({"failed", "validation_failed"})
CRAWLER_BUILDING = frozenset({"pending", "building"})

RUN = JobKind(
    name="Run",
    model=Run,
    get_operation="get_run",
    path_param="run_id",
    status=lambda run: run.status,
    finished=lambda run: run.finished,
    failed=lambda run: run.status in FAILED_STATUSES,
    reason=lambda run: run.status_reason,
)

IMPORT = JobKind(
    name="Import",
    model=Import,
    get_operation="get_import",
    path_param="import_id",
    status=lambda job: job.status,
    finished=lambda job: job.finished,
    failed=lambda job: job.status in FAILED_STATUSES,
    reason=lambda job: job.status_reason,
)


def _crawler_failure(store: Store) -> str | None:
    """The crawler's reason, followed by the kind of refusal when the build refused the store."""
    crawler = store.crawler
    if crawler.refusal and crawler.status_reason:
        return f"{crawler.status_reason} ({crawler.refusal})"
    return crawler.status_reason or crawler.refusal


STORE = JobKind(
    name="Store",
    model=Store,
    get_operation="get_store",
    path_param="store_id",
    status=lambda store: f"crawler {store.crawler.status}",
    # A crawler that is `none` has no build under way, as for a Store only Imports read.
    finished=lambda store: store.crawler.status not in CRAWLER_BUILDING,
    failed=lambda store: store.crawler.status == "failed",
    reason=_crawler_failure,
)
