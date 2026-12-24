# Extralt Python SDK

The Python client for the [Extralt API](https://extralt.com/docs). It is typed, has a synchronous
and an asynchronous client with the same methods, and retries safely on its own.

[Documentation](https://extralt.com/docs/using-the-api/sdks) ·
[API reference](https://api.extralt.com/docs) ·
[Changelog](https://github.com/extralt-ai/extralt-sdks/blob/main/python/CHANGELOG.md)

```bash
pip install extralt
```

It needs Python 3.11 or later and an
[API key](https://extralt.com/docs/guides/account-setup), which it reads from the
`EXTRALT_API_KEY` environment variable.

## Usage

```python
from extralt import Extralt

client = Extralt()  # reads EXTRALT_API_KEY

store = client.stores.create(url="https://www.example-store.com", country="US")
run = client.runs.create(store_id=store.id, budget=100)

for pdp in client.pdps.list(run_id=run.id):
    print(pdp.title, pdp.url)
```

Each call returns once its work is done: the Store's crawler is built and the Run has finished
before the next line runs. A Store is a store's website in one country, named `{host}-{COUNTRY}`
such as `example-store.com-US`. A Run reads its products, and each PDP is one read of a product
detail page: its content, SKUs and offers.

The asynchronous client has the same methods:

```python
from extralt import AsyncExtralt

async with AsyncExtralt() as client:
    run = await client.runs.get(run_id)
    async for pdp in client.pdps.list(run_id=run.id):
        print(pdp.title)
```

## Configuration

```python
client = Extralt(
    api_key="...",  # defaults to EXTRALT_API_KEY
    timeout=60.0,  # seconds per request
    max_retries=2,
)
```

To go through a proxy, trust custom certificates or use your own transport, pass an
`httpx.Client` as `http_client` (an `httpx.AsyncClient` to the asynchronous client).

Set `EXTRALT_LOG=info` to log each job's progress and every retry, or `debug` to add every
response. You can also configure the `extralt` logger yourself. API keys are never logged.

## Lists

`list()` returns a paginator. Iterating it fetches pages as needed:

```python
for store in client.stores.list():
    ...

page = client.runs.list(limit=50).first_page()
print(len(page.data), page.next_cursor)

for page in client.pdps.list(store_id=store.id, latest=True).pages():
    ...  # each Listing's latest PDP: the page as it is now
```

## Jobs

Building a Store's crawler, a Run and an Import each take minutes. The call that starts one
polls with backoff and returns it finished, within one hour or the `timeout` you pass.

- A Store's job is its crawler's build: the call waits while `crawler.status` is `pending` or
  `building`. A build that refuses the store, for example a page that doesn't sell online, ends
  as `failed` with the kind of refusal in `crawler.refusal` and the reason in
  `crawler.status_reason`. A Store whose crawler is `none`, with no build under way, is returned
  as it is.
- A job that ends as `failed` raises `JobFailedError`, with the Store, Run or Import in
  `.resource`. A Run that was stopped is returned.
- When the time runs out, `WaitTimeoutError` carries the job in `.resource`. The job keeps
  running on Extralt, and `wait()` with its id resumes waiting.
- A Run needs a `budget`: the most PDPs to publish, or `"unlimited"` to crawl until the store is
  done or credits run out. Its `scope` narrows which of the Store's products it reads; it reads
  the whole store when left out.

```python
from extralt import JobFailedError, WaitTimeoutError

try:
    store = client.stores.create(url="https://www.example-store.com", country="US")
except JobFailedError as error:
    crawler = error.resource.crawler
    print(crawler.refusal, crawler.status_reason)  # not_store, and why

try:
    run = client.runs.create(
        store_id=store.id,
        budget=100,
        scope={"pages": ["https://www.example-store.com/collections/running"]},
        timeout=600,
    )
except JobFailedError as error:
    print(error.resource.status_reason)
except WaitTimeoutError as error:
    print(f"{error.resource.id} is still running")
```

To start a job without waiting for it, for example from a web request, pass `wait=False` and
wait for it elsewhere with its id:

```python
started = client.runs.create(store_id=store.id, budget=100, wait=False)
finished = client.runs.wait(started.id)
```

## Files

An export is a stream: write it to a file, or read it in chunks with `iter_bytes()`. An import
is streamed from disk.

```python
with client.pdps.export(run_id=run.id, format="parquet") as export:
    export.write_to("pdps.parquet")

with client.variants.export(carried_by=store.id, format="jsonl") as export:
    export.write_to("variants.jsonl")  # a line per Variant and Store

imported = client.imports.create("catalog.csv", store_host="www.example-store.com", country="US")
```

An Import reads every record into the Store of `store_host` and `country`, and adds that Store
when the organization has none. Its crawler stays `none` until `stores.create()` builds it.

## Analytics

Analytics reads the observed market across Stores: Products and Variants with each Store's
prices, stock and sales, how the Stores compare, offers and Changes.

```python
import datetime as dt

facets = client.products.facets()
print(facets.market, [brand.label for brand in facets.brands])  # the market and its filters

products = client.products.list(carried_by=store.id, compare_from=store.id, sort="gap_desc")
for product in products:  # the Products the Store carries, its priciest against the market first
    print(product.title, product.lowest_price, product.gap_percent)
    for cell in product.stores:  # a cell per Store that offers the Product
        print(cell.store_id, cell.lowest_price, cell.cheapest_variants, cell.comparable_variants)

for row in client.variants.list(product_id=product_id):
    for cell in row.stores:  # a cell per Store with a current offer of the Variant
        print(row.options, cell.store_id, cell.price, cell.on_sale, cell.cheapest)

for row in client.compare.stores(compare_from=store.id).data:  # every Store of the market
    print(row.host, row.price_index, row.cheapest_variants, row.compared)
for group in client.compare.range(compare_from=store.id).groups:  # where it lacks the most first
    print(group.label, group.gap_products)  # the Products the others offer that it does not

variant = client.variants.get(variant_id)
for offer in client.variants.offers(variant_id).data:
    print(offer.store_host, offer.price)

week_ago = dt.datetime.now(dt.UTC) - dt.timedelta(days=7)
print(client.changes.summary(from_=week_ago).totals)  # the week's Changes by kind
for group in client.changes.list(from_=week_ago, kind="price_decrease,sale_started"):
    print(group.title, group.kind, group.count, group.change_percent)
    for change in group.members:  # the first 1,000
        print(change.options, change.before_price, change.after_price, change.still_in_effect)
```

A market is one country, condition and currency, and no answer compares across markets. Pass
`country`, `condition` and `currency`, or leave them out for the market of `product_id`, else the
organization's market with the most Products at two Stores or more; every answer names the
market it read as `market`. A row has a cell per Store that offers it, and its figures count
every Store even when `stores` returns only some cells. Store filters such as `carried_by`,
`in_stock_at`, `on_sale_at` and `cheapest_at` take comma-separated Store ids, each of which must
pass. `compare_from` measures every row from one Store: `gap_percent` is its price against the
other Stores' median, and `below_by` keeps the rows another Store prices at least that percentage
below it. `min_price` and `max_price` keep a price range, read at the `price_at` Store or else at
the lowest price in the market.

`compare` sets the Stores of a market side by side, with the same market and filters.
`compare.stores()` has each Store's figures, `compare.store()` one Store's by vertical, category,
brand or price band, `compare.range()` the Products the other Stores offer that `compare_from`
does not, and `compare.prices()` where each Store prices against it.

Changes come in groups: the Changes one read of a Listing observed that share a kind and, for
offers, the market, such as a page's price cut for several sizes. A group has its `count`
Changes, the options they all share in `options_shared` and those that vary in
`options_varying`, and its first 1,000 Changes as `members`; `limit` counts groups.
`changes.list()` reads at most 92 days from `from_` to `to` (now), or one Run's or Import's
Changes with `run_id` or `import_id`, and `changes.summary()` counts them. A paginator keeps the
first page's range on later pages.

What a Store offered when first read all through does not count as added:
`stores_without_additions` names the Stores that no Run or Import has read all through yet, whose
additions are not counted.

Times are timezone-aware `datetime`s or RFC 3339 strings. `from` is spelled `from_`, since it is
a Python keyword. Prices, price differences and percentages are `decimal.Decimal`, so they compare
and add as numbers.

## Webhooks

A webhook endpoint receives the organization's events, such as a finished Run, whether the work
was started from the API, the dashboard or a Schedule. Register one and keep its secret:

```python
endpoint = client.webhooks.create(
    url="https://hooks.example.com/extralt",
    event_types=["store.failed", "run.completed", "run.changes"],  # leave out for every type
)
secret = endpoint.secret  # the API returns it only here
client.webhooks.test(endpoint.id)  # sends a webhook.test event
```

Deliveries are signed with [Standard Webhooks](https://www.standardwebhooks.com/).
`verify_webhook` checks the signature and the timestamp and returns the typed event. Pass it the
raw request body, before any JSON parsing: `request.get_data()` in Flask, `await request.body()`
in FastAPI.

```python
from extralt import WebhookVerificationError, verify_webhook
from extralt.webhooks import RunWebhookEvent, StoreWebhookEvent


def handle(body: bytes, headers: dict[str, str]) -> int:
    try:
        event = verify_webhook(body, headers, secret)
    except WebhookVerificationError:
        return 400
    if isinstance(event, RunWebhookEvent) and event.type == "run.completed":
        print(event.data.id, event.data.pdps)  # event.data is the Run
    elif isinstance(event, StoreWebhookEvent) and event.type == "store.failed":
        print(event.data.id, event.data.crawler.refusal)  # event.data is the Store
    return 200
```

`StoreWebhookEvent` carries `store.ready` and `store.failed`, `RunWebhookEvent` the Run's final
status and `ImportWebhookEvent` the Import's. `run.changes` and `import.changes` come right after
that final status when the analytics found Changes: read them with
`changes.list(run_id=event.data.id)` or `changes.list(import_id=event.data.id)`. Answer with a 2xx
status within 10 seconds; anything else but a 410 is retried with the same body until the retries
run out, and a 410 deletes the endpoint. Events arrive at least once and in no guaranteed order,
so deduplicate on `event.id`. Event types this SDK version does not know yet arrive as
`UnknownWebhookEvent`.

## Errors and retries

API errors raise a subclass of `APIStatusError` with `status_code`, `code`, `message` and
`request_id`; include the request ID when contacting support.

| Status | Error |
| --- | --- |
| 400 | `BadRequestError` |
| 401 | `AuthenticationError` |
| 402 | `PaymentRequiredError` |
| 403 | `PermissionDeniedError` |
| 404 | `NotFoundError` |
| 409 | `ConflictError` |
| 413 | `PayloadTooLargeError` |
| 415 | `UnsupportedMediaTypeError` |
| 422 | `UnprocessableEntityError` |
| 429 | `RateLimitError` |
| 5xx | `InternalServerError` |

Network failures raise `APIConnectionError` (`APITimeoutError` for timeouts).

Connection errors, 408, 429 and 5xx responses are retried with exponential backoff, honoring
`Retry-After`, but only for operations that are safe to repeat. Creates and restarts send an
`Idempotency-Key` that every retry reuses, so a retried request never creates a second resource.
Pass `idempotency_key=` to retry the same logical request yourself.

## Forward compatibility

Responses are read without strict validation. Fields and enum values the API adds within v1 stay
available, as `model_extra` and as plain strings, instead of breaking older SDK versions.

## Versioning

The SDK follows semantic versioning. While it is `0.x`, a minor release can contain breaking
changes, which the
[changelog](https://github.com/extralt-ai/extralt-sdks/blob/main/python/CHANGELOG.md) lists.

## License

[MIT](https://github.com/extralt-ai/extralt-sdks/blob/main/python/LICENSE)
