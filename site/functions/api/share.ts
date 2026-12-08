// POST /api/share with {question, query, snapshot_id}. Reruns the query here, never trusting rows
// the browser sends, and freezes the answer at RECEIPTS_SHARED/<sha256>.json, written once and
// kept (choice 11). Returns {hash}; the share opens at /api/shared/<hash>.

import { runQuery, shownSnapshot, type RecordsDB, type Row } from './records';

export interface SharedBucket {
  head(key: string): Promise<unknown>;
  get(key: string): Promise<{ text(): Promise<string> } | null>;
  put(key: string, value: string, options?: object): Promise<unknown>;
}

export interface Env {
  RECEIPTS_DB: RecordsDB;
  RECEIPTS_SHARED: SharedBucket;
}

export interface Shared {
  question: string;
  query: string;
  snapshot_id: string;
  columns: string[];
  rows: Row[];
  truncated: boolean;
  shared_at: string;
}

export type Shares =
  | { hash: string }
  | { stale: true; snapshot_id: string }
  | { error: string }
  | { busy: true };

export const sharedKey = (hash: string) => `${hash}.json`;

async function sha256(text: string): Promise<string> {
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
  return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, '0')).join('');
}

const isText = (value: unknown, max: number): value is string =>
  typeof value === 'string' && value.trim() !== '' && value.length <= max;

export async function share(input: unknown, env: Env, now: Date): Promise<Shares> {
  const { question, query, snapshot_id } = (input ?? {}) as Record<string, unknown>;
  if (!isText(question, 300) || !isText(query, 4000) || !isText(snapshot_id, 40)) {
    return { error: 'Send the question, query and snapshot_id of an answer.' };
  }
  const shown = await shownSnapshot(env.RECEIPTS_DB);
  if (shown === null) return { busy: true };
  // D1 shows one snapshot at a time, so an answer from an earlier one can't be rerun to share.
  if (shown !== snapshot_id) return { stale: true, snapshot_id: shown };

  const ran = await runQuery(env.RECEIPTS_DB, query);
  if (!ran.ok) return { error: ran.reason };

  const hash = await sha256(JSON.stringify([question, query, snapshot_id]));
  if ((await env.RECEIPTS_SHARED.head(sharedKey(hash))) !== null) return { hash };
  const frozen: Shared = {
    question,
    query,
    snapshot_id,
    columns: ran.columns,
    rows: ran.rows,
    truncated: ran.truncated,
    shared_at: now.toISOString(),
  };
  await env.RECEIPTS_SHARED.put(sharedKey(hash), JSON.stringify(frozen), {
    httpMetadata: { contentType: 'application/json' },
  });
  return { hash };
}

interface Context {
  request: Request;
  env: Env;
}

export async function onRequestPost({ request, env }: Context): Promise<Response> {
  let input: unknown;
  try {
    input = await request.json();
  } catch {
    input = null;
  }
  let result: Shares;
  try {
    result = await share(input, env, new Date());
  } catch (error) {
    console.error('share failed', error);
    result = { busy: true };
  }
  const status = 'error' in result ? 400 : 'stale' in result ? 409 : 200;
  return Response.json(result, { status, headers: { 'Cache-Control': 'no-store' } });
}
