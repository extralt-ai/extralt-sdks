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
    changes = client.changes.summary(run_id=run.id)
    assert all(total.count > 0 for total in changes.totals)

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


def test_reads_changes(client: Extralt) -> None:
    now = dt.datetime.now(dt.UTC)
    week_ago = now - dt.timedelta(days=7)
    summary = client.changes.summary(from_=week_ago, to=now, group_by="day", limit=3)
    assert summary.group_by == "day"
    assert len(summary.groups) <= 3
    assert summary.group_count >= len(summary.groups)
    page = client.changes.list(from_=week_ago, to=now, limit=3).first_page()
    assert len(page.data) <= 3
    for group in page.data:
        assert group.count >= len(group.members) > 0


def test_reads_the_market(client: Extralt) -> None:
    # Every call below leaves the market out, so the API picks the same default market for each.
    facets = client.products.facets(limit=5)
    if facets.market is None:
        pytest.skip("the staging organization has no market")
    market = facets.market
    assert [option.value for option in facets.countries]
    comparison = client.compare.stores()
    assert comparison.market == market
    stores = comparison.data
    if not stores:
        pytest.skip("the staging organization's market has no Store")
    store_id = stores[0].store_id
    match = client.entities.search(kind="store", id=store_id)
    assert [option.id for option in match.data] == [store_id]

    products = client.products.list(carried_by=store_id, limit=1).first_page()
    assert products.market == market
    for product in products.data:
        assert store_id in [cell.store_id for cell in product.stores]
        variants = client.variants.list(product_id=product.product_id, limit=1).first_page()
        assert all(row.product_id == product.product_id for row in variants.data)

    rows = client.variants.list(carried_by=store_id, limit=1).first_page().data
    if not rows:
        pytest.skip("the Store has no Variant in its market")
    row = rows[0]
    with client.variants.export(variant_id=row.variant_id, format="jsonl") as export:
        lines = b"".join(export.iter_bytes()).splitlines()
    assert len(lines) == len(row.stores)

    variant = client.variants.get(row.variant_id)
    assert variant.variant_id == row.variant_id
    assert variant.reviews.listing_count >= 0
    offers = client.variants.offers(row.variant_id, limit=5)
    assert len(offers.data) <= 5
    now = dt.datetime.now(dt.UTC)
    month_ago = now - dt.timedelta(days=30)
    series = client.variants.price_series(row.variant_id, from_=month_ago, to=now)
    assert series.scope.variant_id == row.variant_id
    history = client.variants.history(
        row.variant_id, from_=month_ago, to=now, currency=market.currency, limit=10
    ).first_page()
    assert len(history.data) <= 10


def test_compares_stores(client: Extralt) -> None:
    stores = client.compare.stores().data
    if not stores:
        pytest.skip("the staging organization has no market")
    own, other = stores[0].store_id, stores[-1].store_id

    compare_from = own if own != other else None  # a market can have a single Store
    one = client.compare.store(other, compare_from=compare_from, group_by="brand", limit=3)
    assert {store.store_id for store in one.data} <= {own, other}
    assert len(one.groups) <= 3
    assert one.group_count >= len(one.groups)

    gaps = client.compare.range(compare_from=own, limit=3)
    assert gaps.lacked is not None
    assert gaps.lacked.count >= gaps.lacked.at_two_or_more_stores
    assert len(gaps.lacked.top) <= 10
    assert client.compare.range(compare_from=own, only="yours", limit=3).lacked is None

    bands = client.compare.prices(group_by="price", price_bands="50,100").groups
    assert {group.key for group in bands} <= {"0-50", "50-100", "100-", "none"}
