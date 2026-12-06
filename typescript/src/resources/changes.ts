import { Paginator } from '../core/pagination.js';
import { Resource } from '../core/resource.js';
import type { CallOptions, QueryParams } from '../core/types.js';
import type { ChangeGroup } from '../generated/openapi.js';

/** Price, availability and catalog Changes, grouped by the observation that found them. */
export class Changes extends Resource {
  /**
   * Changes observed between `from` and `to` (now), at most 30 days, or in one Run or Import,
   * grouped by observation. Pass `from`, or `run_id` or `import_id` (not both) for that source's
   * Changes with no range needed.
   *
   * A group is the Changes one read or check observed on a Listing that share an entity, an event
   * and, for offers, the market: its `count` Changes, the first 1,000 as `members`. `limit` counts
   * groups. Every page carries the range its first page read, the full-scope `count` of groups,
   * `change_count` and `summary`.
   */
  list(
    query: QueryParams<'list_changes'>,
    options: CallOptions = {},
  ): Paginator<'list_changes', ChangeGroup> {
    return new Paginator(this.http, 'list_changes', { query, ...options }, (page) => page.data);
  }
}
