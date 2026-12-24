import { Resource } from '../core/resource.js';
import type { CallOptions, QueryParams } from '../core/types.js';
import type { CompareGroups, CompareRange, CompareStores } from '../generated/openapi.js';

/**
 * How the Stores of one market compare, with each other or with one Store, `compare_from`: their
 * ranges, stock, sales and prices. The country defaults to that of `compare_from`; the rest of the
 * market and the filters work as in `products.list()`. `limit` caps the `groups` returned, and
 * `group_count` counts them all.
 */
export class Compare extends Resource {
  /**
   * Every Store of the market, the most Variants first: its Products and Variants, those only it
   * offers, its stock and sales, how often it is cheapest and its price index. With `compare_from`,
   * each Store's `compared` holds its comparison with that Store: the Products each offers that the
   * other lacks, its depth, the Variants both price and the median gap.
   */
  stores(
    query: QueryParams<'compare_stores'> = {},
    options: CallOptions = {},
  ): Promise<CompareStores> {
    return this.http.request('compare_stores', { query, ...options });
  }

  /**
   * One Store against `compare_from`, whole in `data` and by vertical, category, brand or price
   * band in `groups`, the groups with the most of their Products first. `group_by` defaults to
   * `'vertical'`, or `'category'` within a vertical or category. `price_bands` sets the lower
   * bounds of `group_by: 'price'`, comma-separated and ascending, such as `'25,50,100'`. The
   * country defaults to the Store's.
   */
  store(
    storeId: string,
    query: QueryParams<'compare_store'> = {},
    options: CallOptions = {},
  ): Promise<CompareGroups> {
    return this.http.request('compare_store', { path: { store_id: storeId }, query, ...options });
  }

  /**
   * What the other Stores offer that `compare_from` does not: `lacked` counts those Products, each
   * once, with the 10 the most Stores offer, and `groups` splits them by vertical, category or
   * brand, the groups where it lacks the most first. `only: 'yours'` reads the other side: what
   * `compare_from` offers, and what it alone does.
   */
  range(query: QueryParams<'compare_range'>, options: CallOptions = {}): Promise<CompareRange> {
    return this.http.request('compare_range', { query, ...options });
  }

  /**
   * Where each Store prices against `compare_from`, by vertical, category, brand or price band: on
   * the Variants both price, how many it is cheaper, equal or dearer on, and its median gap.
   * Without `compare_from`, each Store's price index there. `group_by` and `price_bands` work as in
   * `store()`.
   */
  prices(
    query: QueryParams<'compare_prices'> = {},
    options: CallOptions = {},
  ): Promise<CompareGroups> {
    return this.http.request('compare_prices', { query, ...options });
  }
}
