import { Resource } from '../core/resource.js';
import type { CallOptions, QueryParams } from '../core/types.js';
import type {
  AssortmentOverlapAnalysis,
  AvailabilityChangesAnalysis,
  PriceMovementsAnalysis,
  PricePositionAnalysis,
} from '../generated/openapi.js';

/**
 * Packaged Analyses. Each returns its summary, coverage and freshness for the whole scope, and at
 * most `limit` groups of evidence rows in `data`. A group is the rows that differ only in their
 * options, such as a Product's Variants with the same result: its `count` rows, `options_shared`
 * and `options_varying`, and the first 1,000 rows as `members`.
 */
export class Analyses extends Resource {
  /** Each current Variant's price at the reference Store against its competitors. */
  pricePosition(
    query: QueryParams<'analyze_price_position'>,
    options: CallOptions = {},
  ): Promise<PricePositionAnalysis> {
    return this.http.request('analyze_price_position', { query, ...options });
  }

  /** Net price change of each Listing or seller series since `from`, at most 90 days ago. */
  priceMovements(
    query: QueryParams<'analyze_price_movements'>,
    options: CallOptions = {},
  ): Promise<PriceMovementsAnalysis> {
    return this.http.request('analyze_price_movements', { query, ...options });
  }

  /** Current availability of each offer series and its net change since `from`. */
  availabilityChanges(
    query: QueryParams<'analyze_availability_changes'>,
    options: CallOptions = {},
  ): Promise<AvailabilityChangesAnalysis> {
    return this.http.request('analyze_availability_changes', { query, ...options });
  }

  /** Variants the two Stores share or carry alone, excluding stale Listings. */
  assortmentOverlap(
    query: QueryParams<'analyze_assortment_overlap'>,
    options: CallOptions = {},
  ): Promise<AssortmentOverlapAnalysis> {
    return this.http.request('analyze_assortment_overlap', { query, ...options });
  }
}
