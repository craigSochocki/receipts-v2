// The review queue's calls, saved in D1 until the nightly copies them into
// rules/seeds/review_decisions.csv (pipeline/exporters/review_calls.py).
//   GET    /api/review/calls          the calls saved in the last 30 days, so the page skips decided items
//   POST   /api/review/calls          {item, decision, reason?}: saves a call, replacing an uncopied one for the item
//   DELETE /api/review/calls?id=<n>   undoes a call, only while it is fresh and not yet copied
// Every method needs a valid Cloudflare Access token (access.ts).

import { checkAccess, type AccessEnv } from './access';

export interface Statement {
  bind(...values: unknown[]): Statement;
  all(): Promise<{ results: Record<string, unknown>[] }>;
  run(): Promise<{ meta: { changes?: number; last_row_id?: number } }>;
}

export interface CallsDB {
  prepare(sql: string): Statement;
  exec(sql: string): Promise<unknown>;
}

export interface Env extends AccessEnv {
  RECEIPTS_DB: CallsDB;
}

export type Decision = 'approved' | 'rejected';

export interface SavedCall {
  id: number;
  item_id: string;
  proposed_bill_key: string;
  proposed_side: string;
  match_type: string;
  decision: Decision;
}

// The page offers 10 seconds; the server allows a little more for a slow phone connection.
export const UNDO_SECONDS = 30;
const KEPT_DAYS = 30;
const TIME_ZONE = 'America/Detroit'; // decided_on is Craig's calendar day

// One table, outside the nightly's load bookkeeping, so a load never drops or rewrites it.
// copied_at is set by the nightly once the call is in the repo.
export const SCHEMA =
  'CREATE TABLE IF NOT EXISTS review_calls (' +
  'id INTEGER PRIMARY KEY AUTOINCREMENT, item_id TEXT NOT NULL, item_kind TEXT NOT NULL, ' +
  "proposed_bill_key TEXT NOT NULL DEFAULT '', proposed_side TEXT NOT NULL DEFAULT '', match_type TEXT NOT NULL, " +
  "decision TEXT NOT NULL CHECK (decision IN ('approved', 'rejected')), reason TEXT NOT NULL DEFAULT '', " +
  'decided_on TEXT NOT NULL, decided_at TEXT NOT NULL, copied_at TEXT)';

const isText = (value: unknown, max: number): value is string => typeof value === 'string' && value.length <= max;
const optionalText = (value: unknown, max: number) => value === null || value === undefined || isText(value, max);

export function calendarDay(now: Date): string {
  return new Intl.DateTimeFormat('en-CA', { timeZone: TIME_ZONE }).format(now);
}

export async function listCalls(db: CallsDB, now: Date): Promise<SavedCall[]> {
  const since = new Date(now.getTime() - KEPT_DAYS * 86_400_000).toISOString();
  const { results } = await db
    .prepare(
      'SELECT id, item_id, proposed_bill_key, proposed_side, match_type, decision FROM review_calls ' +
        'WHERE decided_at >= ? ORDER BY id',
    )
    .bind(since)
    .all();
  return results as unknown as SavedCall[];
}

type Saved = { saved: SavedCall } | { error: string };

export async function saveCall(db: CallsDB, input: unknown, now: Date): Promise<Saved> {
  const { item, decision, reason } = (input ?? {}) as Record<string, unknown>;
  const proposal = (item ?? {}) as Record<string, unknown>;
  const { item_id, item_kind, bill_key, proposed_side, match_type } = proposal;
  if (decision !== 'approved' && decision !== 'rejected') return { error: 'Send approved or rejected.' };
  if (!isText(item_id, 200) || item_id === '' || !isText(item_kind, 40) || !isText(match_type, 40)) {
    return { error: 'Send the item as the queue shows it.' };
  }
  if (!optionalText(bill_key, 60) || !optionalText(proposed_side, 20) || !optionalText(reason, 1000)) {
    return { error: 'Send the item as the queue shows it, and a reason under 1,000 characters.' };
  }

  const call = {
    item_id,
    proposed_bill_key: (bill_key as string | null) ?? '',
    proposed_side: (proposed_side as string | null) ?? '',
    match_type,
    decision: decision as Decision,
  };
  // A second press on the same item replaces the first, as long as the first isn't in the repo yet.
  await db.prepare('DELETE FROM review_calls WHERE item_id = ? AND copied_at IS NULL').bind(item_id).run();
  const { meta } = await db
    .prepare(
      'INSERT INTO review_calls (item_id, item_kind, proposed_bill_key, proposed_side, match_type, decision, ' +
        'reason, decided_on, decided_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
    )
    .bind(
      call.item_id,
      item_kind,
      call.proposed_bill_key,
      call.proposed_side,
      call.match_type,
      call.decision,
      ((reason as string | null) ?? '').trim(),
      calendarDay(now),
      now.toISOString(),
    )
    .run();
  return { saved: { id: Number(meta.last_row_id), ...call } };
}

export async function undoCall(db: CallsDB, id: number, now: Date): Promise<boolean> {
  const fresh = new Date(now.getTime() - UNDO_SECONDS * 1000).toISOString();
  const { meta } = await db
    .prepare('DELETE FROM review_calls WHERE id = ? AND copied_at IS NULL AND decided_at >= ?')
    .bind(id, fresh)
    .run();
  return (meta.changes ?? 0) > 0;
}

interface Context {
  request: Request;
  env: Env;
}

const json = (body: unknown, status = 200) =>
  Response.json(body, { status, headers: { 'Cache-Control': 'no-store' } });

export async function onRequest({ request, env }: Context): Promise<Response> {
  const access = await checkAccess(request, env, new Date());
  if (!access.ok) return json({ error: access.reason }, access.status);
  if (!env.RECEIPTS_DB) return json({ error: 'Saving is not set up here: no database is bound.' }, 503);

  const db = env.RECEIPTS_DB;
  const now = new Date();
  try {
    await db.exec(SCHEMA);
    if (request.method === 'GET') return json({ calls: await listCalls(db, now) });
    if (request.method === 'POST') {
      const saved = await saveCall(db, await request.json().catch(() => null), now);
      return json(saved, 'error' in saved ? 400 : 200);
    }
    if (request.method === 'DELETE') {
      const id = Number(new URL(request.url).searchParams.get('id'));
      if (!Number.isInteger(id) || id <= 0) return json({ error: 'Send the id of the call to undo.' }, 400);
      return (await undoCall(db, id, now))
        ? json({ undone: true })
        : json({ error: 'Too late to undo: the call stands.' }, 409);
    }
    return json({ error: 'Use GET, POST or DELETE.' }, 405);
  } catch (error) {
    console.error('review calls failed', error);
    return json({ error: "The database didn't answer. Try again." }, 503);
  }
}
