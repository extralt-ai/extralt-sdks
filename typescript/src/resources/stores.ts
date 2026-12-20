import { Paginator } from '../core/pagination.js';
import { type JobKind, type JobOptions, Resource, type WaitOptions } from '../core/resource.js';
import type { CallOptions, QueryParams } from '../core/types.js';
import type {
  MarketStores,
  Store,
  StoreCreateParams,
  StoreUpdateParams,
} from '../generated/openapi.js';

const BUILDING = new Set(['pending', 'building']);

/** A store's website in one country, named `{host}-{COUNTRY}`, such as `example-store.com-US`. */
export class Stores extends Resource {
  readonly #crawler: JobKind<Store> = {
    name: 'Store',
    get: (storeId, options) => this.get(storeId, {}, options),
    status: (store) => `crawler ${store.crawler.status}`,
    finished: (store) => !BUILDING.has(store.crawler.status),
    failed: (store) => store.crawler.status === 'failed',
    reason: ({ crawler: { refusal, status_reason } }) =>
      refusal && status_reason ? `${status_reason} (${refusal})` : status_reason || refusal,
  };

  /**
   * Adds the Store of a page's host and country, or returns the organization's existing one, and
   * waits while its crawler is `pending` or `building`. A new Store starts its crawler's build; an
   * untracked one is tracked again, and a crawler that was never built or failed is built again.
   * Throws `JobFailedError` if the build fails, including when it refuses the store:
   * `crawler.refusal` then says why. A Store with no build under way, its crawler `none`, is
   * returned as it is. Pass `wait: false` to return the Store at once.
   */
  create(params: StoreCreateParams, options: JobOptions = {}): Promise<Store> {
    return this.startJob(this.#crawler, options, (request) =>
      this.http.request('create_store', { body: params, ...request }),
    );
  }

  /** Lists the tracked Stores, newest first, with their crawler and current state. */
  list(
    query: QueryParams<'list_stores'> = {},
    options: CallOptions = {},
  ): Paginator<'list_stores', Store> {
    return new Paginator(this.http, 'list_stores', { query, ...options }, (page) => page.data);
  }

  /**
   * How the Stores of one market compare, the most Variants first: each Store's Products and
   * Variants, those only it offers, its stock and sales, how often it is cheapest, where it prices
   * against the market and its price index. The market and the filters work as in
   * `products.list()`; with `compare_from`, each Store's `compared` holds its comparison with that
   * Store.
   */
  summary(
    query: QueryParams<'get_stores_summary'> = {},
    options: CallOptions = {},
  ): Promise<MarketStores> {
    return this.http.request('get_stores_summary', { query, ...options });
  }

  /** Gets a Store, tracked or not, with its crawler and current state. */
  get(
    storeId: string,
    query: QueryParams<'get_store'> = {},
    options: CallOptions = {},
  ): Promise<Store> {
    return this.http.request('get_store', { path: { store_id: storeId }, query, ...options });
  }

  /** Marks the Store as one of the organization's own stores, or clears the mark. */
  update(storeId: string, params: StoreUpdateParams, options: CallOptions = {}): Promise<Store> {
    return this.http.request('update_store', {
      path: { store_id: storeId },
      body: params,
      ...options,
    });
  }

  /**
   * Hides the Store from the Stores list and removes its Schedules. Its data stays, and
   * `create()` tracks it again.
   */
  untrack(storeId: string, options: CallOptions = {}): Promise<Store> {
    return this.http.request('untrack_store', { path: { store_id: storeId }, ...options });
  }

  /**
   * Waits while the Store's crawler is `pending` or `building`. Throws `JobFailedError` if the
   * build failed; returns the Store as it is when no build is under way.
   */
  wait(storeId: string, options: WaitOptions = {}): Promise<Store> {
    return this.waitForJob(this.#crawler, storeId, options);
  }
}
