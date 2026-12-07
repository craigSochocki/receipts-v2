// GET /data/latest and /data/<snapshot>/<path>, read from the R2 bucket bound as RECEIPTS_DATA.
// Read-only: nothing here writes to or deletes from the bucket.

import { SNAPSHOT_ID, resolve, type TextStore } from './resolve';

interface BucketObject {
  text(): Promise<string>;
}

export interface Env {
  RECEIPTS_DATA: { get(key: string): Promise<BucketObject | null> };
}

interface Context {
  request: Request;
  env: Env;
  next(): Promise<Response>;
  waitUntil(promise: Promise<unknown>): void;
}

const LATEST_CACHE = 'public, max-age=300';
const SNAPSHOT_CACHE = 'public, max-age=31536000, immutable';

function textStore(env: Env): TextStore {
  return {
    async get(key) {
      const object = await env.RECEIPTS_DATA.get(key);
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

async function respond(url: URL, env: Env): Promise<Response> {
  const rest = url.pathname.replace(/^\/data/, '');
  if (url.search !== '') return notFound();
  const store = textStore(env);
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
): Promise<Response> {
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    return new Response('Method not allowed', { status: 405, headers: { Allow: 'GET, HEAD' } });
  }
  const url = new URL(request.url);
  // /data itself is the static data sources page.
  if (url.pathname === '/data' || url.pathname === '/data/') return next();
  const cacheKey = new Request(url.toString(), { method: 'GET' });
  const cache = edgeCache();
  let response = cache ? await cache.match(cacheKey) : undefined;
  if (!response) {
    response = await respond(url, env);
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
