import { Paginator } from '../core/pagination.js';
import { Resource } from '../core/resource.js';
import {
  type Budget,
  budgetLimit,
  type CallOptions,
  type IdempotentCallOptions,
  type QueryParams,
} from '../core/types.js';
import type {
  Cadence,
  Schedule,
  ScheduleCreateParams as ScheduleCreateBody,
  ScheduleUpdateParams as ScheduleUpdateBody,
  Scope,
} from '../generated/openapi.js';

/** A Schedule to create. `budget` limits each of its Runs, or is `'unlimited'`. */
export type ScheduleCreateParams = Omit<ScheduleCreateBody, 'budget'> & { budget: Budget };
/**
 * The fields to change; leave one out to keep it. `scope` replaces the whole Scope, `{}` for the
 * whole store, and `budget: 'unlimited'` removes the limit.
 */
export type ScheduleUpdateParams = Omit<
  ScheduleUpdateBody,
  'budget' | 'cadence' | 'name' | 'scope' | 'store_id'
> & {
  budget?: Budget;
  cadence?: Cadence;
  name?: string;
  scope?: Scope;
  store_id?: string;
};

/** Runs that repeat on a cadence. */
export class Schedules extends Resource {
  /**
   * Schedules Runs of a Store whose crawler is `ready`. Leave out `scope` to read the whole store;
   * `budget` limits each Run, as in `runs.create`.
   */
  async create(
    params: ScheduleCreateParams,
    options: IdempotentCallOptions = {},
  ): Promise<Schedule> {
    return this.http.request('create_schedule', {
      body: { ...params, budget: budgetLimit(params.budget) },
      ...options,
    });
  }

  list(
    query: QueryParams<'list_schedules'> = {},
    options: CallOptions = {},
  ): Paginator<'list_schedules', Schedule> {
    return new Paginator(this.http, 'list_schedules', { query, ...options }, (page) => page.data);
  }

  get(id: string, options: CallOptions = {}): Promise<Schedule> {
    return this.http.request('get_schedule', { path: { id }, ...options });
  }

  /**
   * Changes only the fields given. `scope` replaces the whole Scope, `{}` for the whole store,
   * and `budget: 'unlimited'` removes the limit.
   */
  async update(
    id: string,
    { budget, ...params }: ScheduleUpdateParams,
    options: CallOptions = {},
  ): Promise<Schedule> {
    const body: ScheduleUpdateBody =
      budget === undefined ? params : { ...params, budget: budgetLimit(budget) ?? null };
    return this.http.request('update_schedule', { path: { id }, body, ...options });
  }

  pause(id: string, options: CallOptions = {}): Promise<Schedule> {
    return this.http.request('pause_schedule', { path: { id }, ...options });
  }

  resume(id: string, options: CallOptions = {}): Promise<Schedule> {
    return this.http.request('resume_schedule', { path: { id }, ...options });
  }

  async delete(id: string, options: CallOptions = {}): Promise<void> {
    await this.http.request('delete_schedule', { path: { id }, ...options });
  }
}
