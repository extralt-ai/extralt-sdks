import { BinaryResponse } from '../core/binary.js';
import { Paginator } from '../core/pagination.js';
import { Resource } from '../core/resource.js';
import type { CallOptions, QueryParams } from '../core/types.js';
import type {
  MarketVariant,
  OfferPage,
  Variant,
  VariantHistoryPoint,
  VariantPriceSeries,
} from '../generated/openapi.js';

/**
 * The Variants of one market with each Store's price, stock and sale, and one Variant with its
 * evidence, offers, history and price series.
 */
export class Variants extends Resource {
  /**
   * The Variants of one market, each with a cell per Store that offers it: its price, compare-at
   * price, stock, sellers and evidence, whether it is cheapest, and with `compare_from` its gap to
   * that Store. The market and the filters work as in `products.list()`, and Variants compare
   * exactly. Every page carries the full-scope `count` and `unmatched_sku_count`.
   */
  list(
    query: QueryParams<'list_variants'> = {},
    options: CallOptions = {},
  ): Paginator<'list_variants', MarketVariant> {
    return new Paginator(this.http, 'list_variants', { query, ...options }, (page) => page.data);
  }

  /**
   * Streams the cells of `list()` with the same filters as Parquet or JSON Lines, a line per
   * Variant and Store, in no particular order: the Variant's market and the Store's price,
   * compare-at price, stock and seller, and with `compare_from` its gaps to that Store.
   */
  async export(
    query: QueryParams<'export_variants'> = {},
    options: CallOptions = {},
  ): Promise<BinaryResponse> {
    return new BinaryResponse(await this.http.send('export_variants', { query, ...options }));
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

  /**
   * Lowest-price evidence for one market of the Variant, at most 366 days. The market defaults to
   * `new` in the currency the most Stores price it in now; pass `currency` when no Store offers it
   * in that condition now.
   */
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

  /**
   * The complete lowest-price series for one market of the Variant, never truncated; the market
   * defaults as in `history()`.
   */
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
