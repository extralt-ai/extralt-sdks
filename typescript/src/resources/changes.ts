import { Paginator } from '../core/pagination.js';
import { Resource } from '../core/resource.js';
import type { CallOptions, QueryParams } from '../core/types.js';
import type { Change } from '../generated/openapi.js';

/** Price, availability and catalog Changes observed in a time window. */
export class Changes extends Resource {
  /**
   * Changes observed in the `window` ending at `to` (now). Every page carries the full-scope
   * `count` and `summary`; pass the first page's `to` to later calls to keep the window fixed.
   */
  list(
    query: QueryParams<'list_changes'>,
    options: CallOptions = {},
  ): Paginator<'list_changes', Change> {
    return new Paginator(this.http, 'list_changes', { query, ...options }, (page) => page.data);
  }
}
