import { Paginator } from '../core/pagination.js';
import { Resource } from '../core/resource.js';
import type { CallOptions, QueryParams } from '../core/types.js';
import type { ProductMarket } from '../generated/openapi.js';

/** Current Products with their Variants' prices and Store coverage. */
export class Products extends Resource {
  /**
   * Current Products, one row per country and currency their Variants are offered in, with their
   * Variant count, lowest and highest prices and Store count. Pass `product_id`, or `country`
   * with at least one of `category_id`, `brand` and `store_id`. Every page carries the full-scope
   * `count`, `variant_count` and `unmatched_sku_count`.
   */
  list(
    query: QueryParams<'list_products'> = {},
    options: CallOptions = {},
  ): Paginator<'list_products', ProductMarket> {
    return new Paginator(this.http, 'list_products', { query, ...options }, (page) => page.data);
  }
}
