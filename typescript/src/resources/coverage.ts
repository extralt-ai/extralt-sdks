import { Resource } from '../core/resource.js';
import type { CallOptions } from '../core/types.js';
import type { CoverageSummary } from '../generated/openapi.js';

/** What the organization's dataset covers. */
export class Coverage extends Resource {
  /** Totals and coverage by country, category and Store. */
  get(options: CallOptions = {}): Promise<CoverageSummary> {
    return this.http.request('get_coverage', options);
  }
}
