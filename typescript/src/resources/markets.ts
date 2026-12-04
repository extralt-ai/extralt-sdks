import { Paginator } from '../core/pagination.js';
import { Resource } from '../core/resource.js';
import type { CallOptions, QueryParams } from '../core/types.js';
import type { MarketVariant } from '../generated/openapi.js';

/** Current Variants with their prices and Store coverage. */
export class Markets extends Resource {
  /**
   * Current Variants with their prices, availability and Store coverage, one row per market.
   * Pass `variant_id`, or `country` with at least one of `category_id`, `brand` and `store_id`.
   */
  list(
    query: QueryParams<'list_market_variants'> = {},
    options: CallOptions = {},
  ): Paginator<'list_market_variants', MarketVariant> {
    return new Paginator(
      this.http,
      'list_market_variants',
      { query, ...options },
      (page) => page.data,
    );
  }
}
