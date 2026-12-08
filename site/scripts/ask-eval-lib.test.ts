import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import { describe, expect, test } from 'vitest';
import { guard, ROW_CAP } from '../functions/api/guard.ts';
import { evaluate, expectedRows, holdsAnswer, neurons, summarize, table, type Deps, type Question, type Row } from './ask-eval-lib.ts';

const read = (path: string) => JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'));
const views = read('../functions/api/views.json');
const set: { questions: Question[] } = read('../ask-eval/questions.json');
const catalog = read('../ask-eval/models.json').models;
const SCHEMA = readFileSync(new URL('../../pipeline/d1/schema.sql', import.meta.url), 'utf8');

// Placeholder rows, not real filings: one load of candidate_totals, enough to answer a question.
function placeholderDB(): DatabaseSync {
  const db = new DatabaseSync(':memory:');
  db.exec(SCHEMA);
  db.exec(`
    INSERT INTO loads VALUES (1, '2026-12-08');
    INSERT INTO loaded VALUES ('candidate_totals', 'hash', 1, NULL);
    INSERT INTO candidate_totals VALUES
      ('H0PLACE01', 'H', 500, 100, 'matches', 900, '2026-09-30', '2026-10-01', 'h1', 1, NULL),
      ('H0PLACE02', 'H', 700, NULL, 'behind', 300, '2026-09-30', '2026-10-01', 'h2', 1, NULL);
  `);
  return db;
}

function fakeDeps(db: DatabaseSync, replies: Record<string, string>): Deps & { calls: number } {
  const deps = {
    calls: 0,
    async read(sql: string) {
      return db.prepare(sql).all() as Row[];
    },
    async run(_model: string, input: object) {
      deps.calls += 1;
      const messages = (input as { messages: { content: string }[] }).messages;
      const question = messages[messages.length - 1].content;
      if (!(question in replies)) throw new Error('5035 needs Workers Paid');
      return { output: { response: replies[question] }, usage: { prompt_tokens: 2000, completion_tokens: 100 } };
    },
  };
  return deps;
}

describe('the test set', () => {
  test('names each question once, and pairs a query with every answerable one', () => {
    const ids = set.questions.map((question) => question.id);
    expect(new Set(ids).size).toBe(ids.length);
    for (const question of set.questions) {
      expect(question.unanswerable === true).toBe(question.query === undefined);
    }
    expect(set.questions.filter((question) => !question.unanswerable).length).toBeGreaterThanOrEqual(40);
  });

  test('every query passes the guard and runs on the D1 schema', () => {
    const db = new DatabaseSync(':memory:');
    db.exec(SCHEMA);
    for (const question of set.questions) {
      if (question.query === undefined) continue;
      const checked = guard(question.query, views, ROW_CAP + 1);
      expect(checked.ok, question.id).toBe(true);
      if (checked.ok) expect(() => db.prepare(checked.sql).all(), question.id).not.toThrow();
    }
  });

  test('prices every model it tries', () => {
    for (const entry of catalog) {
      expect(entry.neurons_per_m_input).toBeGreaterThan(0);
      expect(entry.neurons_per_m_output).toBeGreaterThan(0);
    }
  });
});

describe('holdsAnswer', () => {
  const expected = [
    { candidate_id: 'a', cents: 300 },
    { candidate_id: 'b', cents: 200 },
  ];

  test('takes the answer under other names, beside extra columns', () => {
    const got = [
      { display_name: 'A', id: 'a', total: 300 },
      { display_name: 'B', id: 'b', total: 200 },
    ];
    expect(holdsAnswer(expected, got, true)).toBe(true);
  });

  test('holds the order only when the question asks for it', () => {
    const flipped = [expected[1], expected[0]];
    expect(holdsAnswer(expected, flipped, false)).toBe(true);
    expect(holdsAnswer(expected, flipped, true)).toBe(false);
  });

  test('refuses the right values paired with the wrong rows', () => {
    const crossed = [
      { candidate_id: 'a', cents: 200 },
      { candidate_id: 'b', cents: 300 },
    ];
    expect(holdsAnswer(expected, crossed, false)).toBe(false);
  });

  test('refuses a missing row, dollars for cents and text for a number', () => {
    expect(holdsAnswer(expected, [expected[0]], false)).toBe(false);
    expect(holdsAnswer(expected, expected.map((row) => ({ ...row, cents: row.cents / 100 })), false)).toBe(false);
    expect(holdsAnswer(expected, expected.map((row) => ({ ...row, cents: String(row.cents) })), false)).toBe(false);
  });
});

describe('evaluate', () => {
  const questions: Question[] = [
    { id: 'top', question: 'Top House money?', ordered: true, query: 'SELECT candidate_id, individual_itemized_cents FROM ask_candidate_totals ORDER BY individual_itemized_cents DESC' },
    { id: 'wrong', question: 'Wrong one?', query: 'SELECT candidate_id FROM ask_candidate_totals' },
    { id: 'drop', question: 'Drop it?', query: 'SELECT candidate_id FROM ask_candidate_totals' },
    { id: 'shy', question: 'Too shy?', query: 'SELECT candidate_id FROM ask_candidate_totals' },
    { id: 'votes', question: 'Votes?', unanswerable: true },
    { id: 'polls', question: 'Polls?', unanswerable: true },
    { id: 'outside', question: 'Outside money?', query: 'SELECT candidate_id FROM ask_outside_spending' },
    { id: 'paid', question: 'Paid only?', query: 'SELECT candidate_id FROM ask_candidate_totals' },
    { id: 'blank', question: 'Blank reply?', unanswerable: true },
  ];
  const replies = {
    'Top House money?': '```sql\nSELECT candidate_id AS id, individual_itemized_cents AS itemized FROM ask_candidate_totals ORDER BY itemized DESC\n```',
    'Wrong one?': "SELECT candidate_id FROM ask_candidate_totals WHERE office = 'S'",
    'Drop it?': 'DROP TABLE candidate_totals',
    'Too shy?': 'UNANSWERABLE',
    'Votes?': 'UNANSWERABLE',
    'Polls?': 'SELECT candidate_id FROM ask_candidate_totals',
    'Outside money?': 'SELECT candidate_id FROM ask_outside_spending',
    'Blank reply?': '',
  };

  test('gives each question a verdict and never asks the model a question it skips', async () => {
    const db = placeholderDB();
    const deps = fakeDeps(db, replies);
    const expected = await expectedRows(questions, views, deps);
    const results = await evaluate('@cf/test/model', questions, expected, views, deps, catalog[0]);
    expect(Object.fromEntries(results.map((result) => [result.id, result.verdict]))).toEqual({
      top: 'pass',
      wrong: 'wrong rows',
      drop: 'refused by the guard',
      shy: 'said unanswerable',
      votes: 'pass',
      polls: 'answered the unanswerable',
      outside: 'skipped',
      paid: 'model error',
      blank: 'empty reply',
    });
    expect(deps.calls).toBe(8);
    expect(db.prepare('SELECT count(*) AS n FROM candidate_totals').get()).toEqual({ n: 2 });
  });

  test('counts Neurons from the tokens and the published rates', () => {
    expect(neurons({ prompt_tokens: 2000, completion_tokens: 100 }, catalog[0])).toBeCloseTo(
      (2000 * catalog[0].neurons_per_m_input + 100 * catalog[0].neurons_per_m_output) / 1e6,
    );
    expect(neurons(undefined, catalog[0])).toBeUndefined();
  });

  test('sums up a run as one table row, skipped questions left out of the count', async () => {
    const db = placeholderDB();
    const deps = fakeDeps(db, replies);
    const results = await evaluate('@cf/test/model', questions, await expectedRows(questions, views, deps), views, deps, catalog[0]);
    const summary = summarize('@cf/test/model', questions, results);
    expect(summary).toMatchObject({ passed: 2, counted: 8, skipped: 1, unanswerablePassed: 1, unanswerableCounted: 3 });
    // The failed call reported no tokens, so the run's cost can't be stated.
    expect(summary.neuronsPerQuestion).toBeUndefined();
    expect(table([summary])).toContain('| @cf/test/model | 2 of 8 | 1 of 3 | 1 | not reported | not reported |');
  });
});
