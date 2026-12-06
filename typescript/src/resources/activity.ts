import { Paginator } from '../core/pagination.js';
import { Resource } from '../core/resource.js';
import type { CallOptions, QueryParams } from '../core/types.js';
import type { Activity, ActivityEvent } from '../generated/openapi.js';

/** Price, availability and Listing events counted over time, and the events behind the counts. */
export class ActivityResource extends Resource {
  /** Counts of price, availability and Listing events between `from` and `to` (now). */
  get(query: QueryParams<'get_activity'>, options: CallOptions = {}): Promise<Activity> {
    return this.http.request('get_activity', { query, ...options });
  }

  /**
   * The events of one kind between `from` and `to` (now), at most 90 days: price kinds largest
   * first, the others newest first, `limit` per page. Every page carries the window its first
   * page read, in `from` and `to`.
   */
  events(
    query: QueryParams<'list_activity_events'>,
    options: CallOptions = {},
  ): Paginator<'list_activity_events', ActivityEvent> {
    return new Paginator(
      this.http,
      'list_activity_events',
      { query, ...options },
      (page) => page.data,
    );
  }
}
