// GET /data/latest and /data/<snapshot>/<path>, read from the R2 bucket bound as RECEIPTS_DATA.
// Read-only: nothing here writes to or deletes from the bucket.

import { SNAPSHOT_ID, resolve, type TextStore } from './resolve';

interface BucketObject {
  text(): Promise<string>;
}

export interface Env {
  RECEIPTS_DATA?: { get(key: string): Promise<BucketObject | null> };
}

// Preview deploys have no R2 binding (it is set for production only), so they read the live site's data instead.
export const LIVE_ORIGIN = 'https://receipts-v2.pages.dev';

interface Context {
  request: Request;
  env: Env;
  next(): Promise<Response>;
  waitUntil(promise: Promise<unknown>): void;
}

const LATEST_CACHE = 'public, max-age=300';
const SNAPSHOT_CACHE = 'public, max-age=31536000, immutable';

function textStore(bucket: NonNullable<Env['RECEIPTS_DATA']>): TextStore {
  return {
    async get(key) {
      const object = await bucket.get(key);
      return object === null ? null : object.text();
    },
  };
}

function json(body: string, cacheControl: string, etag?: string): Response {
  const headers = new Headers({ 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': cacheControl });
  if (etag) headers.set('ETag', `"${etag}"`);
  return new Response(body, { headers });
}

function notFound(): Response {
  return new Response('Not found', { status: 404, headers: { 'Cache-Control': 'public, max-age=60' } });
}

async function respond(url: URL, bucket: NonNullable<Env['RECEIPTS_DATA']>): Promise<Response> {
  const rest = url.pathname.replace(/^\/data/, '');
  if (url.search !== '') return notFound();
  const store = textStore(bucket);
  if (rest === '/latest') {
    const latest = await store.get('latest.json');
    return latest === null ? notFound() : json(latest, LATEST_CACHE);
  }
  const match = /^\/([^/]+)\/(.+)$/.exec(rest);
  if (!match || !SNAPSHOT_ID.test(match[1])) return notFound();
  const blobKey = await resolve(store, match[1], match[2]);
  if (blobKey === null) return notFound();
  const blob = await store.get(blobKey);
  if (blob === null) return notFound();
  return json(blob, SNAPSHOT_CACHE, blobKey.slice('blobs/'.length, -'.json'.length));
}

function edgeCache(): Cache | null {
  const cacheStorage = (globalThis as { caches?: { default?: Cache } }).caches;
  return cacheStorage?.default ?? null;
}

export async function handle(
  request: Request,
  env: Env,
  next: () => Promise<Response> = async () => notFound(),
  waitUntil: (promise: Promise<unknown>) => void = () => {},
  fetcher: typeof fetch = fetch,
): Promise<Response> {
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    return new Response('Method not allowed', { status: 405, headers: { Allow: 'GET, HEAD' } });
  }
  const url = new URL(request.url);
  // /data itself is the static data sources page.
  if (url.pathname === '/data' || url.pathname === '/data/') return next();
  const bucket = env.RECEIPTS_DATA;
  if (bucket === undefined) {
    if (url.origin === LIVE_ORIGIN) return new Response('Data store not bound', { status: 503 });
    return fetcher(`${LIVE_ORIGIN}${url.pathname}${url.search}`, { method: request.method });
  }
  const cacheKey = new Request(url.toString(), { method: 'GET' });
  const cache = edgeCache();
  let response = cache ? await cache.match(cacheKey) : undefined;
  if (!response) {
    response = await respond(url, bucket);
    if (cache && response.ok && response.headers.has('Cache-Control')) {
      waitUntil(cache.put(cacheKey, response.clone()));
    }
  }
  const etag = response.headers.get('ETag');
  if (etag && request.headers.get('If-None-Match') === etag) {
    return new Response(null, { status: 304, headers: response.headers });
  }
  return request.method === 'HEAD' ? new Response(null, { headers: response.headers }) : response;
}

export const onRequest = (context: Context): Promise<Response> =>
  handle(context.request, context.env, () => context.next(), (promise) => context.waitUntil(promise));
