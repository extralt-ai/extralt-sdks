import { Paginator } from '../core/pagination.js';
import { Resource } from '../core/resource.js';
import type { CallOptions, QueryParams } from '../core/types.js';
import type { ChangeGroup, ChangesSummary } from '../generated/openapi.js';

/** Price, sale, availability, catalog and content Changes, and their counts. */
export class Changes extends Resource {
  /**
   * Changes observed between `from` and `to` (now), at most 92 days, or in one Run or Import,
   * grouped by observation. Pass `from`, or `run_id` or `import_id` (not both) for that source's
   * Changes with no range needed.
   *
   * A group is the Changes one read or check observed on a Listing that share a kind and, for
   * offers, the market: its `count` Changes, the first 1,000 as `members`. `limit` counts groups,
   * and every page carries the range its first page read. `kind` keeps some kinds,
   * comma-separated, such as `'price_decrease,sale_started'`, and `store_id` some Stores.
   * `summary()` counts the range's Changes.
   *
   * `grain: 'product'` keeps the Listing additions, removals and returns that change whether the
   * Store offers the Product, and `not_carried_by` the Changes of Products none of these Stores
   * offers now. What a Store offered when first read all through does not count as added:
   * `stores_without_additions` names the Stores not read all through yet.
   */
  list(
    query: QueryParams<'list_changes'>,
    options: CallOptions = {},
  ): Paginator<'list_changes', ChangeGroup> {
    return new Paginator(this.http, 'list_changes', { query, ...options }, (page) => page.data);
  }

  /**
   * Counts the Changes `list()` returns with the same range and filters, at most 92 days, by kind
   * in `totals`. With `group_by`, also counts them by Store, vertical, category, brand or day:
   * `groups` holds the `limit` keys with the most Changes, each by kind, and `group_count` every
   * key.
   */
  summary(
    query: QueryParams<'get_changes_summary'>,
    options: CallOptions = {},
  ): Promise<ChangesSummary> {
    return this.http.request('get_changes_summary', { query, ...options });
  }
}
