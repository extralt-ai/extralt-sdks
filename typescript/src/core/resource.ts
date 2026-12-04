import type { Import, Run } from '../generated/openapi.js';
import { APITimeoutError, type Job, JobFailedError, WaitTimeoutError } from './errors.js';
import { type HTTP, sleep } from './http.js';
import type { CallOptions, IdempotentCallOptions } from './types.js';

const INITIAL_POLL_INTERVAL = 2_000;
const MAX_POLL_INTERVAL = 30_000;
const DEFAULT_WAIT_TIMEOUT = 3_600_000;
const FAILED_STATUSES = new Set(['failed', 'validation_failed']);

/** Options for `wait()`. */
export interface WaitOptions extends CallOptions {
  /** How long to wait, in milliseconds, before a `WaitTimeoutError`. Defaults to one hour. */
  timeout?: number;
  /** Fixed polling interval in milliseconds. Defaults to a backoff from 2 to 30 seconds. */
  pollInterval?: number;
}

/** Options for a call that starts a job: a Store's crawler build, a Run or an Import. */
export interface JobOptions extends IdempotentCallOptions {
  /** Pass `false` to return the job as started instead of waiting for it to finish. */
  wait?: boolean;
  /**
   * How long the call may take in milliseconds, waiting included, before a `WaitTimeoutError`.
   * Defaults to one hour. With `wait: false` it bounds the request, as on other calls.
   */
  timeout?: number;
  /** Fixed polling interval in milliseconds. Defaults to a backoff from 2 to 30 seconds. */
  pollInterval?: number;
}

/** How to follow one kind of job: how to fetch it by id and read where it stands. */
export interface JobKind<T extends Job> {
  /** The name log lines and errors give it, such as `Run`. */
  name: string;
  get(id: string, options: CallOptions): Promise<T>;
  /** Where it stands, as log lines and errors show it, such as `running`. */
  status(job: T): string;
  /** Whether waiting is over; `failed()` then tells a failure from a result. */
  finished(job: T): boolean;
  failed(job: T): boolean;
  /** Why it failed, in words, when the API says. */
  reason(job: T): string | null | undefined;
}

/** A Run or an Import: finished once `finished` is true, failed as `failed` or `validation_failed`. */
export function statusJob<T extends Run | Import>(
  name: string,
  get: (id: string, options: CallOptions) => Promise<T>,
): JobKind<T> {
  return {
    name,
    get,
    status: (job) => job.status,
    finished: (job) => job.finished,
    failed: (job) => FAILED_STATUSES.has(job.status),
    reason: (job) => job.status_reason,
  };
}

export abstract class Resource {
  protected readonly http: HTTP;

  constructor(http: HTTP) {
    this.http = http;
  }

  /** Starts a job and returns it finished, or as started when `options.wait` is false. */
  protected async startJob<T extends Job>(
    kind: JobKind<T>,
    options: JobOptions,
    start: (request: IdempotentCallOptions) => Promise<T>,
  ): Promise<T> {
    const { wait = true, timeout, pollInterval, ...request } = options;
    if (!wait) return start({ ...request, timeout });
    const waitTimeout = timeout ?? DEFAULT_WAIT_TIMEOUT;
    const deadline = Date.now() + waitTimeout;
    const job = await start({ ...request, timeout: this.requestTimeout(deadline) });
    return this.finish(kind, job, waitTimeout, deadline, { signal: request.signal, pollInterval });
  }

  protected async waitForJob<T extends Job>(
    kind: JobKind<T>,
    id: string,
    options: WaitOptions,
  ): Promise<T> {
    const waitTimeout = options.timeout ?? DEFAULT_WAIT_TIMEOUT;
    const deadline = Date.now() + waitTimeout;
    const job = await this.fetch(kind, id, deadline, options.signal);
    return this.finish(kind, job, waitTimeout, deadline, options);
  }

  /** Polls a job until it is finished; a job that ends as failed throws. */
  private async finish<T extends Job>(
    kind: JobKind<T>,
    started: T,
    waitTimeout: number,
    deadline: number,
    options: { signal?: AbortSignal; pollInterval?: number },
  ): Promise<T> {
    const { log } = this.http.config;
    let job = started;
    let status = kind.status(job);
    if (!kind.finished(job)) log.info(`Waiting for ${kind.name} ${job.id}, ${status}`);
    let interval = options.pollInterval ?? INITIAL_POLL_INTERVAL;
    while (!kind.finished(job)) {
      const remaining = deadline - Date.now();
      if (remaining <= 0) {
        throw new WaitTimeoutError(
          `${kind.name} ${job.id} has not finished after ${waitTimeout / 1000}s (${status}). ` +
            'It keeps running on Extralt; wait() with its id resumes waiting.',
          job,
        );
      }
      await sleep(Math.min(interval, remaining), options.signal);
      if (options.pollInterval === undefined) {
        interval = Math.min(interval * 1.5, MAX_POLL_INTERVAL);
      }
      const polled = await this.poll(kind, job, deadline, options.signal);
      // The deadline came first: the next check gives up with the last read.
      if (polled === undefined) continue;
      job = polled;
      if (kind.status(job) !== status) {
        status = kind.status(job);
        log.info(`${kind.name} ${job.id}, ${status}`);
      }
    }
    if (kind.failed(job)) {
      const reason = kind.reason(job);
      const detail = reason ? `: ${reason}` : '';
      throw new JobFailedError(`${kind.name} ${job.id} ended as ${status}${detail}`, job);
    }
    return job;
  }

  /**
   * Reads the job again, or `undefined` once the wait's deadline has passed: a request the
   * deadline cuts short can only time out.
   */
  private async poll<T extends Job>(
    kind: JobKind<T>,
    job: T,
    deadline: number,
    signal: AbortSignal | undefined,
  ): Promise<T | undefined> {
    if (Date.now() >= deadline) return undefined;
    try {
      return await this.fetch(kind, job.id, deadline, signal);
    } catch (error) {
      if (error instanceof APITimeoutError && Date.now() >= deadline) return undefined;
      throw error;
    }
  }

  private fetch<T extends Job>(
    kind: JobKind<T>,
    id: string,
    deadline: number,
    signal: AbortSignal | undefined,
  ): Promise<T> {
    return kind.get(id, { signal, timeout: this.requestTimeout(deadline) });
  }

  /** One request never outlasts the client's timeout or what is left of the wait. */
  private requestTimeout(deadline: number): number {
    return Math.max(Math.min(this.http.config.timeout, deadline - Date.now()), 1);
  }
}
