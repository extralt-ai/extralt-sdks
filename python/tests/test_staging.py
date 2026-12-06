"""End-to-end reads against the staging API. Run with `uv run pytest -m staging`.

They need EXTRALT_API_KEY for a staging organization that already has Stores and Runs with PDPs,
and skip where it has none. They only read. Never add a call here that creates, changes or
deletes anything: the mocked tests cover those requests.
"""

from __future__ import annotations

import datetime as dt
import os

import pytest

from extralt import Extralt

pytestmark = pytest.mark.staging

BASE_URL = os.environ.get("EXTRALT_STAGING_URL", "https://api.extralt.dev")


@pytest.fixture(scope="module")
def client() -> Extralt:
    if not os.environ.get("EXTRALT_API_KEY"):
        pytest.skip("EXTRALT_API_KEY is not set")
    return Extralt(base_url=BASE_URL)


def test_reads_stores(client: Extralt) -> None:
    stores = client.stores.list(limit=5).first_page().data
    if not stores:
        pytest.skip("the staging organization has no Store")
    for store in stores:
        assert client.stores.get(store.id).id == store.id


def test_reads_schedules(client: Extralt) -> None:
    schedules = client.schedules.list(limit=5).first_page().data
    if not schedules:
        pytest.skip("the staging organization has no Schedule")
    for schedule in schedules:
        assert client.schedules.get(schedule.id).id == schedule.id


def test_reads_webhooks(client: Extralt) -> None:
    webhooks = client.webhooks.list().data
    if not webhooks:
        pytest.skip("the staging organization has no webhook")
    for webhook in webhooks[:5]:
        assert client.webhooks.get(webhook.id).id == webhook.id


def test_reads_runs_and_their_pdps(client: Extralt) -> None:
    runs = client.runs.list(limit=50).first_page().data
    for run in runs[:5]:
        assert client.runs.get(run.id).id == run.id

    # The smallest finished Run keeps the export short.
    with_pdps = [run for run in runs if run.finished and run.pdps > 0]
    if not with_pdps:
        pytest.skip("the staging organization has no finished Run with PDPs")
    run = min(with_pdps, key=lambda run: run.pdps)
    changes = client.changes.list(run_id=run.id, summary_only=True).first_page()
    assert changes.change_count >= 0

    count = client.pdps.count(run_id=run.id)
    page = client.pdps.list(run_id=run.id, limit=10).first_page()
    assert len(page.data) == min(count, 10)
    with client.pdps.export(run_id=run.id, format="jsonl") as export:
        lines = b"".join(export.iter_bytes()).splitlines()
    assert len(lines) == count

    if not page.data:
        pytest.skip("the smallest finished Run has no PDP left")
    pdp = client.pdps.get(page.data[0].id)
    assert pdp.id == page.data[0].id
    bodies = client.pdps.list_raw(pdp.id).data
    if bodies:
        assert client.pdps.get_raw(pdp.id, bodies[0].name).name == bodies[0].name


def test_reads_explore(client: Extralt) -> None:
    now = dt.datetime.now(dt.UTC)
    week_ago = now - dt.timedelta(days=7)
    assert client.coverage.get().totals is not None
    activity = client.activity.get(from_=week_ago, bucket="day")
    assert len(activity.buckets) >= 7
    events = client.activity.events(from_=week_ago, kind="price_decrease", limit=3).first_page()
    assert len(events.data) <= 3
    changes = client.changes.list(from_=week_ago, to=now, summary_only=True).first_page()
    assert changes.data == []
    assert changes.next_cursor is None
    assert changes.count >= 0
    assert changes.change_count >= 0

    stores = [store for store in client.stores.list() if store.state and store.state.currencies]
    if not stores:
        pytest.skip("the staging organization has no Store with a known currency")
    store = stores[0]
    assert store.state is not None
    country, currency = store.country, store.state.currencies[0]
    match = client.entities.search(kind="store", id=store.id)
    assert [option.id for option in match.data] == [store.id]
    assert client.facets.get(country=country).countries

    position = client.analyses.price_position(
        reference_store_id=store.id, country=country, currency=currency, limit=5
    )
    assert position.analysis_id == "price_position"
    movements = client.analyses.price_movements(
        from_=week_ago, country=country, currency=currency, store_id=store.id, limit=5
    )
    assert movements.analysis_id == "price_movements"
    availability = client.analyses.availability_changes(
        from_=week_ago, country=country, store_id=store.id, limit=5
    )
    assert availability.analysis_id == "availability_changes"
    others = [other for other in stores if other.country == country and other is not store]
    if others:
        overlap = client.analyses.assortment_overlap(
            reference_store_id=store.id,
            comparison_store_id=others[0].id,
            country=country,
            limit=5,
        )
        assert overlap.analysis_id == "assortment_overlap"

    products = client.products.list(
        country=country, condition="new", store_id=store.id, limit=1
    ).first_page()
    for product in products.data:
        assert product.variant_count >= 1
        variants = client.variants.list(
            product_id=product.product_id, country=product.country, condition="new", limit=1
        ).first_page()
        assert all(row.product_id == product.product_id for row in variants.data)
    rows = client.variants.list(country=country, condition="new", store_id=store.id, limit=1)
    for row in rows.first_page().data:
        variant = client.variants.get(row.variant_id)
        assert variant.variant_id == row.variant_id
        assert variant.reviews.listing_count >= 0
        offers = client.variants.offers(row.variant_id, limit=5)
        assert len(offers.data) <= 5
        month_ago = now - dt.timedelta(days=30)
        series = client.variants.price_series(
            row.variant_id,
            from_=month_ago,
            to=now,
            country=row.country,
            currency=row.currency,
            condition="new",
        )
        assert series.scope.variant_id == row.variant_id
        history = client.variants.history(
            row.variant_id,
            from_=month_ago,
            to=now,
            country=row.country,
            currency=row.currency,
            condition="new",
            limit=10,
        ).first_page()
        assert len(history.data) <= 10
