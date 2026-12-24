import { Paginator } from '../core/pagination.js';
import { Resource } from '../core/resource.js';
import type { CallOptions, QueryParams } from '../core/types.js';
import type { MarketFacets, MarketProduct } from '../generated/openapi.js';

/**
 * The Products of one market, a country, condition and currency, with each Store's prices, stock
 * and sales. The market defaults to that of `product_id`, else to the organization's market with
 * the most Products at two Stores or more; every answer names it as `market`. Store filters take
 * comma-separated Store ids, each of which must pass.
 */
export class Products extends Resource {
  /**
   * The market's Products, each with a cell per Store that offers it: its from price and its
   * Variants offered, in stock, on sale, comparable and cheapest. `carried_by`, `in_stock_at`,
   * `on_sale_at`, `cheapest_at` and their opposites keep what Stores carry, stock, discount or are
   * cheapest on. `min_price` and `max_price` keep the rows priced from the one to below the other,
   * by their lowest price in the market or at the `price_at` Store. `vertical_id` keeps a top-level
   * category and all under it.
   *
   * `compare_from` compares every row from one Store, and `below_by` keeps the rows another Store,
   * or one of `below_at`, prices at least that percentage below it. `stores` picks the cells
   * returned; the figures count every Store. Every page carries the full-scope `count` and
   * `unmatched_sku_count`.
   */
  list(
    query: QueryParams<'list_products'> = {},
    options: CallOptions = {},
  ): Paginator<'list_products', MarketProduct> {
    return new Paginator(this.http, 'list_products', { query, ...options }, (page) => page.data);
  }

  /**
   * The filter choices of a market scope, the most Products first, `limit` per facet. The filters
   * are those of `list()`. Every one narrows the brands; `vertical_id` and `category_id` do not
   * narrow the verticals and categories, nor the Store filters the Stores. Currencies and
   * conditions list the country's, countries the organization's.
   */
  facets(
    query: QueryParams<'get_product_facets'> = {},
    options: CallOptions = {},
  ): Promise<MarketFacets> {
    return this.http.request('get_product_facets', { query, ...options });
  }
}
