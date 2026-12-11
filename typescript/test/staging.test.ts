/**
 * End-to-end reads against the staging API: `bun run test:staging` with EXTRALT_API_KEY for a
 * staging organization that already has Stores, Runs with PDPs and Schedules. Tests skip where it
 * has none. They only read. Never add a call here that creates, changes or deletes anything: the
 * mocked tests cover those requests.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import { Extralt, type OfferCondition } from '../src/index.js';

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
    const changes = await client.changes.list({ run_id: run.id, summary_only: true }).firstPage();
    expect(changes.change_count).toBeGreaterThanOrEqual(0);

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

  it('reads Explore', { timeout: 300_000 }, async () => {
    const now = new Date();
    const daysAgo = (days: number) => new Date(now.getTime() - days * 86_400_000).toISOString();
    expect((await client.coverage.get()).totals.stores).toBeGreaterThanOrEqual(0);
    const activity = await client.activity.get({ from: daysAgo(7), bucket: 'day' });
    expect(activity.buckets.length).toBeGreaterThanOrEqual(7);
    const events = await client.activity
      .events({ from: daysAgo(7), kind: 'price_decrease', limit: 3 })
      .firstPage();
    expect(events.data.length).toBeLessThanOrEqual(3);
    const changes = await client.changes
      .list({ from: daysAgo(7), to: now.toISOString(), summary_only: true })
      .firstPage();
    expect(changes.data).toEqual([]);
    expect(changes.next_cursor).toBeNull();
    expect(changes.count).toBeGreaterThanOrEqual(0);
    expect(changes.change_count).toBeGreaterThanOrEqual(0);

    const stores = (await client.stores.list({ limit: 50 }).firstPage()).data.filter(
      (store) => store.state?.currencies.length,
    );
    const store = stores[0];
    if (!store) return;
    const { country } = store;
    const currency = store.state?.currencies[0] as string;
    const match = await client.entities.search({ kind: 'store', id: store.id });
    expect(match.data.map((option) => option.id)).toEqual([store.id]);
    expect((await client.facets.get({ country })).countries.length).toBeGreaterThan(0);

    const position = await client.analyses.pricePosition({
      reference_store_id: store.id,
      country,
      currency,
      limit: 5,
    });
    expect(position.analysis_id).toBe('price_position');
    const movements = await client.analyses.priceMovements({
      from: daysAgo(7),
      country,
      currency,
      store_id: store.id,
      limit: 5,
    });
    expect(movements.analysis_id).toBe('price_movements');
    const availability = await client.analyses.availabilityChanges({
      from: daysAgo(7),
      country,
      store_id: store.id,
      limit: 5,
    });
    expect(availability.analysis_id).toBe('availability_changes');
    const other = stores.find((s) => s.country === country && s.id !== store.id);
    if (other) {
      const overlap = await client.analyses.assortmentOverlap({
        reference_store_id: store.id,
        comparison_store_id: other.id,
        country,
        limit: 5,
      });
      expect(overlap.analysis_id).toBe('assortment_overlap');
    }

    const products = await client.products
      .list({ country, condition: 'new', store_id: store.id, limit: 1 })
      .firstPage();
    for (const product of products.data) {
      expect(product.variant_count).toBeGreaterThanOrEqual(1);
      const variants = await client.variants
        .list({
          product_id: product.product_id,
          country: product.country,
          condition: 'new',
          limit: 1,
        })
        .firstPage();
      for (const row of variants.data) expect(row.product_id).toBe(product.product_id);
    }
    const rows = await client.variants
      .list({ country, condition: 'new', store_id: store.id, limit: 1 })
      .firstPage();
    for (const row of rows.data) {
      const variant = await client.variants.get(row.variant_id);
      expect(variant.variant_id).toBe(row.variant_id);
      expect(variant.country).toBe(row.country);
      expect(variant.reviews.listing_count).toBeGreaterThanOrEqual(0);
      await client.variants.offers(row.variant_id, { limit: 5 });
      const scope = {
        from: daysAgo(30),
        to: now.toISOString(),
        currency: row.currency,
        condition: row.condition as OfferCondition,
      };
      const series = await client.variants.priceSeries(row.variant_id, scope);
      expect(series.scope.variant_id).toBe(row.variant_id);
      const history = await client.variants
        .history(row.variant_id, { ...scope, limit: 10 })
        .firstPage();
      expect(history.data.length).toBeLessThanOrEqual(10);
    }
  });
});
