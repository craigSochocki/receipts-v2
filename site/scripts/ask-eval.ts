// Runs the ask box's public test set against Workers AI models and D1, read-only, and prints the
// table Craig picks the model from (live-layer plan, Task 7). Run from site/:
//
//   CLOUDFLARE_ACCOUNT_ID=... CLOUDFLARE_API_TOKEN=... D1_DATABASE_ID=... node scripts/ask-eval.ts [model ...]
//
// The token needs Workers AI Read and D1 Read. With no models named, every model in
// ask-eval/models.json runs, cheapest first. Each question costs Neurons from the account's
// free 10,000 a day; on the free plan a run past the allowance fails rather than charging.

import { appendFileSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import {
  evaluate,
  expectedRows,
  summarize,
  table,
  type Deps,
  type Question,
  type Rates,
  type Result,
  type Row,
  type Summary,
} from './ask-eval-lib.ts';

const read = (path: string) => JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'));
const views = read('../functions/api/views.json');
const questions: Question[] = read('../ask-eval/questions.json').questions;
const catalog: Rates[] = read('../ask-eval/models.json').models;

function need(name: string): string {
  const value = process.env[name];
  if (!value) throw new Error(`Set ${name}.`);
  return value;
}

const account = need('CLOUDFLARE_ACCOUNT_ID');
const token = need('CLOUDFLARE_API_TOKEN');
const database = need('D1_DATABASE_ID');
const api = `https://api.cloudflare.com/client/v4/accounts/${account}`;

async function call(path: string, body: object): Promise<any> {
  const response = await fetch(`${api}${path}`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const reply = (await response.json().catch(() => ({}))) as { success?: boolean; result?: unknown; errors?: unknown };
  if (!response.ok || reply.success === false) {
    throw new Error(`${response.status} ${JSON.stringify(reply.errors ?? reply)}`);
  }
  return reply.result;
}

const deps: Deps = {
  async read(sql) {
    const result = await call(`/d1/database/${database}/query`, { sql });
    return (result?.[0]?.results ?? []) as Row[];
  },
  async run(model, input) {
    const result = await call(`/ai/run/${model}`, input);
    return { output: result, usage: result?.usage };
  },
};

const named = process.argv.slice(2).filter((arg: string) => arg.trim() !== '');
const models = (named.length > 0 ? named : catalog.map((entry) => entry.model)).sort((a: string, b: string) => {
  const cost = (model: string) => catalog.find((entry) => entry.model === model)?.neurons_per_m_input ?? Infinity;
  return cost(a) - cost(b);
});

const expected = await expectedRows(questions, views, deps);
const snapshot = (await deps.read('SELECT l.snapshot_id FROM loads AS l JOIN shown_load AS s ON s.load = l.load'))[0]?.snapshot_id;

const summaries: Summary[] = [];
const all: Record<string, Result[]> = {};
for (const model of models) {
  const results = await evaluate(model, questions, expected, views, deps, catalog.find((entry) => entry.model === model));
  all[model] = results;
  const summary = summarize(model, questions, results);
  summaries.push(summary);
  console.log(`${model}: ${summary.passed} of ${summary.counted}`);
  for (const result of results.filter((r) => r.verdict !== 'pass' && r.verdict !== 'skipped')) {
    console.log(`  ${result.id}: ${result.verdict}${result.detail ? ` (${result.detail})` : ''}`);
  }
}

const report = `Ask box test set on snapshot ${snapshot ?? 'unknown'}, ${questions.length} questions.\n\n${table(summaries)}\n`;
console.log(`\n${report}`);
mkdirSync('ask-eval', { recursive: true });
writeFileSync('ask-eval/results.json', JSON.stringify({ snapshot, summaries, results: all }, null, 2));
if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, report);
