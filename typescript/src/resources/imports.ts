import {
  type JobKind,
  type JobOptions,
  Resource,
  statusJob,
  type WaitOptions,
} from '../core/resource.js';
import type { CallOptions, QueryParams, RawBody } from '../core/types.js';
import type { Import } from '../generated/openapi.js';

/** Where an uploaded catalog comes from and how to read it. */
export type ImportCreateQuery = QueryParams<'create_import'> & {
  /** Defaults to the Blob's type, then `application/octet-stream`. */
  contentType?: string;
};

/** Catalog files turned into PDPs. */
export class Imports extends Resource {
  readonly #job: JobKind<Import> = statusJob('Import', (id, options) => this.get(id, options));

  /**
   * Uploads a catalog file and returns the finished Import. `store_host` names the Store every
   * record belongs to, with `country`; the Import adds the Store when the organization has none.
   * In Node.js, pass `await fs.openAsBlob(path)` to stream the file from disk. The call waits and
   * throws `JobFailedError` if the Import fails or its file is rejected. Pass `wait: false` to
   * return at once.
   */
  create(
    file: Blob | ArrayBuffer | ArrayBufferView | ReadableStream<Uint8Array>,
    { contentType, ...query }: ImportCreateQuery,
    options: JobOptions = {},
  ): Promise<Import> {
    const type =
      contentType ?? (file instanceof Blob && file.type ? file.type : 'application/octet-stream');
    return this.startJob(this.#job, options, (request) =>
      this.http.request('create_import', {
        query,
        body: file as RawBody,
        headers: { 'Content-Type': type },
        ...request,
      }),
    );
  }

  get(importId: string, options: CallOptions = {}): Promise<Import> {
    return this.http.request('get_import', { path: { import_id: importId }, ...options });
  }

  /** Waits until the Import is completed. Throws `JobFailedError` if it failed. */
  wait(importId: string, options: WaitOptions = {}): Promise<Import> {
    return this.waitForJob(this.#job, importId, options);
  }
}
