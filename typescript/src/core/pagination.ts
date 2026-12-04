import type { HTTP } from './http.js';
import type { OperationId, RequestOptions, SuccessBody } from './types.js';

/**
 * Iterates every element of a cursor-paginated list across pages: `for await (const x of list)`.
 * Use `pages()` for whole pages or `firstPage()` for a single request.
 */
export class Paginator<K extends OperationId, T> implements AsyncIterable<T> {
  readonly #http: HTTP;
  readonly #operationId: K;
  readonly #options: RequestOptions<K>;
  readonly #elements: (page: SuccessBody<K>) => T[];

  constructor(
    http: HTTP,
    operationId: K,
    options: RequestOptions<K>,
    elements: (page: SuccessBody<K>) => T[],
  ) {
    this.#http = http;
    this.#operationId = operationId;
    this.#options = options;
    this.#elements = elements;
  }

  firstPage(): Promise<SuccessBody<K>> {
    return this.#http.request(this.#operationId, this.#options);
  }

  async *pages(): AsyncGenerator<SuccessBody<K>, void, undefined> {
    const query = (this.#options.query ?? {}) as { cursor?: string };
    let cursor = query.cursor;
    while (true) {
      const page = await this.#http.request(this.#operationId, {
        ...this.#options,
        query: { ...query, cursor },
      } as RequestOptions<K>);
      yield page;
      cursor = (page as { next_cursor?: string | null }).next_cursor ?? undefined;
      if (!cursor) return;
    }
  }

  async *[Symbol.asyncIterator](): AsyncGenerator<T, void, undefined> {
    for await (const page of this.pages()) yield* this.#elements(page);
  }
}
