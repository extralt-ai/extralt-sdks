/**
 * End-to-end reads against the staging API: `bun run test:staging` with EXTRALT_API_KEY for a
 * staging organization that already has Stores, Runs with PDPs and Schedules. Tests skip where it
 * has none. They only read. Never add a call here that creates, changes or deletes anything: the
 * mocked tests cover those requests.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import { Extralt } from '../src/index.js';

const enabled = process.env.EXTRALT_STAGING === '1' && Boolean(process.env.EXTRALT_API_KEY);

describe.runIf(enabled)('staging', () => {
  const client = new Extralt({
    baseURL: process.env.EXTRALT_STAGING_URL ?? 'https://api.extralt.dev',
  });

  beforeAll(async () => {
    await client.stores.list({ limit: 1 }).firstPage();
  }, 60_000); // the first request can wake an idle staging API

  it('reads Stores', async ({ skip }) => {
    const page = await client.stores.list({ limit: 5 }).firstPage();
    if (page.data.length === 0) skip('the staging organization has no Store');
    for (const store of page.data) {
      expect((await client.stores.get(store.id)).id).toBe(store.id);
    }
  });

  it('reads Schedules', async ({ skip }) => {
    const page = await client.schedules.list({ limit: 5 }).firstPage();
    if (page.data.length === 0) skip('the staging organization has no Schedule');
    for (const schedule of page.data) {
      expect((await client.schedules.get(schedule.id)).id).toBe(schedule.id);
    }
  });

  it('reads Webhooks', async ({ skip }) => {
    const { data } = await client.webhooks.list();
    if (data.length === 0) skip('the staging organization has no Webhook');
    for (const webhook of data.slice(0, 5)) {
      expect((await client.webhooks.get(webhook.id)).id).toBe(webhook.id);
    }
  });

  it('reads Runs and their PDPs', { timeout: 300_000 }, async ({ skip }) => {
    const runs = (await client.runs.list({ limit: 50 }).firstPage()).data;
    for (const run of runs.slice(0, 5)) {
      expect((await client.runs.get(run.id)).id).toBe(run.id);
    }

    // The smallest finished Run keeps the export short.
    const [run] = runs
      .filter((run) => run.finished && run.pdps > 0)
      .sort((a, b) => a.pdps - b.pdps);
    if (!run) return skip('the staging organization has no finished Run with PDPs');
    const changes = await client.changes.summary({ run_id: run.id });
    for (const total of changes.totals) expect(total.count).toBeGreaterThan(0);

    const count = await client.pdps.count({ run_id: run.id });
    const page = await client.pdps.list({ run_id: run.id, limit: 10 }).firstPage();
    expect(page.data).toHaveLength(Math.min(count, 10));
    const [pdp] = page.data;
    if (pdp) {
      expect((await client.pdps.get(pdp.id)).id).toBe(pdp.id);
      const [body] = (await client.pdps.listRaw(pdp.id)).data;
      if (body) expect((await client.pdps.getRaw(pdp.id, body.name)).name).toBe(body.name);
    }
    const exported = await client.pdps.export({ run_id: run.id, format: 'jsonl' });
    const lines = (await exported.text()).split('\n').filter(Boolean);
    expect(lines).toHaveLength(count);
  });

  it('reads Changes', async () => {
    const now = new Date();
    const range = {
      from: new Date(now.getTime() - 7 * 86_400_000).toISOString(),
      to: now.toISOString(),
    };
    const summary = await client.changes.summary({ ...range, group_by: 'day', limit: 3 });
    expect(summary.group_by).toBe('day');
    expect(summary.groups.length).toBeLessThanOrEqual(3);
    expect(summary.group_count).toBeGreaterThanOrEqual(summary.groups.length);
    const page = await client.changes.list({ ...range, limit: 3 }).firstPage();
    expect(page.data.length).toBeLessThanOrEqual(3);
    for (const group of page.data) {
      expect(group.members.length).toBeGreaterThan(0);
      expect(group.count).toBeGreaterThanOrEqual(group.members.length);
    }
  });

  // Every call below leaves the market out, so the API picks the same default market for each.
  it('reads the market', { timeout: 300_000 }, async ({ skip }) => {
    const facets = await client.products.facets({ limit: 5 });
    const { market } = facets;
    if (!market) return skip('the staging organization has no market');
    expect(facets.countries.length).toBeGreaterThan(0);
    const comparison = await client.compare.stores();
    expect(comparison.market).toEqual(market);
    const [store] = comparison.data;
    if (!store) return skip("the staging organization's market has no Store");
    const match = await client.entities.search({ kind: 'store', id: store.store_id });
    expect(match.data.map((option) => option.id)).toEqual([store.store_id]);

    const products = await client.products
      .list({ carried_by: store.store_id, limit: 1 })
      .firstPage();
    expect(products.market).toEqual(market);
    for (const product of products.data) {
      expect(product.stores.map((cell) => cell.store_id)).toContain(store.store_id);
      const variants = await client.variants
        .list({ product_id: product.product_id, limit: 1 })
        .firstPage();
      for (const row of variants.data) expect(row.product_id).toBe(product.product_id);
    }

    const [row] = (await client.variants.list({ carried_by: store.store_id, limit: 1 }).firstPage())
      .data;
    if (!row) return skip('the Store has no Variant in its market');
    const exported = await client.variants.export({ variant_id: row.variant_id, format: 'jsonl' });
    const lines = (await exported.text()).split('\n').filter(Boolean);
    expect(lines).toHaveLength(row.stores.length);

    const variant = await client.variants.get(row.variant_id);
    expect(variant.variant_id).toBe(row.variant_id);
    expect(variant.reviews.listing_count).toBeGreaterThanOrEqual(0);
    expect(
      (await client.variants.offers(row.variant_id, { limit: 5 })).data.length,
    ).toBeLessThanOrEqual(5);
    const now = new Date();
    const range = {
      from: new Date(now.getTime() - 30 * 86_400_000).toISOString(),
      to: now.toISOString(),
    };
    const series = await client.variants.priceSeries(row.variant_id, range);
    expect(series.scope.variant_id).toBe(row.variant_id);
    const history = await client.variants
      .history(row.variant_id, { ...range, currency: market.currency, limit: 10 })
      .firstPage();
    expect(history.data.length).toBeLessThanOrEqual(10);
  });

  it('compares Stores', async ({ skip }) => {
    const stores = (await client.compare.stores()).data.map((store) => store.store_id);
    const own = stores[0];
    const other = stores.at(-1);
    if (!own || !other) return skip('the staging organization has no market');

    const one = await client.compare.store(other, {
      ...(own !== other && { compare_from: own }), // a market can have a single Store
      group_by: 'brand',
      limit: 3,
    });
    for (const store of one.data) expect([own, other]).toContain(store.store_id);
    expect(one.groups.length).toBeLessThanOrEqual(3);
    expect(one.group_count).toBeGreaterThanOrEqual(one.groups.length);

    const { lacked } = await client.compare.range({ compare_from: own, limit: 3 });
    if (!lacked) throw new Error('only=theirs must count what the Store lacks');
    expect(lacked.count).toBeGreaterThanOrEqual(lacked.at_two_or_more_stores);
    expect(lacked.top.length).toBeLessThanOrEqual(10);
    const yours = await client.compare.range({ compare_from: own, only: 'yours', limit: 3 });
    expect(yours.lacked).toBeNull();

    const bands = await client.compare.prices({ group_by: 'price', price_bands: '50,100' });
    for (const { key } of bands.groups) expect(['0-50', '50-100', '100-', 'none']).toContain(key);
  });
});
