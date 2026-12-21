import { DatabaseSync } from 'node:sqlite';
import { beforeEach, describe, expect, test } from 'vitest';
import type { CallsDB, Statement } from './calls';
import { listQueueItems, onRequest, QUEUE_SCHEMA, saveQueueDecision, undoQueueDecision, type Env } from './queue';

// D1's binding shape over an in-memory SQLite file (the calls.test.ts mold).
function memoryDB(): CallsDB {
  const sqlite = new DatabaseSync(':memory:');
  const statement = (sql: string, values: unknown[] = []): Statement => ({
    bind: (...next) => statement(sql, next),
    all: async () => ({ results: sqlite.prepare(sql).all(...(values as never[])) as Record<string, unknown>[] }),
    run: async () => {
      const { changes, lastInsertRowid } = sqlite.prepare(sql).run(...(values as never[]));
      return { meta: { changes: Number(changes), last_row_id: Number(lastInsertRowid) } };
    },
  });
  return { prepare: (sql) => statement(sql), exec: async (sql) => sqlite.exec(sql) };
}

const now = new Date('2026-12-21T15:00:00Z');
const HASH = 'a'.repeat(64);

// A placeholder held item, as absorb's file pass would write it — not a real record.
async function fileItem(db: CallsDB, over: Record<string, unknown> = {}) {
  const row = {
    item_id: `plain_english:119-hr-9999:${HASH.slice(0, 8)}`,
    kind: 'held',
    bill_key: '119-hr-9999',
    source_hash: HASH,
    bill_title: 'A placeholder bill',
    bill_summary: 'It does placeholder things.',
    reasoning: 'Held unpublished at generation: short_line must be one sentence of at most 20 words',
    rendering: '{"plain_english":"Words.","if_it_passes":"If it passes: things.","short_line":"A long line."}',
    flag_count: 0,
    attempt: 0,
    first_filed_at: '2026-12-21T07:05:00Z',
    ...over,
  };
  await db
    .prepare(
      'INSERT INTO explainer_queue_items (item_id, kind, bill_key, source_hash, bill_title, bill_summary, ' +
        'reasoning, rendering, flag_count, attempt, first_filed_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
    )
    .bind(
      row.item_id, row.kind, row.bill_key, row.source_hash, row.bill_title, row.bill_summary,
      row.reasoning, row.rendering, row.flag_count, row.attempt, row.first_filed_at,
    )
    .run();
  return row;
}

let db: CallsDB;
beforeEach(async () => {
  db = memoryDB();
  await db.exec(QUEUE_SCHEMA);
});

describe('listQueueItems', () => {
  test('lists waiting items and decided ones not yet absorbed, oldest first', async () => {
    const first = await fileItem(db);
    const second = await fileItem(db, {
      item_id: `plain_english_flag:119-hr-8888:${HASH.slice(0, 8)}`,
      kind: 'flag', bill_key: '119-hr-8888', bill_title: null, bill_summary: null,
      reasoning: 'Flagged by readers', rendering: null, flag_count: 3,
      first_filed_at: '2026-12-21T07:06:00Z',
    });
    await fileItem(db, {
      item_id: `plain_english:119-hr-7777:${HASH.slice(0, 8)}`,
      bill_key: '119-hr-7777', first_filed_at: '2026-12-21T07:04:00Z',
    });
    await db.exec("UPDATE explainer_queue_items SET absorbed_night = '2026-12-21.1' WHERE bill_key = '119-hr-7777'");
    await saveQueueDecision(db, { item_id: second.item_id, decision: 'rejected' }, now);

    const items = await listQueueItems(db);
    expect(items.map((item) => item.item_id)).toEqual([first.item_id, second.item_id]);
    expect(items[1]).toMatchObject({ status: 'decided', decision: 'rejected' });
  });

  test('creates the flags and events tables alongside the items', async () => {
    const { results } = await db
      .prepare("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")
      .all();
    expect(results.map((row) => row.name)).toEqual(
      expect.arrayContaining(['explainer_flags', 'explainer_queue_events', 'explainer_queue_items']),
    );
  });
});

describe('saveQueueDecision', () => {
  test('decides a waiting item, with the reason trimmed', async () => {
    const item = await fileItem(db);
    const result = await saveQueueDecision(
      db, { item_id: item.item_id, decision: 'rejected', reason: '  Keep it to the tax-credit point only.  ' }, now,
    );
    expect(result).toMatchObject({
      saved: {
        item_id: item.item_id, status: 'decided', decision: 'rejected',
        decision_reason: 'Keep it to the tax-credit point only.', decided_at: now.toISOString(),
      },
    });
  });

  test('a second press replaces the first while it is unabsorbed', async () => {
    const item = await fileItem(db);
    await saveQueueDecision(db, { item_id: item.item_id, decision: 'rejected', reason: 'Too long.' }, now);
    const result = await saveQueueDecision(db, { item_id: item.item_id, decision: 'approved' }, now);
    expect(result).toMatchObject({ saved: { decision: 'approved', decision_reason: '' } });
    const items = await listQueueItems(db);
    expect(items).toHaveLength(1);
  });

  test('refuses a decision once the nightly has absorbed it', async () => {
    const item = await fileItem(db);
    await saveQueueDecision(db, { item_id: item.item_id, decision: 'approved' }, now);
    await db.exec(`UPDATE explainer_queue_items SET absorbed_night = '2026-12-22.1' WHERE item_id = '${item.item_id}'`);
    expect(await saveQueueDecision(db, { item_id: item.item_id, decision: 'rejected' }, now)).toHaveProperty('error');
  });

  test('refuses anything but approved or rejected, an unknown item, and a long reason', async () => {
    const item = await fileItem(db);
    expect(await saveQueueDecision(db, { item_id: item.item_id, decision: 'maybe' }, now)).toHaveProperty('error');
    expect(await saveQueueDecision(db, { item_id: 'plain_english:nope:12345678', decision: 'approved' }, now))
      .toHaveProperty('error');
    expect(await saveQueueDecision(db, { item_id: item.item_id, decision: 'approved', reason: 'x'.repeat(1001) }, now))
      .toHaveProperty('error');
    expect(await saveQueueDecision(db, null, now)).toHaveProperty('error');
  });
});

describe('undoQueueDecision', () => {
  test('undoes a decision the nightly has not absorbed, back to waiting', async () => {
    const item = await fileItem(db);
    await saveQueueDecision(db, { item_id: item.item_id, decision: 'rejected', reason: 'Too long.' }, now);
    expect(await undoQueueDecision(db, item.item_id)).toBe(true);
    const items = await listQueueItems(db);
    expect(items[0]).toMatchObject({ status: 'waiting', decision: null, decision_reason: null, decided_at: null });
  });

  test('refuses to undo once absorbed, and refuses a waiting item', async () => {
    const item = await fileItem(db);
    expect(await undoQueueDecision(db, item.item_id)).toBe(false);
    await saveQueueDecision(db, { item_id: item.item_id, decision: 'approved' }, now);
    await db.exec(`UPDATE explainer_queue_items SET absorbed_night = '2026-12-22.1' WHERE item_id = '${item.item_id}'`);
    expect(await undoQueueDecision(db, item.item_id)).toBe(false);
  });
});

describe('onRequest', () => {
  const request = (method: string, url = 'https://receipts.example/api/review/queue') =>
    new Request(url, { method });

  test('fails closed when Access is not set up', async () => {
    const response = await onRequest({ request: request('GET'), env: {} as Env });
    expect(response.status).toBe(503);
  });

  test('refuses a request with no Access token', async () => {
    const env = { ACCESS_TEAM_DOMAIN: 'placeholder.cloudflareaccess.com', ACCESS_AUD: 'placeholder-aud' } as Env;
    const response = await onRequest({ request: request('GET'), env });
    expect(response.status).toBe(401);
  });
});
