import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import { describe, expect, test } from 'vitest';
import { changes } from './changes';
import { onRequestPost, share, type Env, type Shared } from './share';
import { onRequestGet, reopen } from './shared/[hash]';

// D1 is played by SQLite with the pipeline's real schema. Two loads of placeholder totals (not
// real filings): A's figure moves from 100 to 150, B stays at 200, and C first appears in load 2.
const SCHEMA = readFileSync(new URL('../../../pipeline/d1/schema.sql', import.meta.url), 'utf8');
const NOW = new Date('2026-12-08T15:00:00Z');
const QUERY = 'select candidate_id, individual_itemized_cents from ask_candidate_totals order by candidate_id';

function fakeD1() {
  const db = new DatabaseSync(':memory:');
  db.exec(SCHEMA);
  db.exec(`
    insert into loads values (1, '2026-12-08'), (2, '2026-12-09');
    insert into loaded values ('candidate_totals', 'x', 1, null);
    insert into candidate_totals values
      ('A', 'H', 100, null, 'matches', 0, null, null, 'a1', 1, 2),
      ('A', 'H', 150, null, 'matches', 0, null, null, 'a2', 2, null),
      ('B', 'H', 200, null, 'matches', 0, null, null, 'b1', 1, null),
      ('C', 'H', 300, null, 'matches', 0, null, null, 'c2', 2, null);
    pragma query_only = on;
  `);
  return {
    db: {
      prepare: (sql: string) => ({
        all: async () => ({ results: db.prepare(sql).all() as Record<string, unknown>[], meta: { rows_written: 0 } }),
      }),
    },
    // The nightly load finishing: the views move to the next snapshot.
    advance: () => db.exec("pragma query_only = off; update loaded set current_load = 2; pragma query_only = on"),
  };
}

function fakeBucket() {
  const files = new Map<string, string>();
  let puts = 0;
  return {
    files,
    puts: () => puts,
    bucket: {
      head: async (key: string) => (files.has(key) ? {} : null),
      get: async (key: string) => (files.has(key) ? { text: async () => files.get(key)! } : null),
      put: async (key: string, value: string) => { puts += 1; files.set(key, value); },
    },
  };
}

function setup() {
  const d1 = fakeD1();
  const shared = fakeBucket();
  const env: Env = { RECEIPTS_DB: d1.db, RECEIPTS_SHARED: shared.bucket };
  return { d1, shared, env };
}

const answer = { question: 'Who raised what?', query: QUERY, snapshot_id: '2026-12-08' };

describe('share', () => {
  test('sharing twice stores once and gives the same link', async () => {
    const { shared, env } = setup();
    const first = await share(answer, env, NOW);
    const second = await share(answer, env, NOW);
    expect('hash' in first && first.hash).toMatch(/^[0-9a-f]{64}$/);
    expect(JSON.stringify(second)).toBe(JSON.stringify(first));
    expect(shared.puts()).toBe(1);
    expect([...shared.files.keys()][0]).toMatch(/^[0-9a-f]{64}\.json$/);
  });

  test('rows sent by the browser are ignored; the stored rows come from D1', async () => {
    const { shared, env } = setup();
    await share({ ...answer, rows: [{ candidate_id: 'A', individual_itemized_cents: 999999 }] }, env, NOW);
    const stored = JSON.parse([...shared.files.values()][0]) as Shared;
    expect(stored).toEqual({
      question: 'Who raised what?',
      query: QUERY,
      snapshot_id: '2026-12-08',
      columns: ['candidate_id', 'individual_itemized_cents'],
      rows: [
        { candidate_id: 'A', individual_itemized_cents: 100 },
        { candidate_id: 'B', individual_itemized_cents: 200 },
      ],
      truncated: false,
      shared_at: '2026-12-08T15:00:00.000Z',
    });
  });

  test('an answer from an earlier snapshot is stale and stores nothing', async () => {
    const { d1, shared, env } = setup();
    d1.advance();
    expect(await share(answer, env, NOW)).toEqual({ stale: true, snapshot_id: '2026-12-09' });
    expect(shared.puts()).toBe(0);
  });

  test('a query the guard refuses is not shared', async () => {
    const { shared, env } = setup();
    const result = await share({ ...answer, query: 'select * from candidate_totals' }, env, NOW);
    expect(result).toMatchObject({ error: expect.stringContaining('only read the ask views') });
    expect(shared.puts()).toBe(0);
  });

  test('the POST answers 400 for bad input and 409 for a stale snapshot', async () => {
    const { d1, env } = setup();
    const post = (body: string) => onRequestPost({ request: new Request('https://x/api/share', { method: 'POST', body }), env });
    expect((await post('not json')).status).toBe(400);
    expect((await post(JSON.stringify({ question: 'q' }))).status).toBe(400);
    d1.advance();
    expect((await post(JSON.stringify(answer))).status).toBe(409);
  });
});

describe('reopening a share', () => {
  async function shareThenOpen() {
    const made = setup();
    const result = await share(answer, made.env, NOW);
    const hash = 'hash' in result ? result.hash : '';
    const open = () => onRequestGet({ params: { hash }, env: made.env }).then((r) => r.json());
    return { ...made, hash, open };
  }

  test('on the same snapshot there is nothing to recheck', async () => {
    const { open } = await shareThenOpen();
    expect(await open()).toMatchObject({ recheck: 'same snapshot', shared: { snapshot_id: '2026-12-08' } });
  });

  test("a changed figure is named, with what was added since", async () => {
    const { d1, open } = await shareThenOpen();
    d1.advance();
    expect(await open()).toMatchObject({
      recheck: 'rerun',
      today: { snapshot_id: '2026-12-09' },
      changes: {
        changed: [{ row: { candidate_id: 'A' }, column: 'individual_itemized_cents', was: 100, now: 150 }],
        added: 1,
        removed: 0,
      },
    });
  });

  test("a query that no longer passes the guard reopens frozen, marked can't recheck", async () => {
    const { d1, shared, env, hash } = await shareThenOpen();
    const key = `${hash}.json`;
    const frozen = JSON.parse(shared.files.get(key)!) as Shared;
    shared.files.set(key, JSON.stringify({ ...frozen, query: 'select * from candidate_totals' }));
    d1.advance();
    const reopened = await reopen(JSON.parse(shared.files.get(key)!) as Shared, env);
    expect(reopened).toMatchObject({ recheck: 'cannot', shared: { rows: frozen.rows } });
  });

  test('a malformed or unknown link is not found', async () => {
    const { env } = setup();
    const get = (hash: string) => onRequestGet({ params: { hash }, env }).then((r) => r.status);
    expect(await get('../misses/2026-12-08/x')).toBe(404);
    expect(await get('a'.repeat(64))).toBe(404);
  });
});

describe('changes', () => {
  test('rows match by their text columns and only numbers count as figures', () => {
    const result = changes(
      ['party', 'total'],
      [{ party: 'DEM', total: 5 }, { party: 'REP', total: 7 }],
      [{ party: 'DEM', total: 5 }, { party: 'IND', total: 1 }],
    );
    expect(result).toEqual({ changed: [], added: 1, removed: 1 });
  });
});
