from __future__ import annotations

import json
import logging
import time
from pathlib import Path

import httpx
import pytest

from extralt import AsyncExtralt, Extralt, JobFailedError, WaitTimeoutError

from . import spec

STORE_ID = "example-store.com-US"


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    delays: list[float] = []
    monkeypatch.setattr("extralt._sync._resource.sleep", delays.append)
    return delays


def client(handler: httpx.MockTransport) -> Extralt:
    return Extralt(api_key="k", http_client=httpx.Client(transport=handler))


def example(operation_id: str, **fields: object) -> dict[str, object]:
    _, schema = spec.success_response(operation_id)
    assert schema is not None
    return {**spec.example(schema), **fields}


def run(**fields: object) -> dict[str, object]:
    return example("get_run", **fields)


def store(status: str, **crawler: object) -> dict[str, object]:
    """A Store whose crawler is `status`, with the rest of its crawler as given."""
    defaults = spec.example(spec.components()["schemas"]["StoreCrawler"])
    return example("get_store", id=STORE_ID, crawler={**defaults, "status": status, **crawler})


def test_iterating_a_list_follows_cursors_across_pages() -> None:
    cursors: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        cursor = request.url.params.get("cursor")
        cursors.append(cursor)
        if cursor is None:
            return httpx.Response(
                200, json={"data": [run(id="a"), run(id="b")], "next_cursor": "2"}
            )
        return httpx.Response(200, json={"data": [run(id="c")], "next_cursor": None})

    runs = client(httpx.MockTransport(handler)).runs.list(limit=2)
    assert [summary.id for summary in runs] == ["a", "b", "c"]
    assert cursors == [None, "2"]


@pytest.mark.anyio
async def test_async_iteration_follows_cursors_too() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.params.get("cursor") is None:
            return httpx.Response(200, json={"data": [run(id="a")], "next_cursor": "2"})
        return httpx.Response(200, json={"data": [run(id="b")], "next_cursor": None})

    async with AsyncExtralt(
        api_key="k", http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler))
    ) as extralt:
        assert [summary.id async for summary in extralt.runs.list()] == ["a", "b"]


def test_changes_page_through_groups_keeping_the_first_pages_range() -> None:
    sent: list[httpx.QueryParams] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(request.url.params)
        last = "cursor" in request.url.params
        group = spec.example(spec.components()["schemas"]["ChangeGroup"])
        return httpx.Response(
            200,
            json=example(
                "list_changes",
                data=[{**group, "observation_id": "2" if last else "1"}],
                next_cursor=None if last else "2",
            ),
        )

    groups = client(httpx.MockTransport(handler)).changes.list(
        from_="2026-01-01T00:00:00Z", to="2026-01-31T00:00:00Z", kind="price_decrease"
    )
    assert [group.observation_id for group in groups] == ["1", "2"]
    assert [dict(params) for params in sent] == [
        {"from": "2026-01-01T00:00:00Z", "to": "2026-01-31T00:00:00Z", "kind": "price_decrease"},
        {
            "from": "2026-01-01T00:00:00Z",
            "to": "2026-01-31T00:00:00Z",
            "kind": "price_decrease",
            "cursor": "2",
        },
    ]


def test_a_runs_changes_need_no_range() -> None:
    sent: list[httpx.QueryParams] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(request.url.params)
        return httpx.Response(200, json=example("list_changes", next_cursor=None))

    page = client(httpx.MockTransport(handler)).changes.list(run_id="run_1").first_page()
    assert [dict(params) for params in sent] == [{"run_id": "run_1"}]
    assert page.data[0].members[0].id


def test_wait_polls_until_finished_with_backoff(no_sleep: list[float]) -> None:
    states = iter(
        [run(status="running", finished=False)] * 3 + [run(status="completed", finished=True)]
    )

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=next(states))

    result = client(httpx.MockTransport(handler)).runs.wait("run_1")
    assert result.status == "completed"
    assert no_sleep == [2.0, 3.0, 4.5]


def test_wait_gives_up_with_the_job_still_running() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=run(status="running", finished=False))

    with pytest.raises(WaitTimeoutError) as raised:
        client(httpx.MockTransport(handler)).runs.wait("run_1", timeout=0)
    assert raised.value.resource.status == "running"


def test_wait_gives_up_when_its_deadline_cuts_a_poll_short() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if len(requests) > 1:  # outlasts what is left of the wait
            time.sleep(0.25)
            raise httpx.ReadTimeout("timed out", request=request)
        return httpx.Response(200, json=run(status="running", finished=False))

    transport = httpx.Client(transport=httpx.MockTransport(handler))
    extralt = Extralt(api_key="k", max_retries=0, http_client=transport)
    with pytest.raises(WaitTimeoutError) as raised:
        extralt.runs.wait("run_1", timeout=0.2)
    assert raised.value.resource.status == "running"


def test_starting_a_job_returns_it_finished(caplog: pytest.LogCaptureFixture) -> None:
    states = iter(
        [
            run(id="run_1", status="pending", finished=False),
            run(id="run_1", status="running", finished=False),
            run(id="run_1", status="completed", finished=True),
        ]
    )
    requests: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(f"{request.method} {request.url.path}")
        return httpx.Response(200, json=next(states))

    with caplog.at_level(logging.INFO, logger="extralt"):
        result = client(httpx.MockTransport(handler)).runs.create(store_id=STORE_ID, budget=5)
    assert result.status == "completed"
    assert requests == ["POST /v1/runs", "GET /v1/runs/run_1", "GET /v1/runs/run_1"]
    assert [record.getMessage() for record in caplog.records] == [
        "Waiting for Run run_1, pending",
        "Run run_1, running",
        "Run run_1, completed",
    ]


def test_starting_a_job_without_waiting_returns_it_as_started() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=run(status="pending", finished=False))

    result = client(httpx.MockTransport(handler)).runs.create(
        store_id=STORE_ID, budget=5, wait=False
    )
    assert (result.status, len(requests)) == ("pending", 1)


def test_starting_a_job_gives_up_within_its_timeout() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=run(status="running", finished=False))

    with pytest.raises(WaitTimeoutError) as raised:
        client(httpx.MockTransport(handler)).runs.create(store_id=STORE_ID, budget=5, timeout=0)
    assert raised.value.resource.status == "running"


@pytest.mark.parametrize(
    ("operation_id", "status"), [("get_run", "failed"), ("get_import", "validation_failed")]
)
def test_a_job_that_ends_as_failed_raises_with_its_reason(operation_id: str, status: str) -> None:
    job = example(
        operation_id,
        id="job_1",
        status=status,
        finished=True,
        status_reason="The store blocked the crawl",
    )
    paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        return httpx.Response(200, json=job)

    extralt = client(httpx.MockTransport(handler))
    wait = extralt.runs.wait if operation_id == "get_run" else extralt.imports.wait

    with pytest.raises(JobFailedError, match="The store blocked the crawl") as raised:
        wait("job_1")
    assert raised.value.resource.status == status
    assert paths == ["/v1/runs/job_1" if operation_id == "get_run" else "/v1/imports/job_1"]


def test_a_stopped_job_is_returned() -> None:
    stopped = run(status="stopped", finished=True)
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json=stopped))

    assert client(transport).runs.wait("run_1").status == "stopped"


def test_adding_a_store_waits_for_its_crawler(caplog: pytest.LogCaptureFixture) -> None:
    states = iter([store("pending"), store("building"), store("ready")])
    requests: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(f"{request.method} {request.url.path}")
        return httpx.Response(201 if request.method == "POST" else 200, json=next(states))

    with caplog.at_level(logging.INFO, logger="extralt"):
        result = client(httpx.MockTransport(handler)).stores.create(
            url="https://www.example-store.com", country="US"
        )
    assert result.crawler.status == "ready"
    assert requests == [
        "POST /v1/stores",
        f"GET /v1/stores/{STORE_ID}",
        f"GET /v1/stores/{STORE_ID}",
    ]
    assert [record.getMessage() for record in caplog.records] == [
        f"Waiting for Store {STORE_ID}, crawler pending",
        f"Store {STORE_ID}, crawler building",
        f"Store {STORE_ID}, crawler ready",
    ]


def test_a_store_whose_build_failed_raises_with_its_refusal() -> None:
    failed = store(
        "failed", refusal="not_store", status_reason="The page doesn't sell products online"
    )
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json=failed))

    with pytest.raises(JobFailedError) as raised:
        client(transport).stores.wait(STORE_ID)
    assert "not_store" in str(raised.value)
    assert "The page doesn't sell products online" in str(raised.value)
    assert raised.value.resource.id == STORE_ID
    assert raised.value.resource.crawler.refusal == "not_store"


@pytest.mark.parametrize("status", ["ready", "none"])
def test_a_store_without_a_build_under_way_is_returned_as_it_is(status: str) -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=store(status))

    result = client(httpx.MockTransport(handler)).stores.wait(STORE_ID)
    assert (result.crawler.status, len(requests)) == (status, 1)


def test_waiting_for_a_store_gives_up_with_its_crawler_still_building() -> None:
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json=store("building")))

    with pytest.raises(WaitTimeoutError) as raised:
        client(transport).stores.wait(STORE_ID, timeout=0)
    assert raised.value.resource.crawler.status == "building"


def test_a_run_needs_a_budget_and_unlimited_sends_none() -> None:
    bodies: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.read()))
        return httpx.Response(200, json=run(status="completed", finished=True))

    runs = client(httpx.MockTransport(handler)).runs
    with pytest.raises(TypeError, match="budget"):
        runs.create(store_id=STORE_ID, budget=None)  # ty: ignore[invalid-argument-type]
    assert bodies == []

    runs.create(store_id=STORE_ID, budget="unlimited")
    runs.create(store_id=STORE_ID, budget=5, scope={"products": "new"})
    assert bodies == [
        {"store_id": STORE_ID},
        {"store_id": STORE_ID, "scope": {"products": "new"}, "budget": 5},
    ]


def test_import_streams_a_file_with_its_media_type(tmp_path: Path) -> None:
    catalog = tmp_path / "catalog.csv"
    catalog.write_bytes(b"sku,title\n1,Shoe\n")
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        request.read()
        seen.append(request)
        return httpx.Response(202, json=example("get_import"))

    client(httpx.MockTransport(handler)).imports.create(
        catalog, store_host="www.example-store.com", country="US", wait=False
    )
    assert seen[0].content == b"sku,title\n1,Shoe\n"
    assert seen[0].headers["content-type"] == "text/csv"
    assert seen[0].url.params["file_name"] == "catalog.csv"
    assert seen[0].url.params["store_host"] == "www.example-store.com"


@pytest.mark.anyio
async def test_an_async_import_streams_a_file_larger_than_a_chunk(tmp_path: Path) -> None:
    catalog = tmp_path / "catalog.jsonl"
    catalog.write_bytes(b'{"sku":"1"}\n' * 300_000)  # over three 1 MiB chunks
    received: list[bytes] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        received.append(await request.aread())
        return httpx.Response(202, json=example("get_import"))

    transport = httpx.MockTransport(handler)
    async with AsyncExtralt(
        api_key="k", http_client=httpx.AsyncClient(transport=transport)
    ) as extralt:
        await extralt.imports.create(catalog, store_host="www.example-store.com", wait=False)
    assert received == [catalog.read_bytes()]


def test_counting_pdps_returns_the_number() -> None:
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json={"count": 1250}))

    assert client(transport).pdps.count(run_id="run_1") == 1250


def export_response(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, content=b'{"id":"a"}\n{"id":"b"}\n')


def test_an_export_writes_its_stream_to_a_file(tmp_path: Path) -> None:
    target = tmp_path / "pdps.jsonl"
    pdps = client(httpx.MockTransport(export_response)).pdps
    with pdps.export(run_id="run_1", format="jsonl") as export:
        export.write_to(target)
    assert target.read_bytes() == b'{"id":"a"}\n{"id":"b"}\n'


@pytest.mark.anyio
async def test_an_async_export_writes_its_stream_to_a_file(tmp_path: Path) -> None:
    target = tmp_path / "pdps.jsonl"
    transport = httpx.MockTransport(export_response)
    async with (
        AsyncExtralt(api_key="k", http_client=httpx.AsyncClient(transport=transport)) as extralt,
        extralt.pdps.export(run_id="run_1", format="jsonl") as export,
    ):
        await export.write_to(target)
    assert target.read_bytes() == b'{"id":"a"}\n{"id":"b"}\n'


def test_update_sends_only_given_fields_and_explicit_nulls() -> None:
    bodies: list[object] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.read()))
        return httpx.Response(200, json=example("update_schedule"))

    client(httpx.MockTransport(handler)).schedules.update(
        "schedule_1", name="Weekly", scope={}, budget="unlimited"
    )
    assert bodies == [{"name": "Weekly", "scope": {}, "budget": None}]
