import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { Extralt, JobFailedError, WaitTimeoutError } from '../src/index.js';
import { example, successResponse } from './spec.js';

beforeEach(() => {
  vi.useFakeTimers();
});
afterEach(() => {
  vi.useRealTimers();
});

function client(
  handler: (request: Request) => Response | Promise<Response>,
  options: { logged?: string[] } = {},
): Extralt {
  const { logged } = options;
  return new Extralt({
    apiKey: 'k',
    fetch: async (input, init) => handler(new Request(input, init)),
    ...(logged && {
      logLevel: 'info',
      logger: { debug: () => {}, info: (message) => logged.push(message) },
    }),
  });
}

const STORE = 'example-store.com-US';

function run(fields: Record<string, unknown> = {}): Record<string, unknown> {
  return { ...example(successResponse('get_run').schema ?? {}), ...fields };
}

function store(crawler: Record<string, unknown>): Record<string, unknown> {
  return {
    ...example(successResponse('get_store').schema ?? {}),
    id: STORE,
    crawler: { status_reason: null, refusal: null, redirected_to: null, ...crawler },
  };
}

describe('resources', () => {
  it('iterates every Run across pages', async () => {
    const cursors: (string | null)[] = [];
    const extralt = client((request) => {
      const cursor = new URL(request.url).searchParams.get('cursor');
      cursors.push(cursor);
      return cursor === null
        ? Response.json({ data: [run({ id: 'a' }), run({ id: 'b' })], next_cursor: '2' })
        : Response.json({ data: [run({ id: 'c' })], next_cursor: null });
    });
    const ids: string[] = [];
    for await (const run of extralt.runs.list({ limit: 2 })) ids.push(run.id);
    expect(ids).toEqual(['a', 'b', 'c']);
    expect(cursors).toEqual([null, '2']);
  });

  it("pages through grouped Changes keeping the first page's range", async () => {
    const queries: Record<string, string>[] = [];
    const group = example(successResponse('list_changes').schema ?? {}).data[0];
    const extralt = client((request) => {
      const { searchParams } = new URL(request.url);
      queries.push(Object.fromEntries(searchParams));
      const last = searchParams.has('cursor');
      return Response.json({
        ...example(successResponse('list_changes').schema ?? {}),
        data: [{ ...group, observation_id: last ? '2' : '1' }],
        next_cursor: last ? null : '2',
      });
    });
    const range = { from: '2026-01-01T00:00:00Z', to: '2026-01-31T00:00:00Z' };
    const observations: string[] = [];
    for await (const group of extralt.changes.list({ ...range, event: 'price_changed' })) {
      observations.push(group.observation_id);
    }
    expect(observations).toEqual(['1', '2']);
    expect(queries).toEqual([
      { ...range, event: 'price_changed' },
      { ...range, event: 'price_changed', cursor: '2' },
    ]);
  });

  it("reads a Run's Changes with no range", async () => {
    const queries: Record<string, string>[] = [];
    const extralt = client((request) => {
      queries.push(Object.fromEntries(new URL(request.url).searchParams));
      return Response.json({
        ...example(successResponse('list_changes').schema ?? {}),
        next_cursor: null,
      });
    });
    const page = await extralt.changes.list({ run_id: 'run_1' }).firstPage();
    expect(queries).toEqual([{ run_id: 'run_1' }]);
    expect(page.data[0]?.members[0]?.id).toBeTruthy();
  });

  it('waits until a run is finished, backing off between polls', async () => {
    const states = [
      run({ status: 'running', finished: false }),
      run({ status: 'running', finished: false }),
      run({ status: 'completed', finished: true }),
    ];
    const polledAt: number[] = [];
    const extralt = client(() => {
      polledAt.push(Date.now());
      return Response.json(states.shift());
    });
    const waiting = extralt.runs.wait('run_1');
    await vi.advanceTimersByTimeAsync(10_000);
    const result = await waiting;
    expect(result.status).toBe('completed');
    expect(polledAt.map((time) => time - (polledAt[0] ?? 0))).toEqual([0, 2_000, 5_000]);
  });

  it('gives up waiting with the job still running', async () => {
    const extralt = client(() => Response.json(run({ status: 'running', finished: false })));
    const failure = extralt.runs.wait('run_1', { timeout: 0 });
    await expect(failure).rejects.toBeInstanceOf(WaitTimeoutError);
    await expect(failure).rejects.toMatchObject({ resource: { status: 'running' } });
  });

  it('gives up waiting when its deadline cuts a poll short', async () => {
    let requests = 0;
    const extralt = new Extralt({
      apiKey: 'k',
      maxRetries: 0,
      fetch: async (_input, init) => {
        requests += 1;
        if (requests === 1) return Response.json(run({ status: 'running', finished: false }));
        // Outlasts what is left of the wait.
        return new Promise<Response>((_resolve, reject) => {
          init?.signal?.addEventListener('abort', () => reject(init.signal?.reason));
        });
      },
    });
    const failure = extralt.runs.wait('run_1', { timeout: 3_000 });
    const gaveUp = expect(failure).rejects.toMatchObject({
      name: 'WaitTimeoutError',
      resource: { status: 'running' },
    });
    await vi.advanceTimersByTimeAsync(10_000);
    await gaveUp;
  });

  it('returns a started job finished', async () => {
    const states = [
      run({ id: 'run_1', status: 'pending', finished: false }),
      run({ id: 'run_1', status: 'running', finished: false }),
      run({ id: 'run_1', status: 'completed', finished: true }),
    ];
    const requests: string[] = [];
    const logged: string[] = [];
    const extralt = client(
      (request) => {
        requests.push(`${request.method} ${new URL(request.url).pathname}`);
        return Response.json(states.shift());
      },
      { logged },
    );
    const starting = extralt.runs.create({ store_id: STORE, budget: 5 });
    await vi.advanceTimersByTimeAsync(10_000);
    expect((await starting).status).toBe('completed');
    expect(requests).toEqual(['POST /v1/runs', 'GET /v1/runs/run_1', 'GET /v1/runs/run_1']);
    expect(logged).toEqual([
      'Waiting for Run run_1, pending',
      'Run run_1, running',
      'Run run_1, completed',
    ]);
  });

  it('returns a job as started without waiting', async () => {
    let requests = 0;
    const extralt = client(() => {
      requests += 1;
      return Response.json(run({ status: 'pending', finished: false }));
    });
    const started = await extralt.runs.create({ store_id: STORE, budget: 5 }, { wait: false });
    expect([started.status, requests]).toEqual(['pending', 1]);
  });

  it('gives up on a started job within its timeout', async () => {
    const extralt = client(() => Response.json(run({ status: 'running', finished: false })));
    const failure = extralt.runs.create({ store_id: STORE, budget: 5 }, { timeout: 0 });
    await expect(failure).rejects.toBeInstanceOf(WaitTimeoutError);
    await expect(failure).rejects.toMatchObject({ resource: { status: 'running' } });
  });

  it.each([
    ['get_run', 'failed'],
    ['get_import', 'validation_failed'],
  ] as const)('throws when a job from %s ends as %s', async (operationId, status) => {
    const job = {
      ...example(successResponse(operationId).schema ?? {}),
      id: 'job_1',
      status,
      finished: true,
      status_reason: 'The store blocked the crawl',
    };
    const extralt = client(() => Response.json(job));
    const failure =
      operationId === 'get_run' ? extralt.runs.wait('job_1') : extralt.imports.wait('job_1');
    await expect(failure).rejects.toBeInstanceOf(JobFailedError);
    await expect(failure).rejects.toMatchObject({
      message: expect.stringContaining('The store blocked the crawl'),
      resource: { status },
    });
  });

  it('returns a stopped job', async () => {
    const extralt = client(() => Response.json(run({ status: 'stopped', finished: true })));
    expect((await extralt.runs.wait('run_1')).status).toBe('stopped');
  });

  it('needs a budget for a run, and sends none when it is unlimited', async () => {
    const bodies: unknown[] = [];
    const { runs } = client(async (request) => {
      bodies.push(await request.json());
      return Response.json(run({ status: 'completed', finished: true }));
    });
    // @ts-expect-error a missing budget, as read from an unset configuration entry
    await expect(runs.create({ store_id: STORE, budget: undefined })).rejects.toThrow(/budget/);
    expect(bodies).toEqual([]);

    await runs.create({ store_id: STORE, budget: 'unlimited' });
    await runs.create({ store_id: STORE, budget: 5 });
    expect(bodies).toEqual([{ store_id: STORE }, { store_id: STORE, budget: 5 }]);
  });

  it('uploads an import with its media type', async () => {
    const seen: Request[] = [];
    const extralt = client((request) => {
      seen.push(request);
      return Response.json(example(successResponse('get_import').schema ?? {}), { status: 202 });
    });
    await extralt.imports.create(
      new Blob(['sku\n1\n'], { type: 'text/csv' }),
      { store_host: 'example-store.com', file_name: 'catalog.csv' },
      { wait: false },
    );
    expect(seen[0]?.headers.get('Content-Type')).toBe('text/csv');
    expect(await seen[0]?.text()).toBe('sku\n1\n');
  });

  it('sends only the given fields and explicit nulls when updating', async () => {
    const bodies: unknown[] = [];
    const extralt = client(async (request) => {
      bodies.push(await request.json());
      return Response.json(example(successResponse('update_schedule').schema ?? {}));
    });
    await extralt.schedules.update('schedule_1', { name: 'Weekly', budget: 'unlimited' });
    expect(bodies).toEqual([{ name: 'Weekly', budget: null }]);
  });

  it('adds a Store and waits while its crawler builds', async () => {
    const states = [
      store({ status: 'pending' }),
      store({ status: 'building', status_reason: 'Reading the catalog' }),
      store({ status: 'ready' }),
    ];
    const requests: string[] = [];
    const logged: string[] = [];
    const extralt = client(
      (request) => {
        requests.push(`${request.method} ${new URL(request.url).pathname}`);
        return Response.json(states.shift());
      },
      { logged },
    );
    const adding = extralt.stores.create({ url: 'https://www.example-store.com', country: 'US' });
    await vi.advanceTimersByTimeAsync(10_000);
    expect((await adding).crawler.status).toBe('ready');
    expect(requests).toEqual([
      'POST /v1/stores',
      `GET /v1/stores/${STORE}`,
      `GET /v1/stores/${STORE}`,
    ]);
    expect(logged).toEqual([
      `Waiting for Store ${STORE}, crawler pending`,
      `Store ${STORE}, crawler building`,
      `Store ${STORE}, crawler ready`,
    ]);
  });

  it('throws with the refusal when a Store crawler build fails', async () => {
    const refused = store({
      status: 'failed',
      refusal: 'not_store',
      status_reason: 'The page does not sell products online',
    });
    const extralt = client(() => Response.json(refused));
    const failure = extralt.stores.wait(STORE);
    await expect(failure).rejects.toBeInstanceOf(JobFailedError);
    await expect(failure).rejects.toMatchObject({
      resource: { id: STORE, crawler: { status: 'failed', refusal: 'not_store' } },
    });
    const message = await failure.catch((error: Error) => error.message);
    expect(message).toContain('not_store');
    expect(message).toContain('The page does not sell products online');
  });

  it.each(['ready', 'none'])(
    'returns a Store whose crawler is %s without polling',
    async (status) => {
      let requests = 0;
      const extralt = client(() => {
        requests += 1;
        return Response.json(store({ status }));
      });
      const added = await extralt.stores.create({
        url: 'https://www.example-store.com',
        country: 'US',
      });
      expect([added.crawler.status, requests]).toEqual([status, 1]);
    },
  );

  it('gives up waiting for a Store with its crawler still building', async () => {
    const extralt = client(() => Response.json(store({ status: 'building' })));
    const failure = extralt.stores.wait(STORE, { timeout: 0 });
    await expect(failure).rejects.toBeInstanceOf(WaitTimeoutError);
    await expect(failure).rejects.toMatchObject({ resource: { crawler: { status: 'building' } } });
  });

  it('returns the PDP count as a number', async () => {
    const extralt = client(() => Response.json({ count: 42 }));
    expect(await extralt.pdps.count({ store_id: STORE, latest: true })).toBe(42);
  });
});
