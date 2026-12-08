import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import { describe, expect, test } from 'vitest';
import { ask, MODEL, onRequestPost, queryFrom, type Env } from './ask';
import { aiInput, aiStop, aiText } from './prompt';
import VIEWS from './views.json';

// D1 is played by SQLite with the pipeline's real schema, then made read-only so any write throws.
// The rows are placeholder candidates, not real filings.
const SCHEMA = readFileSync(new URL('../../../pipeline/d1/schema.sql', import.meta.url), 'utf8');

function fakeD1(candidates = 3, loaded = true): Env['RECEIPTS_DB'] {
  const db = new DatabaseSync(':memory:');
  db.exec(SCHEMA);
  if (loaded) {
    db.exec("insert into loads values (1, '2026-12-08'); insert into loaded values ('candidates', 'x', 1, null)");
  }
  const insert = db.prepare(
    "insert into candidates values (?, 'H', ?, ?, 'DEM', 'MI', '09', 1, ?, 1, null)",
  );
  for (let i = 0; i < candidates; i += 1) {
    insert.run(`H0PLACE${String(i).padStart(3, '0')}`, `PLACEHOLDER ${i}`, `Placeholder ${i}`, `hash${i}`);
  }
  db.exec('pragma query_only = on');
  return {
    prepare: (sql) => ({
      all: async () => ({ results: db.prepare(sql).all() as Record<string, unknown>[], meta: { rows_written: 0 } }),
    }),
  };
}

const fakeAI = (reply: string): Env['AI'] => ({ run: async () => ({ response: reply }) });

type Stored = Record<string, string>;

// The shared bucket, which the ask box may write misses to. Its record of puts is the test's evidence.
function fakeShared(stored: Stored = {}): Env['RECEIPTS_SHARED'] {
  return { put: async (key: string, value: string) => { stored[key] = value; } };
}

const env = (reply: string, db = fakeD1(), stored: Stored = {}): Env => ({
  RECEIPTS_DB: db,
  AI: fakeAI(reply),
  RECEIPTS_SHARED: fakeShared(stored),
});

describe('ask', () => {
  test("a fake AI's query runs and the rows come back with the snapshot they came from", async () => {
    const answer = await ask('Who are the candidates?', env('select candidate_id, display_name from ask_candidates order by candidate_id'));
    expect(answer).toEqual({
      snapshot_id: '2026-12-08',
      query: 'select candidate_id, display_name from ask_candidates order by candidate_id',
      columns: ['candidate_id', 'display_name'],
      rows: [
        { candidate_id: 'H0PLACE000', display_name: 'Placeholder 0' },
        { candidate_id: 'H0PLACE001', display_name: 'Placeholder 1' },
        { candidate_id: 'H0PLACE002', display_name: 'Placeholder 2' },
      ],
      truncated: false,
    });
  });

  test("a refused query gives the guard's reason, and D1 never sees it", async () => {
    const answer = await ask('Drop it', env('select * from candidates'));
    expect(answer).toMatchObject({ unanswerable: true, reason: expect.stringContaining('only read the ask views') });
  });

  test('UNANSWERABLE becomes the "can\'t answer from the filings yet" state', async () => {
    expect(await ask('What is their favorite color?', env('UNANSWERABLE'))).toEqual({
      unanswerable: true,
      snapshot_id: '2026-12-08',
      reason: "The filings we hold can't answer that yet.",
    });
  });

  test('more than 500 rows are cut at 500 and marked', async () => {
    const answer = await ask('Everyone', env('select candidate_id from ask_candidates', fakeD1(600)));
    expect(answer).toMatchObject({ truncated: true });
    expect('rows' in answer && answer.rows.length).toBe(500);
  });

  test('a query the views reject at run time is unanswerable, not an error page', async () => {
    const answer = await ask('Bad column', env('select favorite_color from ask_candidates'));
    expect(answer).toMatchObject({ unanswerable: true, reason: "The query didn't run on the records." });
  });

  test('a query that somehow wrote is shown as nothing', async () => {
    const db: Env['RECEIPTS_DB'] = { prepare: (sql) => ({ all: async () => ({ results: sql.includes('loads') ? [{ snapshot_id: 'x' }] : [{ a: 1 }], meta: { rows_written: 1 } }) }) };
    expect(await ask('q', env('select candidate_id from ask_candidates', db))).toMatchObject({ unanswerable: true, reason: 'The query was not a plain read.' });
  });

  test('before D1 holds a whole snapshot the box is busy', async () => {
    expect(await ask('q', env('select 1', fakeD1(0, false)))).toEqual({ busy: true });
  });

  test('a reply that thought until it ran out of tokens is unanswerable, with nothing to run', async () => {
    const thinking: Env = {
      ...env(''),
      AI: { run: async () => ({ choices: [{ message: { content: null, reasoning_content: 'Let me think' }, finish_reason: 'length' }] }) },
    };
    expect(await ask('Who raised the most?', thinking)).toMatchObject({ unanswerable: true });
  });

  test('the model that answers is asked not to think first, and others get no extra setting', () => {
    expect(aiInput('q', VIEWS, MODEL)).toMatchObject({ chat_template_kwargs: { enable_thinking: false } });
    expect(aiInput('q', VIEWS, '@cf/meta/llama-4-scout-17b-16e-instruct')).not.toHaveProperty('chat_template_kwargs');
  });

  test('both reply shapes give their text, and the stop reason comes from the chat shape', () => {
    const chat = { choices: [{ message: { content: 'select 1' }, finish_reason: 'stop' }] };
    expect(aiText(chat)).toBe('select 1');
    expect(aiText({ response: 'select 2' })).toBe('select 2');
    expect(aiStop(chat)).toBe('stop');
    expect(aiStop({ response: 'select 2' })).toBeUndefined();
  });

  test('a code fence around the query is dropped', () => {
    expect(queryFrom('```sql\nselect 1\n```')).toBe('select 1');
    expect(queryFrom(' select 1 ')).toBe('select 1');
  });
});

describe('POST /api/ask', () => {
  const post = async (body: string, e: Env) => {
    const waiting: Promise<unknown>[] = [];
    const request = new Request('https://x/api/ask', { method: 'POST', body, headers: { 'CF-Connecting-IP': '203.0.113.9' } });
    const response = await onRequestPost({ request, env: e, waitUntil: (promise) => waiting.push(promise) });
    await Promise.all(waiting);
    return response;
  };
  const question = (text: string) => JSON.stringify({ question: text });

  test('a question the views cannot answer is kept as exactly four keys, dated with no time', async () => {
    const stored: Stored = {};
    await post(question('What is their favorite color?'), env('UNANSWERABLE', fakeD1(), stored));
    const [[key, body]] = Object.entries(stored);
    const today = new Date().toISOString().slice(0, 10);
    expect(key).toMatch(new RegExp(`^misses/${today}/[0-9a-f-]{36}\\.json$`));
    expect(JSON.parse(body)).toEqual({
      question: 'What is their favorite color?',
      reason: "The filings we hold can't answer that yet.",
      snapshot_id: '2026-12-08',
      asked_on: today,
    });
    expect(body).not.toContain('203.0.113.9');
  });

  test('an answered or refused question keeps nothing', async () => {
    const stored: Stored = {};
    await post(question('Who?'), env('select candidate_id from ask_candidates', fakeD1(), stored));
    await post(question('Drop it'), env('select * from candidates', fakeD1(), stored));
    await post(question('Bad column'), env('select favorite_color from ask_candidates', fakeD1(), stored));
    expect(stored).toEqual({});
  });

  test('a missing or overlong question is refused with 400', async () => {
    expect((await post('{}', env('select 1'))).status).toBe(400);
    expect((await post('not json', env('select 1'))).status).toBe(400);
    expect((await post(JSON.stringify({ question: 'x'.repeat(301) }), env('select 1'))).status).toBe(400);
  });

  test('a Workers AI refusal says busy, so the box can show sample questions', async () => {
    const failing: Env = { ...env(''), AI: { run: async () => { throw new Error('3036: daily limit'); } } };
    const response = await post(question('Who?'), failing);
    expect(await response.json()).toEqual({ busy: true });
  });
});
