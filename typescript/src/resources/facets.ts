import { Resource } from '../core/resource.js';
import type { CallOptions, QueryParams } from '../core/types.js';
import type { Facets } from '../generated/openapi.js';

/** The filter values available within a scope. */
export class FacetsResource extends Resource {
  /** Filter values available within a scope, `limit` per dimension. */
  get(query: QueryParams<'get_facets'> = {}, options: CallOptions = {}): Promise<Facets> {
    return this.http.request('get_facets', { query, ...options });
  }
}
