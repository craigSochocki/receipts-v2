// POST /api/explainers/flag — a reader saying "this rendering looks wrong" on a
// bill card (design: receipts-cycle1-review-queue-design-v2.md). The site's first
// anonymous write, so it is deliberately dumb: shape checks and a Turnstile
// verification, then one row in the explainer_flags inbox. Whether the named
// (bill, source hash) is a published rendering is the nightly absorb's call,
// against the state record — never this endpoint's — so a well-formed,
// Turnstile-passing request always gets the same 202 and the endpoint leaks
// nothing. No rendering text is accepted, stored, or trusted: the body has no
// text field at all.
//   GET  /api/explainers/flag   {site_key} for the card button, or 503 while unconfigured
//   POST /api/explainers/flag   {bill_key, source_hash, turnstile_token} -> 202 {"ok": true}
//
// One-time setup (Craig, Cloudflare dashboard): create the Turnstile widget and
// set TURNSTILE_SITE_KEY (variable) and TURNSTILE_SECRET_KEY (secret) on Pages,
// plus IP_HASH_SALT (secret). Until all three exist the endpoint refuses and
// the card button hides itself — flagging is never accepted unverified.

import type { CallsDB } from '../review/calls';

// This endpoint owns its table's creation, the calls.ts pattern; the queue
// API's schema (Q1) carries the same statement, and IF NOT EXISTS keeps the
// two from ever colliding.
export const FLAG_SCHEMA =
  'CREATE TABLE IF NOT EXISTS explainer_flags (' +
  'id INTEGER PRIMARY KEY AUTOINCREMENT, bill_key TEXT NOT NULL, source_hash TEXT NOT NULL, ' +
  'ip_hash TEXT NOT NULL, filed_at TEXT NOT NULL, absorbed_night TEXT)';

export interface FlagEnv {
  RECEIPTS_DB: CallsDB;
  TURNSTILE_SITE_KEY?: string;
  TURNSTILE_SECRET_KEY?: string;
  IP_HASH_SALT?: string;
}

const SITEVERIFY = 'https://challenges.cloudflare.com/turnstile/v0/siteverify';
const BILL_KEY = /^[0-9]{1,3}-[a-z]{1,10}-[0-9]{1,6}$/;
const SOURCE_HASH = /^[0-9a-f]{64}$/;

const isText = (value: unknown, max: number): value is string => typeof value === 'string' && value.length <= max;

export function flagConfigured(env: FlagEnv): boolean {
  return Boolean(env.TURNSTILE_SITE_KEY?.trim() && env.TURNSTILE_SECRET_KEY?.trim() && env.IP_HASH_SALT?.trim());
}

export type VerifyFetch = (
  url: string,
  init: { method: string; body: URLSearchParams },
) => Promise<{ ok: boolean; json(): Promise<unknown> }>;

const siteverify: VerifyFetch = (url, init) => fetch(url, init);

export async function verifyTurnstile(token: string, secret: string, verify: VerifyFetch = siteverify): Promise<boolean> {
  try {
    const response = await verify(SITEVERIFY, {
      method: 'POST',
      body: new URLSearchParams({ secret, response: token }),
    });
    if (!response.ok) return false;
    const data = (await response.json()) as { success?: unknown };
    return data.success === true;
  } catch {
    return false;
  }
}

// The raw IP is never stored: a salted hash is enough for absorb's per-IP cap.
export async function ipHash(ip: string, salt: string): Promise<string> {
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(`${salt}:${ip}`));
  return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, '0')).join('');
}

type Filed = { status: 202 } | { status: 400 | 403 | 503; error: string };

export async function fileFlag(
  db: CallsDB,
  input: unknown,
  env: FlagEnv,
  ip: string,
  now: Date,
  verify: VerifyFetch = siteverify,
): Promise<Filed> {
  if (!flagConfigured(env)) return { status: 503, error: 'Flagging is not set up here yet.' };
  const { bill_key, source_hash, turnstile_token } = (input ?? {}) as Record<string, unknown>;
  if (!isText(bill_key, 40) || !BILL_KEY.test(bill_key)) return { status: 400, error: 'Send the bill as the card shows it.' };
  if (!isText(source_hash, 64) || !SOURCE_HASH.test(source_hash)) {
    return { status: 400, error: 'Send the rendering as the card shows it.' };
  }
  if (!isText(turnstile_token, 2048) || turnstile_token === '') {
    return { status: 403, error: 'The bot check did not run. Try again.' };
  }
  if (!(await verifyTurnstile(turnstile_token, env.TURNSTILE_SECRET_KEY as string, verify))) {
    return { status: 403, error: 'The bot check failed. Try again.' };
  }
  await db
    .prepare('INSERT INTO explainer_flags (bill_key, source_hash, ip_hash, filed_at) VALUES (?, ?, ?, ?)')
    .bind(bill_key, source_hash, await ipHash(ip, env.IP_HASH_SALT as string), now.toISOString())
    .run();
  return { status: 202 };
}

interface Context {
  request: Request;
  env: FlagEnv;
}

const json = (body: unknown, status = 200) =>
  Response.json(body, { status, headers: { 'Cache-Control': 'no-store' } });

export async function onRequest({ request, env }: Context): Promise<Response> {
  if (request.method === 'GET') {
    return flagConfigured(env)
      ? json({ site_key: env.TURNSTILE_SITE_KEY })
      : json({ error: 'Flagging is not set up here yet.' }, 503);
  }
  if (request.method !== 'POST') return json({ error: 'Use GET or POST.' }, 405);
  if (!env.RECEIPTS_DB) return json({ error: 'Flagging is not set up here: no database is bound.' }, 503);
  try {
    await env.RECEIPTS_DB.exec(FLAG_SCHEMA);
    const filed = await fileFlag(
      env.RECEIPTS_DB,
      await request.json().catch(() => null),
      env,
      request.headers.get('CF-Connecting-IP') ?? '',
      new Date(),
    );
    return 'error' in filed ? json({ error: filed.error }, filed.status) : json({ ok: true }, 202);
  } catch (error) {
    console.error('explainer flag failed', error);
    return json({ error: "The database didn't answer. Try again." }, 503);
  }
}
