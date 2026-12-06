import { Paginator } from '../core/pagination.js';
import { Resource } from '../core/resource.js';
import type { CallOptions, QueryParams } from '../core/types.js';
import type {
  OfferPage,
  Variant,
  VariantHistoryPoint,
  VariantMarket,
  VariantPriceSeries,
} from '../generated/openapi.js';

/** Current Variants, and one Variant with its evidence, offers, history and price series. */
export class Variants extends Resource {
  /**
   * Current Variants, one row per country and currency, with their prices, availability and Store
   * coverage. Pass `product_id` for one Product's Variants, or `country` with at least one of
   * `category_id`, `brand` and `store_id`.
   */
  list(
    query: QueryParams<'list_variants'> = {},
    options: CallOptions = {},
  ): Paginator<'list_variants', VariantMarket> {
    return new Paginator(this.http, 'list_variants', { query, ...options }, (page) => page.data);
  }

  /** One Variant with its identity, lifecycle, field evidence and review signals. */
  get(variantId: string, options: CallOptions = {}): Promise<Variant> {
    return this.http.request('get_variant', { path: { variant_id: variantId }, ...options });
  }

  /** The Variant's current offers across Stores and sellers, at most `limit`; `has_more` tells. */
  offers(
    variantId: string,
    query: QueryParams<'list_variant_offers'> = {},
    options: CallOptions = {},
  ): Promise<OfferPage> {
    return this.http.request('list_variant_offers', {
      path: { variant_id: variantId },
      query,
      ...options,
    });
  }

  /** Lowest-price evidence for one market of the Variant, at most 366 days. */
  history(
    variantId: string,
    query: QueryParams<'list_variant_history'>,
    options: CallOptions = {},
  ): Paginator<'list_variant_history', VariantHistoryPoint> {
    return new Paginator(
      this.http,
      'list_variant_history',
      { path: { variant_id: variantId }, query, ...options },
      (page) => page.data,
    );
  }

  /** The complete lowest-price series for one market of the Variant, never truncated. */
  priceSeries(
    variantId: string,
    query: QueryParams<'get_variant_price_series'>,
    options: CallOptions = {},
  ): Promise<VariantPriceSeries> {
    return this.http.request('get_variant_price_series', {
      path: { variant_id: variantId },
      query,
      ...options,
    });
  }
}
