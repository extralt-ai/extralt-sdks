import { describe, expect, it } from 'vitest';
import { Extralt } from '../src/index.js';
import { assertRequestMatches, example, operations, successResponse } from './spec.js';

const START = '2026-01-01T00:00:00Z';
const LATER = '2026-01-31T00:00:00Z';

type Call = (client: Extralt) => Promise<unknown>;
const STORE = 'example-store.com-US';
const SCOPE = { pages: ['https://www.example-store.com/collections/running'] };

const CALLS: Record<string, Call> = {
  create_store: (c) =>
    c.stores.create(
      { url: 'https://www.example-store.com', country: 'US', own: true },
      { wait: false },
    ),
  list_stores: (c) => c.stores.list({ limit: 10, max_staleness_days: 30 }).firstPage(),
  get_store: (c) => c.stores.get(STORE, { max_staleness_days: 7 }),
  update_store: (c) => c.stores.update(STORE, { own: false }),
  untrack_store: (c) => c.stores.untrack(STORE),
  create_run: (c) => c.runs.create({ store_id: STORE, scope: SCOPE, budget: 5 }, { wait: false }),
  list_runs: (c) => c.runs.list({ finished_since: START, limit: 10, cursor: 'c' }).firstPage(),
  get_run: (c) => c.runs.get('run_1'),
  restart_run: (c) => c.runs.restart('run_1', { budget: 3 }, { wait: false }),
  stop_run: (c) => c.runs.stop('run_1'),
  create_schedule: (c) =>
    c.schedules.create({
      store_id: STORE,
      cadence: { interval_amount: 1, interval_unit: 'day' },
      name: 'Daily',
      scope: { products: 'known', not_read_within_hours: 24 },
      budget: 10,
    }),
  list_schedules: (c) => c.schedules.list().firstPage(),
  get_schedule: (c) => c.schedules.get('schedule_1'),
  update_schedule: (c) =>
    c.schedules.update('schedule_1', {
      cadence: { interval_amount: 2, interval_unit: 'week' },
      scope: SCOPE,
      budget: 'unlimited',
    }),
  pause_schedule: (c) => c.schedules.pause('schedule_1'),
  resume_schedule: (c) => c.schedules.resume('schedule_1'),
  delete_schedule: (c) => c.schedules.delete('schedule_1'),
  list_pdps: (c) => c.pdps.list({ run_id: 'run_1', latest: true, limit: 10 }).firstPage(),
  count_pdps: (c) => c.pdps.count({ import_id: 'import_1' }),
  export_pdps: async (c) =>
    (await c.pdps.export({ run_id: 'run_1', format: 'jsonl', include_raw: true })).arrayBuffer(),
  get_pdp: (c) => c.pdps.get('pdp_1'),
  list_pdp_raw: (c) => c.pdps.listRaw('pdp_1'),
  get_pdp_raw: (c) => c.pdps.getRaw('pdp_1', 'page'),
  create_import: (c) =>
    c.imports.create(
      new Blob(['sku,title\n1,Shoe\n'], { type: 'text/csv' }),
      { store_host: 'example-store.com', file_name: 'catalog.csv', country: 'US' },
      { wait: false },
    ),
  get_import: (c) => c.imports.get('import_1'),
  get_coverage: (c) => c.coverage.get(),
  get_facets: (c) => c.facets.get({ country: 'US', condition: 'new', limit: 20 }),
  get_activity: (c) => c.activity.get({ from: START, bucket: 'day' }),
  list_activity_events: (c) =>
    c.activity
      .events({ from: START, to: LATER, kind: 'price_decrease', limit: 5, cursor: 'c' })
      .firstPage(),
  search_entities: (c) => c.entities.search({ kind: 'listing', search: 'shoe' }),
  list_changes: (c) =>
    c.changes
      .list({ from: START, to: LATER, event: 'price_changed', condition: 'unknown', limit: 50 })
      .firstPage(),
  list_products: (c) =>
    c.products
      .list({ country: 'US', brand: 'Northwind', sort: 'lowest_price_asc', limit: 25 })
      .firstPage(),
  list_variants: (c) =>
    c.variants
      .list({ product_id: '233680273479376896', sort: 'median_price_desc', limit: 25 })
      .firstPage(),
  get_variant: (c) => c.variants.get('9007199254740993'),
  list_variant_offers: (c) => c.variants.offers('1', { limit: 25 }),
  list_variant_history: (c) =>
    c.variants
      .history('1', {
        from: START,
        to: LATER,
        country: 'US',
        currency: 'USD',
        condition: 'new',
        interval: 'raw',
      })
      .firstPage(),
  get_variant_price_series: (c) =>
    c.variants.priceSeries('1', {
      from: START,
      to: LATER,
      country: 'US',
      currency: 'USD',
      condition: 'new',
    }),
  analyze_price_position: (c) =>
    c.analyses.pricePosition({ reference_store_id: STORE, country: 'US', currency: 'USD' }),
  analyze_price_movements: (c) =>
    c.analyses.priceMovements({
      from: START,
      country: 'US',
      currency: 'USD',
      sort: 'absolute_change_desc',
    }),
  analyze_availability_changes: (c) =>
    c.analyses.availabilityChanges({ from: START, country: 'US', condition: 'new' }),
  analyze_assortment_overlap: (c) =>
    c.analyses.assortmentOverlap({
      reference_store_id: STORE,
      comparison_store_id: 'other-store.com-US',
      country: 'US',
    }),
  create_webhook: (c) =>
    c.webhooks.create({
      url: 'https://hooks.example.com/extralt',
      event_types: ['store.failed', 'run.completed', 'run.changes'],
      description: 'Price alerts workflow',
    }),
  list_webhooks: (c) => c.webhooks.list(),
  get_webhook: (c) => c.webhooks.get('webhook_1'),
  delete_webhook: (c) => c.webhooks.delete('webhook_1'),
  test_webhook: (c) => c.webhooks.test('webhook_1'),
};

function client(operationId: string, future: boolean, sent: Request[] = []): Extralt {
  const { status, schema } = successResponse(operationId);
  return new Extralt({
    apiKey: 'k',
    fetch: async (input, init) => {
      sent.push(new Request(input, init));
      if (!schema) return new Response(status === 204 ? null : 'binary', { status });
      return Response.json(example(schema, future), { status });
    },
  });
}

describe('contract', () => {
  it('covers every operation exactly once', () => {
    expect(Object.keys(CALLS).sort()).toEqual([...operations.keys()].sort());
  });

  it.each(Object.keys(CALLS))('%s sends a request that matches the spec', async (operationId) => {
    const sent: Request[] = [];
    await CALLS[operationId]?.(client(operationId, false, sent));
    expect(sent).toHaveLength(1);
    await assertRequestMatches(operationId, sent[0] as Request);
  });

  it.each(Object.keys(CALLS))('%s parses responses with later additions', async (operationId) => {
    const result = await CALLS[operationId]?.(client(operationId, true));
    const { schema } = successResponse(operationId);
    if (schema?.$ref && typeof result === 'object' && result !== null) {
      expect((result as Record<string, unknown>).field_added_later).toEqual({ nested: true });
    }
  });
});
