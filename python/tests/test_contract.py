"""Checks every SDK method against the OpenAPI snapshot it is generated from."""

from __future__ import annotations

import datetime as dt
import inspect
from collections.abc import Callable
from decimal import Decimal
from typing import Any

import httpx
import pytest
from pydantic import BaseModel

from extralt import AsyncExtralt, Extralt
from extralt._async._resource import AsyncResource
from extralt._sync._resource import Resource
from extralt.types import Cadence, Scope

from . import spec


def sdk_methods(client: Extralt | AsyncExtralt) -> dict[str, str]:
    """Operation ID to the SDK method that exposes it."""
    found: dict[str, str] = {}
    for resource_name, resource in vars(client).items():
        if not isinstance(resource, (Resource, AsyncResource)):
            continue
        for name, member in inspect.getmembers(type(resource)):
            operation_id = getattr(member, "__extralt_operation__", None)
            if operation_id:
                assert operation_id not in found, f"{operation_id} has two methods"
                found[operation_id] = f"{resource_name}.{name}"
    return found


@pytest.mark.parametrize("client_class", [Extralt, AsyncExtralt])
def test_every_operation_has_exactly_one_method(client_class: type) -> None:
    assert set(sdk_methods(client_class(api_key="k"))) == set(spec.operations())


# Arguments of the SDK's own: the upload and its media type, how long to wait, and the timeout.
SDK_ARGUMENTS = frozenset({"self", "file", "content_type", "wait", "timeout"})


def documented_parameters(operation_id: str) -> set[str]:
    """The operation's path, query and header parameters and JSON body fields, as Python names."""
    _, _, operation = spec.operations()[operation_id]
    names = {
        parameter["name"].lower().replace("-", "_") for parameter in operation.get("parameters", [])
    }
    content = operation.get("requestBody", {}).get("content", {})
    body = content.get("application/json", {}).get("schema")
    if body is not None:
        if "$ref" in body:
            body = spec.components()["schemas"][body["$ref"].split("/")[-1]]
        names |= set(body.get("properties", {}))
    return names


@pytest.mark.parametrize("operation_id", sorted(spec.operations()))
def test_every_method_takes_every_documented_parameter(operation_id: str) -> None:
    client = Extralt(api_key="k")
    path = sdk_methods(client)[operation_id]
    resource_name, method_name = path.split(".")
    method = getattr(type(getattr(client, resource_name)), method_name)
    # `from_` stands for `from`, a Python keyword.
    taken = {name.rstrip("_") for name in inspect.signature(method).parameters} - SDK_ARGUMENTS
    documented = documented_parameters(operation_id)
    assert not documented - taken, f"{path}() does not take {sorted(documented - taken)}"
    assert not taken - documented, f"{path}() takes undocumented {sorted(taken - documented)}"


START = dt.datetime(2026, 1, 1, tzinfo=dt.UTC)

Call = Callable[[Extralt], Any]
CALLS: dict[str, Call] = {
    "create_store": lambda c: c.stores.create(
        url="https://www.example-store.com", country="US", own=True, wait=False
    ),
    "list_stores": lambda c: c.stores.list(max_staleness_days=30, limit=10).first_page(),
    "get_store": lambda c: c.stores.get("example-store.com-US", max_staleness_days=7),
    "update_store": lambda c: c.stores.update("example-store.com-US", own=False),
    "untrack_store": lambda c: c.stores.untrack("example-store.com-US"),
    "create_run": lambda c: c.runs.create(
        store_id="example-store.com-US",
        scope=Scope(pages=["https://www.example-store.com/collections/running"]),
        budget=5,
        wait=False,
    ),
    "list_runs": lambda c: c.runs.list(
        finished_since="2026-01-31T00:00:00Z", limit=10, cursor="c"
    ).first_page(),
    "get_run": lambda c: c.runs.get("run_1"),
    "restart_run": lambda c: c.runs.restart("run_1", budget=3, wait=False),
    "stop_run": lambda c: c.runs.stop("run_1"),
    "create_schedule": lambda c: c.schedules.create(
        store_id="example-store.com-US",
        cadence=Cadence(interval_amount=1, interval_unit="day"),
        name="Daily",
        scope={"products": "known", "not_read_within_hours": 24},
        budget=10,
    ),
    "list_schedules": lambda c: c.schedules.list().first_page(),
    "get_schedule": lambda c: c.schedules.get("schedule_1"),
    "update_schedule": lambda c: c.schedules.update(
        "schedule_1",
        cadence={"interval_amount": 2, "interval_unit": "week"},
        scope={},
        budget="unlimited",
    ),
    "pause_schedule": lambda c: c.schedules.pause("schedule_1"),
    "resume_schedule": lambda c: c.schedules.resume("schedule_1"),
    "delete_schedule": lambda c: c.schedules.delete("schedule_1"),
    "list_pdps": lambda c: c.pdps.list(run_id="run_1", latest=True, limit=10).first_page(),
    "count_pdps": lambda c: c.pdps.count(store_id="example-store.com-US"),
    "export_pdps": lambda c: _export(c),
    "get_pdp": lambda c: c.pdps.get("234070802181193728"),
    "list_pdp_raw": lambda c: c.pdps.list_raw("234070802181193728"),
    "get_pdp_raw": lambda c: c.pdps.get_raw("234070802181193728", "page"),
    "create_import": lambda c: c.imports.create(
        b"sku,title\n1,Shoe\n",
        store_host="www.example-store.com",
        file_name="catalog.csv",
        country="US",
        wait=False,
    ),
    "get_import": lambda c: c.imports.get("import_1"),
    "search_entities": lambda c: c.entities.search(kind="listing", search="shoe"),
    "list_changes": lambda c: c.changes.list(
        from_=START,
        to=START + dt.timedelta(days=30),
        kind="price_decrease,sale_started",
        store_id="example-store.com-US,example-outlet.com-US",
        condition="unknown",
        source_kind="run",
        not_carried_by="example-outlet.com-US",
        grain="product",
        sort="largest",
        limit=50,
    ).first_page(),
    "get_changes_summary": lambda c: c.changes.summary(
        from_=START, group_by="vertical", category_id="aa-8-8", include_implied=True, limit=20
    ),
    "compare_stores": lambda c: c.compare.stores(
        country="US", compare_from="example-store.com-US", below_by=5, min_stores=2
    ),
    "compare_store": lambda c: c.compare.store(
        "example-outlet.com-US",
        compare_from="example-store.com-US",
        group_by="price",
        price_bands="25,50,100",
        limit=10,
    ),
    "compare_range": lambda c: c.compare.range(
        compare_from="example-store.com-US", only="yours", vertical_id="aa", group_by="brand"
    ),
    "compare_prices": lambda c: c.compare.prices(
        compare_from="example-store.com-US",
        price_at="example-store.com-US",
        min_price=Decimal("49.99"),
        max_price=200,
        group_by="category",
    ),
    "list_products": lambda c: c.products.list(
        country="US",
        currency="USD",
        brand="Northwind",
        carried_by="example-store.com-US",
        not_carried_by="example-outlet.com-US",
        compare_from="example-store.com-US",
        below_by=Decimal("2.5"),
        sort="gap_desc",
        limit=25,
    ).first_page(),
    "get_product_facets": lambda c: c.products.facets(
        country="US", q="trail runner", on_sale_at="example-store.com-US", limit=20
    ),
    "list_variants": lambda c: c.variants.list(
        product_id="233680273479376896",
        in_stock_at="example-store.com-US",
        max_stores=1,
        price_at="example-store.com-US",
        min_price="49.99",
        stores="example-store.com-US",
        sort="spread",
        limit=25,
    ).first_page(),
    "export_variants": lambda c: _export_variants(c),
    "get_variant": lambda c: c.variants.get("9007199254740993"),
    "list_variant_offers": lambda c: c.variants.offers("1", limit=25),
    "list_variant_history": lambda c: c.variants.history(
        "1",
        from_=START,
        to=START + dt.timedelta(days=30),
        currency="USD",
        condition="new",
        interval="raw",
    ).first_page(),
    "get_variant_price_series": lambda c: c.variants.price_series(
        "1", from_=START, to=START + dt.timedelta(days=30)
    ),
    "create_webhook": lambda c: c.webhooks.create(
        url="https://hooks.example.com/extralt",
        event_types=["store.failed", "run.completed", "run.changes"],
        description="Price alerts workflow",
    ),
    "list_webhooks": lambda c: c.webhooks.list(),
    "get_webhook": lambda c: c.webhooks.get("webhook_1"),
    "delete_webhook": lambda c: c.webhooks.delete("webhook_1"),
    "test_webhook": lambda c: c.webhooks.test("webhook_1"),
}


def _export(client: Extralt) -> bytes:
    with client.pdps.export(run_id="run_1", format="jsonl", include_raw=True) as stream:
        return b"".join(stream.iter_bytes())


def _export_variants(client: Extralt) -> bytes:
    with client.variants.export(
        country="US", on_sale_at="example-store.com-US", format="parquet"
    ) as stream:
        return b"".join(stream.iter_bytes())


def test_every_implemented_operation_has_a_contract_case() -> None:
    assert set(CALLS) == set(sdk_methods(Extralt(api_key="k")))


def respond(operation_id: str, *, future: bool) -> Callable[[httpx.Request], httpx.Response]:
    status, schema = spec.success_response(operation_id)

    def handler(request: httpx.Request) -> httpx.Response:
        if schema is None:
            return httpx.Response(status, content=b"" if status == 204 else b"binary")
        return httpx.Response(status, json=spec.example(schema, future=future))

    return handler


@pytest.mark.parametrize("operation_id", sorted(CALLS))
def test_requests_match_the_spec(operation_id: str) -> None:
    sent: list[httpx.Request] = []
    handler = respond(operation_id, future=False)

    def record(request: httpx.Request) -> httpx.Response:
        request.read()
        sent.append(request)
        return handler(request)

    client = Extralt(api_key="k", http_client=httpx.Client(transport=httpx.MockTransport(record)))
    CALLS[operation_id](client)
    assert len(sent) == 1
    spec.assert_request_matches(operation_id, sent[0])


@pytest.mark.parametrize("future", [False, True], ids=["current", "future"])
@pytest.mark.parametrize("operation_id", sorted(CALLS))
def test_responses_parse_including_later_additions(operation_id: str, future: bool) -> None:
    client = Extralt(
        api_key="k",
        http_client=httpx.Client(
            transport=httpx.MockTransport(respond(operation_id, future=future))
        ),
    )
    result = CALLS[operation_id](client)
    _, schema = spec.success_response(operation_id)
    if schema is not None and "$ref" in schema:
        assert isinstance(result, (BaseModel, int))
        if isinstance(result, BaseModel):
            assert (result.model_extra or {}).get("field_added_later") == (
                {"nested": True} if future else None
            )
