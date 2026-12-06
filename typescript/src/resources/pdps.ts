import { BinaryResponse } from '../core/binary.js';
import { Paginator } from '../core/pagination.js';
import { Resource } from '../core/resource.js';
import type { CallOptions, QueryParams } from '../core/types.js';
import type { Pdp, PdpBodyList, PdpRaw } from '../generated/openapi.js';

/** Product detail pages read by a Run or an Import, with the bodies they were read from. */
export class Pdps extends Resource {
  /**
   * Lists PDPs oldest first, optionally from one Run or Import, one Store or one Listing.
   * `latest` keeps each Listing's latest PDP, the page as it is now; `url` finds the Listings a
   * URL reached.
   */
  list(
    query: QueryParams<'list_pdps'> = {},
    options: CallOptions = {},
  ): Paginator<'list_pdps', Pdp> {
    return new Paginator(this.http, 'list_pdps', { query, ...options }, (page) => page.data);
  }

  /** Counts PDPs with the filters of `list()`. With `latest`, the count is the number of Listings. */
  async count(query: QueryParams<'count_pdps'> = {}, options: CallOptions = {}): Promise<number> {
    const result = await this.http.request('count_pdps', { query, ...options });
    return result.count;
  }

  /**
   * Streams the PDPs of one Run or Import as Parquet (default) or JSON Lines, in no particular
   * order. `include_raw` adds every body the PDPs were read from, which makes the file much larger.
   */
  async export(
    query: QueryParams<'export_pdps'> = {},
    options: CallOptions = {},
  ): Promise<BinaryResponse> {
    return new BinaryResponse(await this.http.send('export_pdps', { query, ...options }));
  }

  get(pdpId: string, options: CallOptions = {}): Promise<Pdp> {
    return this.http.request('get_pdp', { path: { pdp_id: pdpId }, ...options });
  }

  /**
   * Lists the bodies a PDP was read from, without their text: the page as fetched, each store API
   * response by name, or an Import's record.
   */
  listRaw(pdpId: string, options: CallOptions = {}): Promise<PdpBodyList> {
    return this.http.request('list_pdp_raw', { path: { pdp_id: pdpId }, ...options });
  }

  /** One body read for a PDP, by the name `listRaw()` lists it under, such as `page`. */
  getRaw(pdpId: string, name: string, options: CallOptions = {}): Promise<PdpRaw> {
    return this.http.request('get_pdp_raw', { path: { pdp_id: pdpId, name }, ...options });
  }
}
