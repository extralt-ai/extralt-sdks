import { Resource } from '../core/resource.js';
import type { CallOptions, QueryParams } from '../core/types.js';
import type { Activity, ActivityEventList } from '../generated/openapi.js';

/** Price, availability and Listing events counted over time, and the events behind the counts. */
export class ActivityResource extends Resource {
  /** Counts of price, availability and Listing events between `from` and `to` (now). */
  get(query: QueryParams<'get_activity'>, options: CallOptions = {}): Promise<Activity> {
    return this.http.request('get_activity', { query, ...options });
  }

  /** The largest or latest events of one kind in the window, at most `limit`. */
  events(
    query: QueryParams<'list_activity_events'>,
    options: CallOptions = {},
  ): Promise<ActivityEventList> {
    return this.http.request('list_activity_events', { query, ...options });
  }
}
