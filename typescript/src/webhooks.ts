// Verifies and reads the events Extralt POSTs to webhook endpoints. Deliveries follow Standard
// Webhooks (https://www.standardwebhooks.com/): the `webhook-id`, `webhook-timestamp` and
// `webhook-signature` headers carry an HMAC-SHA256 signature, made with the endpoint's `whsec_`
// secret, of the id, the timestamp and the raw body.
import { WebhookVerificationError } from './core/errors.js';
import type { ImportEvent, RunEvent, StoreEvent, WebhookTestEvent } from './generated/openapi.js';

const DEFAULT_TOLERANCE = 300_000;

/**
 * A Store's crawler is ready, or its build failed, including a store the build refused. `data` is
 * the Store, with `state` null.
 */
export interface StoreWebhookEvent extends StoreEvent {
  type: 'store.ready' | 'store.failed';
}

/**
 * A Run reached its final status. `run.changes` follows that status when the Run's analytics
 * found Changes: read them with `changes.list({ run_id: event.data.id })`.
 */
export interface RunWebhookEvent extends RunEvent {
  type: 'run.completed' | 'run.stopped' | 'run.failed' | 'run.changes';
}

/**
 * An Import reached its final status. `import.changes` follows that status when the Import's
 * analytics found Changes: read them with `changes.list({ import_id: event.data.id })`.
 */
export interface ImportWebhookEvent extends ImportEvent {
  type: 'import.completed' | 'import.failed' | 'import.changes';
}

/** Sent by `webhooks.test()` or from the dashboard, whatever event types the endpoint wants. */
export interface TestWebhookEvent extends WebhookTestEvent {
  type: 'webhook.test';
}

/**
 * An event Extralt sends to a webhook endpoint, narrowed by its `type`. Each event's `id` stays
 * the same across retries and redeliveries: deduplicate on it. New event types are added within
 * v1 and `verifyWebhook` returns them too, so keep a `default` branch that ignores them rather
 * than an exhaustive `never` check.
 */
export type WebhookEvent =
  | StoreWebhookEvent
  | RunWebhookEvent
  | ImportWebhookEvent
  | TestWebhookEvent;

/** Request headers: a `Headers` object or a plain object such as Node.js's `request.headers`. */
export type WebhookHeaders = Headers | Record<string, string | string[] | undefined>;

export interface VerifyWebhookOptions {
  /**
   * How far a delivery's timestamp may be from the clock, in milliseconds, before it is refused as
   * a replay. Defaults to five minutes.
   */
  tolerance?: number;
}

/**
 * Checks a delivery's signature and returns its event. Pass the raw request body exactly as
 * received, before any JSON parsing, the request's headers and the endpoint's `whsec_` secret.
 * Throws `WebhookVerificationError` when a header is missing, the signature does not match, or the
 * timestamp is outside the tolerance.
 */
export async function verifyWebhook(
  payload: string | Uint8Array | ArrayBuffer,
  headers: WebhookHeaders,
  secret: string,
  options: VerifyWebhookOptions = {},
): Promise<WebhookEvent> {
  if (
    typeof payload !== 'string' &&
    !(payload instanceof Uint8Array || payload instanceof ArrayBuffer)
  ) {
    throw new TypeError('payload must be the raw request body, not parsed JSON');
  }
  const body =
    typeof payload === 'string' ? new TextEncoder().encode(payload) : new Uint8Array(payload);
  const id = header(headers, 'webhook-id');
  const timestamp = header(headers, 'webhook-timestamp');
  const signatures = header(headers, 'webhook-signature');
  if (!id || !timestamp || !signatures) {
    throw new WebhookVerificationError(
      'The webhook-id, webhook-timestamp and webhook-signature headers are required.',
    );
  }
  if (!/^\d+$/.test(timestamp)) {
    throw new WebhookVerificationError('The webhook-timestamp header is not a number.');
  }
  if (Math.abs(Date.now() - Number(timestamp) * 1000) > (options.tolerance ?? DEFAULT_TOLERANCE)) {
    throw new WebhookVerificationError('The webhook timestamp is outside the tolerance.');
  }
  const key = await crypto.subtle.importKey(
    'raw',
    secretKey(secret),
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['verify'],
  );
  const prefix = new TextEncoder().encode(`${id}.${timestamp}.`);
  const signed = new Uint8Array(prefix.length + body.length);
  signed.set(prefix);
  signed.set(body, prefix.length);
  let verified = false;
  for (const signature of signatures.split(' ')) {
    const [version, value] = signature.split(',', 2);
    const bytes = version === 'v1' && value ? base64Bytes(value) : undefined;
    if (bytes && (await crypto.subtle.verify('HMAC', key, bytes, signed))) {
      verified = true;
      break;
    }
  }
  if (!verified) throw new WebhookVerificationError('No webhook signature matches the payload.');
  let event: unknown;
  try {
    event = JSON.parse(new TextDecoder().decode(body));
  } catch {
    throw new WebhookVerificationError('The webhook payload is not JSON.');
  }
  if (event === null || typeof event !== 'object' || Array.isArray(event)) {
    throw new WebhookVerificationError('The webhook payload is not an event.');
  }
  return event as WebhookEvent;
}

function header(headers: WebhookHeaders, name: string): string | undefined {
  if (headers instanceof Headers) return headers.get(name) ?? undefined;
  for (const [key, value] of Object.entries(headers)) {
    if (key.toLowerCase() === name) return Array.isArray(value) ? value.join(' ') : value;
  }
  return undefined;
}

function secretKey(secret: string): Uint8Array<ArrayBuffer> {
  const key = base64Bytes(secret.replace(/^whsec_/, ''));
  if (!key) throw new TypeError("secret must be the endpoint's whsec_ signing secret");
  return key;
}

function base64Bytes(value: string): Uint8Array<ArrayBuffer> | undefined {
  try {
    return Uint8Array.from(atob(value), (char) => char.charCodeAt(0));
  } catch {
    return undefined;
  }
}
