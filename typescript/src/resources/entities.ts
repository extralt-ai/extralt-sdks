import { Resource } from '../core/resource.js';
import type { CallOptions, QueryParams } from '../core/types.js';
import type { EntityLookup } from '../generated/openapi.js';

/** Store, Product, Variant or Listing ids found by name or id. */
export class Entities extends Resource {
  /** Finds Store, Product, Variant or Listing ids by text, or resolves one `id`. */
  search(query: QueryParams<'search_entities'>, options: CallOptions = {}): Promise<EntityLookup> {
    return this.http.request('search_entities', { query, ...options });
  }
}
