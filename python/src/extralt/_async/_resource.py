from __future__ import annotations

import time
from collections.abc import AsyncGenerator, Mapping
from contextlib import asynccontextmanager
from typing import Any, TypeVar

from anyio import sleep

from .._base import log
from .._constants import DEFAULT_WAIT_TIMEOUT, INITIAL_POLL_INTERVAL, MAX_POLL_INTERVAL
from .._construct import construct
from .._exceptions import APITimeoutError, JobFailedError, WaitTimeoutError
from .._jobs import J, JobKind
from ._http import AsyncHTTP
from ._streaming import AsyncBinaryStream

T = TypeVar("T")


class AsyncResource:
    def __init__(self, http: AsyncHTTP) -> None:
        self._http = http

    async def _call(self, operation_id: str, result_type: type[T], **request: Any) -> T:
        response = await self._http.request(operation_id, **request)
        return construct(result_type, response.json())

    @asynccontextmanager
    async def _download(
        self, operation_id: str, *, params: Mapping[str, Any], timeout: float | None
    ) -> AsyncGenerator[AsyncBinaryStream]:
        """Streams a binary response, which the caller reads inside the block that opens it."""
        response = await self._http.request(
            operation_id, params=params, timeout=timeout, stream=True
        )
        try:
            yield AsyncBinaryStream(response)
        finally:
            await response.aclose()

    async def _start(
        self,
        kind: JobKind[J],
        operation_id: str,
        *,
        wait: bool,
        timeout: float | None,
        **request: Any,
    ) -> J:
        """Starts a job and returns it finished, or as started when `wait` is false."""
        if not wait:
            return await self._call(operation_id, kind.model, timeout=timeout, **request)
        wait_timeout = DEFAULT_WAIT_TIMEOUT if timeout is None else timeout
        deadline = time.monotonic() + wait_timeout
        job = await self._call(
            operation_id, kind.model, timeout=self._request_timeout(deadline), **request
        )
        return await self._finish(kind, job, wait_timeout, deadline, None)

    async def _wait(
        self,
        kind: JobKind[J],
        job_id: str,
        *,
        timeout: float | None,
        poll_interval: float | None,
    ) -> J:
        wait_timeout = DEFAULT_WAIT_TIMEOUT if timeout is None else timeout
        deadline = time.monotonic() + wait_timeout
        job = await self._fetch(kind, job_id, deadline)
        return await self._finish(kind, job, wait_timeout, deadline, poll_interval)

    async def _finish(
        self,
        kind: JobKind[J],
        started: J,
        wait_timeout: float,
        deadline: float,
        poll_interval: float | None,
    ) -> J:
        """Polls a job until it is finished; a job that ends as failed raises."""
        job = started
        status = kind.status(job)
        if not kind.finished(job):
            log.info("Waiting for %s %s, %s", kind.name, job.id, status)
        interval = poll_interval or INITIAL_POLL_INTERVAL
        while not kind.finished(job):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise WaitTimeoutError(
                    f"{kind.name} {job.id} has not finished after {wait_timeout:g}s ({status}). "
                    "It keeps running on Extralt; wait() with its id resumes waiting.",
                    resource=job,
                )
            await sleep(min(interval, remaining))
            if poll_interval is None:
                interval = min(interval * 1.5, MAX_POLL_INTERVAL)
            polled = await self._poll(kind, job, deadline)
            if polled is None:
                continue  # the deadline came first: the next check gives up with the last read
            job = polled
            if kind.status(job) != status:
                status = kind.status(job)
                log.info("%s %s, %s", kind.name, job.id, status)
        if kind.failed(job):
            reason = kind.reason(job)
            detail = f": {reason}" if reason else ""
            raise JobFailedError(f"{kind.name} {job.id} ended as {status}{detail}", resource=job)
        return job

    async def _poll(self, kind: JobKind[J], job: J, deadline: float) -> J | None:
        """Reads the job again, or None once the wait's deadline has passed: a request the
        deadline cuts short can only time out."""
        if time.monotonic() >= deadline:
            return None
        try:
            return await self._fetch(kind, job.id, deadline)
        except APITimeoutError:
            if time.monotonic() >= deadline:
                return None
            raise

    async def _fetch(self, kind: JobKind[J], job_id: str, deadline: float) -> J:
        return await self._call(
            kind.get_operation,
            kind.model,
            path_params={kind.path_param: job_id},
            timeout=self._request_timeout(deadline),
        )

    def _request_timeout(self, deadline: float) -> float:
        """One request never outlasts the client's timeout or what is left of the wait."""
        return max(min(self._http.timeout, deadline - time.monotonic()), 0.001)
