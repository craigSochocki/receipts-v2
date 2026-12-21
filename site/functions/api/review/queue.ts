// The plain-English explainers' review queue, living in D1 as the speed layer
// (design: receipts-cycle1-review-queue-design-v2.md). The nightly's absorb steps
// file held items and reader flags here, apply Craig's decisions into the
// explainer state, and prune what has been applied; workflow 02 copies the
// event log into rules/queue/record.csv, the durable history.
//   GET    /api/review/queue               waiting items, plus decided ones the nightly hasn't absorbed yet
//   POST   /api/review/queue               {item_id, decision, reason?}: decides an item, replacing an unabsorbed decision
//   DELETE /api/review/queue?item_id=<id>  undoes a decision, only while the nightly hasn't absorbed it
// Every method needs a valid Cloudflare Access token (access.ts). The three
// tables sit outside the nightly's load bookkeeping, like review_calls, so a
// load never drops or rewrites them.

import { checkAccess, type AccessEnv } from './access';
import type { CallsDB, Decision } from './calls';

export interface Env extends AccessEnv {
  RECEIPTS_DB: CallsDB;
}

export type QueueKind = 'held' | 'correction' | 'flag';

export interface QueueItem {
  item_id: string;
  kind: QueueKind;
  bill_key: string;
  source_hash: string;
  bill_title: string | null;
  bill_summary: string | null;
  reasoning: string | null;
  rendering: string | null;
  flag_count: number;
  attempt: number;
  status: 'waiting' | 'decided';
  decision: Decision | null;
  decision_reason: string | null;
  first_filed_at: string;
  decided_at: string | null;
  absorbed_night: string | null;
}

export const QUEUE_SCHEMA =
  'CREATE TABLE IF NOT EXISTS explainer_queue_items (' +
  'item_id TEXT PRIMARY KEY, kind TEXT NOT NULL, bill_key TEXT NOT NULL, source_hash TEXT NOT NULL, ' +
  'bill_title TEXT, bill_summary TEXT, reasoning TEXT, rendering TEXT, ' +
  'flag_count INTEGER NOT NULL DEFAULT 0, attempt INTEGER NOT NULL DEFAULT 0, ' +
  "status TEXT NOT NULL DEFAULT 'waiting' CHECK (status IN ('waiting', 'decided')), " +
  "decision TEXT CHECK (decision IN ('approved', 'rejected')), decision_reason TEXT, " +
  'first_filed_at TEXT NOT NULL, decided_at TEXT, absorbed_night TEXT); ' +
  'CREATE TABLE IF NOT EXISTS explainer_flags (' +
  'id INTEGER PRIMARY KEY AUTOINCREMENT, bill_key TEXT NOT NULL, source_hash TEXT NOT NULL, ' +
  'ip_hash TEXT NOT NULL, filed_at TEXT NOT NULL, absorbed_night TEXT); ' +
  'CREATE TABLE IF NOT EXISTS explainer_queue_events (' +
  'id INTEGER PRIMARY KEY AUTOINCREMENT, item_id TEXT NOT NULL, item_kind TEXT NOT NULL, ' +
  'bill_key TEXT NOT NULL, source_hash TEXT NOT NULL, event TEXT NOT NULL, reason TEXT, ' +
  'at TEXT NOT NULL, copied_at TEXT)';

const isText = (value: unknown, max: number): value is string => typeof value === 'string' && value.length <= max;
const optionalText = (value: unknown, max: number) => value === null || value === undefined || isText(value, max);

export async function listQueueItems(db: CallsDB): Promise<QueueItem[]> {
  const { results } = await db
    .prepare(
      'SELECT * FROM explainer_queue_items ' +
        'WHERE absorbed_night IS NULL ORDER BY first_filed_at, item_id',
    )
    .all();
  return results as unknown as QueueItem[];
}

async function findItem(db: CallsDB, itemId: string): Promise<QueueItem | null> {
  const { results } = await db.prepare('SELECT * FROM explainer_queue_items WHERE item_id = ?').bind(itemId).all();
  return (results[0] as unknown as QueueItem) ?? null;
}

type Saved = { saved: QueueItem } | { error: string };

export async function saveQueueDecision(db: CallsDB, input: unknown, now: Date): Promise<Saved> {
  const { item_id, decision, reason } = (input ?? {}) as Record<string, unknown>;
  if (decision !== 'approved' && decision !== 'rejected') return { error: 'Send approved or rejected.' };
  if (!isText(item_id, 200) || item_id === '') return { error: 'Send the item as the queue shows it.' };
  if (!optionalText(reason, 1000)) return { error: 'Send a reason under 1,000 characters.' };

  const item = await findItem(db, item_id);
  if (!item) return { error: 'That item is no longer in the queue.' };
  if (item.absorbed_night !== null) return { error: 'Too late: the nightly has already taken that decision.' };

  // A second press on the same item replaces the first, as long as the nightly hasn't absorbed it.
  await db
    .prepare(
      "UPDATE explainer_queue_items SET status = 'decided', decision = ?, decision_reason = ?, decided_at = ? " +
        'WHERE item_id = ?',
    )
    .bind(decision, ((reason as string | null) ?? '').trim(), now.toISOString(), item_id)
    .run();
  return { saved: (await findItem(db, item_id)) as QueueItem };
}

export async function undoQueueDecision(db: CallsDB, itemId: string): Promise<boolean> {
  const { meta } = await db
    .prepare(
      "UPDATE explainer_queue_items SET status = 'waiting', decision = NULL, decision_reason = NULL, decided_at = NULL " +
        "WHERE item_id = ? AND status = 'decided' AND absorbed_night IS NULL",
    )
    .bind(itemId)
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
    await db.exec(QUEUE_SCHEMA);
    if (request.method === 'GET') return json({ items: await listQueueItems(db) });
    if (request.method === 'POST') {
      const saved = await saveQueueDecision(db, await request.json().catch(() => null), now);
      return json(saved, 'error' in saved ? 400 : 200);
    }
    if (request.method === 'DELETE') {
      const itemId = new URL(request.url).searchParams.get('item_id');
      if (!itemId) return json({ error: 'Send the item_id of the decision to undo.' }, 400);
      return (await undoQueueDecision(db, itemId))
        ? json({ undone: true })
        : json({ error: 'Too late to undo: the decision stands.' }, 409);
    }
    return json({ error: 'Use GET, POST or DELETE.' }, 405);
  } catch (error) {
    console.error('review queue failed', error);
    return json({ error: "The database didn't answer. Try again." }, 503);
  }
}
