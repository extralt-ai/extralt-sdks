import { Paginator } from '../core/pagination.js';
import {
  type JobKind,
  type JobOptions,
  Resource,
  statusJob,
  type WaitOptions,
} from '../core/resource.js';
import { type Budget, budgetLimit, type CallOptions, type QueryParams } from '../core/types.js';
import type {
  Run,
  RunCreateParams as RunCreateBody,
  RunRestartParams,
  RunSummary,
} from '../generated/openapi.js';

/** A Run to start. `budget` is the most PDPs to publish, or `'unlimited'`. */
export type RunCreateParams = Omit<RunCreateBody, 'budget'> & { budget: Budget };

/** Crawls of a Store whose crawler is `ready`, which publish PDPs. */
export class Runs extends Resource {
  readonly #job: JobKind<Run> = statusJob('Run', (id, options) => this.get(id, options));

  /**
   * Starts a Run of a Store whose crawler is `ready` and returns the finished Run. Leave out
   * `scope` to read the whole store. The call waits up to `timeout` milliseconds (one hour by
   * default) and throws `JobFailedError` if the Run fails. Pass `wait: false` to return the
   * started Run at once.
   */
  create(params: RunCreateParams, options: JobOptions = {}): Promise<Run> {
    return this.startJob(this.#job, options, async (request) =>
      this.http.request('create_run', {
        body: { ...params, budget: budgetLimit(params.budget) },
        ...request,
      }),
    );
  }

  /**
   * Lists Runs, newest first. With `finished_since`, lists only the Runs finished at or after
   * that time, oldest finish first: pass the last `finished_at` you processed.
   */
  list(
    query: QueryParams<'list_runs'> = {},
    options: CallOptions = {},
  ): Paginator<'list_runs', RunSummary> {
    return new Paginator(this.http, 'list_runs', { query, ...options }, (page) => page.data);
  }

  get(runId: string, options: CallOptions = {}): Promise<Run> {
    return this.http.request('get_run', { path: { run_id: runId }, ...options });
  }

  /**
   * Restarts a stopped or failed Run before its `restartable_until`, optionally with a new
   * budget, and returns it finished again. Waits and throws like `create()`; pass `wait: false`
   * to return at once.
   */
  restart(runId: string, params: RunRestartParams = {}, options: JobOptions = {}): Promise<Run> {
    return this.startJob(this.#job, options, (request) =>
      this.http.request('restart_run', { path: { run_id: runId }, body: params, ...request }),
    );
  }

  /** Requests cancellation. The Run may finish its current work before it is `stopped`. */
  stop(runId: string, options: CallOptions = {}): Promise<Run> {
    return this.http.request('stop_run', { path: { run_id: runId }, ...options });
  }

  /** Waits until the Run is completed or stopped. Throws `JobFailedError` if it failed. */
  wait(runId: string, options: WaitOptions = {}): Promise<Run> {
    return this.waitForJob(this.#job, runId, options);
  }
}
