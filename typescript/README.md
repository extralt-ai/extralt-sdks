# Extralt TypeScript SDK

The TypeScript client for the [Extralt API](https://extralt.com/docs). It is typed from the API's
OpenAPI document, has no runtime dependencies, and retries safely on its own.

[Documentation](https://extralt.com/docs/using-the-api/sdks) ·
[API reference](https://api.extralt.com/docs) ·
[Changelog](https://github.com/extralt-ai/extralt-sdks/blob/main/typescript/CHANGELOG.md)

```bash
npm install extralt
```

It needs an [API key](https://extralt.com/docs/guides/account-setup), which it reads from the
`EXTRALT_API_KEY` environment variable where the runtime exposes one.

## Usage

```ts
import { Extralt } from 'extralt';

const client = new Extralt(); // reads EXTRALT_API_KEY

const store = await client.stores.create({ url: 'https://www.example-store.com', country: 'US' });
const run = await client.runs.create({ store_id: store.id, budget: 100 });

for await (const pdp of client.pdps.list({ run_id: run.id })) {
  console.log(pdp.title, pdp.url);
}
```

Each call resolves once its work is done: the Store's crawler is built and the Run has finished
before the next line runs. A Store is a store's website in one country, named after both, such as
`example-store.com-US`; every Run, PDP and Analysis names it by that id.

## Configuration

```ts
const client = new Extralt({
  apiKey: 'your-api-key', // defaults to the EXTRALT_API_KEY environment variable
  timeout: 60_000, // milliseconds, up to response headers
  maxRetries: 2,
});
```

Every method also takes `{ signal, timeout }`, and creates take `idempotencyKey`. To go through a
proxy, add tracing or answer requests yourself in tests, pass your own `fetch`.

Set `logLevel: 'info'` or `EXTRALT_LOG=info` to log each job's progress and every retry, or
`debug` to add every response. Pass `logger` to send the lines somewhere other than `console`.
API keys are never logged.

## Lists

`list()` returns a paginator. Iterating it fetches pages as needed:

```ts
for await (const run of client.runs.list()) {
  console.log(run.name, run.pdps);
}

const page = await client.runs.list({ limit: 50 }).firstPage();
console.log(page.data.length, page.next_cursor);

for await (const page of client.stores.list().pages()) {
  console.log(page.data.length);
}

const listings = await client.pdps.count({ store_id: store.id, latest: true }); // one per Listing
```

## Jobs

A Store's crawler build, a Run and an Import each take minutes. The call that starts one polls
with backoff and resolves with it finished, within one hour or the `timeout` you pass.

- A Run or an Import that ends as `failed` rejects with `JobFailedError`, with the job in
  `.resource`. A Run that was stopped is returned.
- `stores.create()` waits while the Store's crawler is `pending` or `building` and resolves with
  the Store once it is `ready`. A build that fails rejects with `JobFailedError`, including when
  it refuses the store, for example a page that doesn't sell online: `crawler.refusal` holds the
  kind of refusal and `crawler.status_reason` the reason. A Store with no build under way, its
  crawler `none`, resolves as it is.
- When the time runs out, `WaitTimeoutError` carries the job in `.resource`. The job keeps
  running on Extralt, and `wait()` with its id resumes waiting.
- A Run needs a `budget`: the most PDPs to publish, or `'unlimited'` to read its whole Scope while
  credits last. Its `scope` narrows the store to some pages, or to known or new products; leave
  it out to read the whole store.

```ts
import { JobFailedError, WaitTimeoutError } from 'extralt';

try {
  await client.runs.create(
    { store_id: store.id, scope: { products: 'new' }, budget: 100 },
    { timeout: 600_000 },
  );
} catch (error) {
  if (error instanceof JobFailedError) console.error(error.message);
  else if (error instanceof WaitTimeoutError) console.error(`${error.resource.id} is still running`);
  else throw error;
}

try {
  await client.stores.create({ url: 'https://www.example-store.com', country: 'US' });
} catch (error) {
  if (!(error instanceof JobFailedError && 'crawler' in error.resource)) throw error;
  const { refusal, status_reason } = error.resource.crawler; // refusal: such as 'not_store'
  console.error(refusal, status_reason);
}
```

To start a job without waiting for it, for example from a web request, pass `wait: false` and
wait for it elsewhere with its id:

```ts
const started = await client.runs.create({ store_id: store.id, budget: 100 }, { wait: false });
const finished = await client.runs.wait(started.id);
```

## Files

An export resolves to a download: stream its `body`, or read it whole with `arrayBuffer()` or
`text()`. An Import takes a `Blob`, which Node.js can stream from disk, and reads it into the
Store `store_host` and `country` name, adding that Store when the organization has none.

```ts
import { createWriteStream, openAsBlob } from 'node:fs';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';

const download = await client.pdps.export({ run_id: run.id, format: 'parquet' });
await pipeline(Readable.fromWeb(download.body), createWriteStream('pdps.parquet'));

const catalog = await openAsBlob('catalog.csv', { type: 'text/csv' });
const imported = await client.imports.create(catalog, {
  store_host: 'example-store.com',
  country: 'US',
});
```

## Explore

Explore reads the observed market across the organization's Runs and Imports: Stores, Products,
Variants, Listings and offers, their Changes, and packaged Analyses.

```ts
const cheapest = await client.products
  .list({ country: 'US', store_id: store.id, sort: 'lowest_price_asc', limit: 10 })
  .firstPage();
console.log(cheapest.count, cheapest.variant_count); // Products and Variants in the whole scope
for (const product of cheapest.data) {
  // one row per Product, country and currency
  console.log(product.title, product.lowest_price, product.variant_count, product.store_count);
}

for await (const market of client.variants.list({ product_id: productId, country: 'US' })) {
  console.log(market.options, market.lowest_price, market.store_count);
}

const variant = await client.variants.get(variantId);
const offers = await client.variants.offers(variantId, { limit: 100 });
for (const offer of offers.data) {
  console.log(offer.store_host, offer.price);
}

const weekAgo = new Date(Date.now() - 7 * 86_400_000).toISOString();
for await (const group of client.changes.list({ from: weekAgo, event: 'price_changed' })) {
  console.log(group.title, group.count, group.options_shared); // the Changes of one observation
  for (const change of group.members) {
    console.log(change.options, change.before_price, change.after_price); // the first 1,000
  }
}

const movements = await client.analyses.priceMovements({
  from: weekAgo,
  country: 'US',
  currency: 'USD',
  limit: 50,
});
console.log(movements.summary, movements.coverage, movements.freshness); // the whole scope
for (const group of movements.data) {
  const [row] = group.members; // the first `limit` groups of evidence rows
  console.log(row?.title, group.count, row?.old_price, row?.new_price);
}

const coverage = await client.coverage.get();
console.log(coverage.totals.products, coverage.totals.listings);
```

Changes and the Analyses' evidence come in groups: the rows that differ only in their options,
such as a page's price moving for several sizes. A group has its `count` rows, the options they
all share in `options_shared` and those that vary in `options_varying`, and its first 1,000 rows as
`members`; `limit` counts groups. `changes.list()` reads at most 30 days from `from` to `to`
(now), or one Run's or Import's Changes with `run_id` or `import_id`. A paginator keeps the first
page's range on later pages.

Times are RFC 3339 strings, such as `new Date().toISOString()`. Prices, price differences and
percentages are decimal strings, which keep their exact value: convert one with `Number()` before
comparing or adding.

## Webhooks

A webhook endpoint receives the organization's events, such as a finished Run, whether the work
was started from the API, the dashboard or a Schedule. Register one and keep its secret:

```ts
const endpoint = await client.webhooks.create({
  url: 'https://hooks.example.com/extralt',
  event_types: ['run.completed', 'run.failed', 'run.changes'], // leave out for every event type
});
console.log(endpoint.secret); // store it: the API returns it only here
await client.webhooks.test(endpoint.id); // sends a webhook.test event
```

Deliveries are signed with [Standard Webhooks](https://www.standardwebhooks.com/).
`verifyWebhook` checks the signature and the timestamp with the Web Crypto API and returns the
event, typed by its `type`. Pass it the raw request body, before any JSON parsing: in Express,
read it with `express.raw({ type: 'application/json' })`.

```ts
import { verifyWebhook, WebhookVerificationError } from 'extralt';

async function handle(request: Request, secret: string): Promise<Response> {
  try {
    const event = await verifyWebhook(await request.text(), request.headers, secret);
    switch (event.type) {
      case 'store.ready':
        console.log(event.data.id, event.data.crawler.status); // event.data is the Store
        break;
      case 'run.completed':
        console.log(event.data.id, event.data.pdps); // event.data is the Run
        break;
      default:
        break; // an event type this endpoint does not handle
    }
    return new Response(null, { status: 204 });
  } catch (error) {
    if (error instanceof WebhookVerificationError) return new Response(null, { status: 400 });
    throw error;
  }
}
```

Answer with a 2xx status within 10 seconds; anything else but a 410 is retried with the same body
until the retries run out, and a 410 deletes the endpoint. Events arrive at least once and in no
guaranteed order, so deduplicate on `event.id`.

- `store.ready` and `store.failed` carry the Store, with `state` null.
- `run.completed`, `run.stopped` and `run.failed` carry the Run; `import.completed` and
  `import.failed` the Import.
- `run.changes` and `import.changes` follow the final status when the Run's or Import's analytics
  found Changes; read them with `changes.list({ run_id: event.data.id })` or
  `changes.list({ import_id: event.data.id })`.

New event types are added within v1: keep a `default` branch that ignores a `type` you do not
handle, rather than an exhaustive `never` check.

## Errors and retries

API errors reject with a subclass of `APIStatusError` with `status`, `code`, `message` and
`requestId`; include the request ID when contacting support.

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

Network failures reject with `APIConnectionError` (`APITimeoutError` for timeouts).

Network errors, 408, 429 and 5xx responses are retried with exponential backoff, honoring
`Retry-After`, but only for operations that are safe to repeat. Creates and restarts send an
`Idempotency-Key` that every retry reuses, so a retried request never creates a second resource.
Pass `idempotencyKey` to retry the same logical request yourself.

## Types

Every request and response type is exported by name, such as `Store`, `Run`, `RunCreateParams`
and `Schedule`. Responses are not validated at runtime, so fields and enum values the API adds
within v1 pass through to older SDK versions.

## Versioning

The SDK follows semantic versioning. While it is `0.x`, a minor release can contain breaking
changes, which the
[changelog](https://github.com/extralt-ai/extralt-sdks/blob/main/typescript/CHANGELOG.md) lists.

## License

[MIT](https://github.com/extralt-ai/extralt-sdks/blob/main/typescript/LICENSE)
