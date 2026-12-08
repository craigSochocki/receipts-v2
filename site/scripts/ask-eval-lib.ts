// The ask box's test set, run against one model (live-layer plan, choice 7). Each question's own
// query and the model's query run on the same D1 snapshot, and the model passes a question when
// its rows hold the expected answer. Nothing here writes: every query goes through the guard.

import { guard, ROW_CAP, type AllowList } from '../functions/api/guard.ts';
import { aiInput, aiStop, aiText, queryFrom, UNANSWERABLE } from '../functions/api/prompt.ts';

export type Row = Record<string, unknown>;

export interface Question {
  id: string;
  question: string;
  query?: string;
  ordered?: boolean;
  unanswerable?: boolean;
}

export interface Rates {
  model: string;
  neurons_per_m_input: number;
  neurons_per_m_output: number;
}

export interface Usage {
  prompt_tokens?: number;
  completion_tokens?: number;
}

export interface Deps {
  // Runs one read on D1 and returns its rows; throws when D1 refuses it.
  read(sql: string): Promise<Row[]>;
  // Runs the model once; throws with the provider's message when it refuses.
  run(model: string, input: object): Promise<{ output: unknown; usage?: Usage }>;
}

export type Verdict =
  | 'pass'
  | 'wrong rows'
  | 'refused by the guard'
  | "didn't run"
  | 'said unanswerable'
  | 'empty reply'
  | 'answered the unanswerable'
  | 'model error'
  | 'skipped';

export interface Result {
  id: string;
  verdict: Verdict;
  query?: string;
  detail?: string;
  neurons?: number;
}

// Values compare as the browser would show them: numbers by value, everything else as text.
function norm(value: unknown): string {
  if (value === null || value === undefined) return 'null';
  if (typeof value === 'boolean') return value ? '1' : '0';
  if (typeof value === 'number' || typeof value === 'bigint') return `n:${Number(value)}`;
  return `s:${String(value)}`;
}

function column(rows: Row[], name: string): string[] {
  return rows.map((row) => norm(row[name]));
}

function sameList(a: string[], b: string[], ordered: boolean): boolean {
  if (a.length !== b.length) return false;
  const [x, y] = ordered ? [a, b] : [[...a].sort(), [...b].sort()];
  return x.every((value, index) => value === y[index]);
}

// The model passes when it returns the same number of rows and every expected column appears among
// its columns, under any name, with the rows paired the same way. Extra columns, such as the
// display_name the prompt asks for, don't count against it. With ordered, the order must match too.
export function holdsAnswer(expected: Row[], got: Row[], ordered: boolean): boolean {
  if (expected.length !== got.length) return false;
  if (expected.length === 0) return true;
  const wanted = Object.keys(expected[0]);
  const offered = Object.keys(got[0] ?? {});
  const candidates = wanted.map((name) =>
    offered.filter((other) => sameList(column(expected, name), column(got, other), ordered)),
  );

  const tuples = (rows: Row[], names: string[]) => rows.map((row) => names.map((name) => norm(row[name])).join('\u0000'));
  const pick = (index: number, chosen: string[]): boolean => {
    if (index === wanted.length) return sameList(tuples(expected, wanted), tuples(got, chosen), ordered);
    return candidates[index].some((name) => !chosen.includes(name) && pick(index + 1, [...chosen, name]));
  };
  return pick(0, []);
}

export function neurons(usage: Usage | undefined, rates: Rates | undefined): number | undefined {
  if (!usage || !rates || usage.prompt_tokens === undefined || usage.completion_tokens === undefined) return undefined;
  return (usage.prompt_tokens * rates.neurons_per_m_input + usage.completion_tokens * rates.neurons_per_m_output) / 1e6;
}

async function guardedRead(deps: Deps, views: AllowList, sql: string): Promise<{ rows: Row[] } | { verdict: Verdict; detail: string }> {
  const checked = guard(sql, views, ROW_CAP + 1);
  if (!checked.ok) return { verdict: 'refused by the guard', detail: checked.reason };
  try {
    return { rows: await deps.read(checked.sql) };
  } catch (error) {
    return { verdict: "didn't run", detail: String(error) };
  }
}

// The expected rows depend only on the question, so they are read once and shared by every model.
export async function expectedRows(questions: Question[], views: AllowList, deps: Deps): Promise<Map<string, Row[] | string>> {
  const expected = new Map<string, Row[] | string>();
  for (const question of questions) {
    if (question.unanswerable || question.query === undefined) continue;
    const ran = await guardedRead(deps, views, question.query);
    expected.set(question.id, 'rows' in ran ? ran.rows : `${ran.verdict}: ${ran.detail}`);
  }
  return expected;
}

export async function evaluate(
  model: string,
  questions: Question[],
  expected: Map<string, Row[] | string>,
  views: AllowList & Readonly<Record<string, { readonly about?: string }>>,
  deps: Deps,
  rates?: Rates,
): Promise<Result[]> {
  const results: Result[] = [];
  for (const question of questions) {
    const want = expected.get(question.id);
    if (!question.unanswerable && (typeof want === 'string' || want === undefined || want.length === 0)) {
      // An empty answer is what a table that isn't loaded yet returns; passing on it would prove nothing.
      results.push({ id: question.id, verdict: 'skipped', detail: typeof want === 'string' ? want : 'no expected rows yet' });
      continue;
    }

    let reply;
    try {
      reply = await deps.run(model, aiInput(question.question, views, model));
    } catch (error) {
      results.push({ id: question.id, verdict: 'model error', detail: String(error) });
      continue;
    }
    const spent = neurons(reply.usage, rates);
    const query = queryFrom(aiText(reply.output));
    if (query === '') {
      // The site shows an empty reply as "can't answer", so it never counts as declining well.
      results.push({ id: question.id, verdict: 'empty reply', detail: `stopped: ${aiStop(reply.output) ?? 'unknown'}`, neurons: spent });
      continue;
    }
    const declined = query.toUpperCase().startsWith(UNANSWERABLE);

    if (question.unanswerable) {
      results.push({ id: question.id, verdict: declined ? 'pass' : 'answered the unanswerable', query, neurons: spent });
      continue;
    }
    if (declined) {
      results.push({ id: question.id, verdict: 'said unanswerable', neurons: spent });
      continue;
    }
    const ran = await guardedRead(deps, views, query);
    if (!('rows' in ran)) {
      results.push({ id: question.id, verdict: ran.verdict, query, detail: ran.detail, neurons: spent });
      continue;
    }
    const verdict = holdsAnswer(want as Row[], ran.rows, question.ordered === true) ? 'pass' : 'wrong rows';
    results.push({ id: question.id, verdict, query, neurons: spent, ...(verdict === 'pass' ? {} : { detail: `${ran.rows.length} rows` }) });
  }
  return results;
}

export interface Summary {
  model: string;
  passed: number;
  counted: number;
  skipped: number;
  unanswerablePassed: number;
  unanswerableCounted: number;
  neuronsPerQuestion?: number;
  questionsPerDay?: number;
}

const FREE_NEURONS_PER_DAY = 10_000;

export function summarize(model: string, questions: Question[], results: Result[]): Summary {
  const byId = new Map(questions.map((question) => [question.id, question]));
  const counted = results.filter((result) => result.verdict !== 'skipped');
  const unanswerable = counted.filter((result) => byId.get(result.id)?.unanswerable);
  const spent = counted.map((result) => result.neurons).filter((value): value is number => value !== undefined);
  const perQuestion = spent.length === counted.length && spent.length > 0 ? spent.reduce((a, b) => a + b, 0) / spent.length : undefined;
  return {
    model,
    passed: counted.filter((result) => result.verdict === 'pass').length,
    counted: counted.length,
    skipped: results.length - counted.length,
    unanswerablePassed: unanswerable.filter((result) => result.verdict === 'pass').length,
    unanswerableCounted: unanswerable.length,
    neuronsPerQuestion: perQuestion,
    questionsPerDay: perQuestion ? Math.floor(FREE_NEURONS_PER_DAY / perQuestion) : undefined,
  };
}

export function table(summaries: Summary[]): string {
  const lines = [
    '| Model | Passed | Unanswerable caught | Skipped | Neurons per question | Questions a day on the free plan |',
    '| --- | --- | --- | --- | --- | --- |',
  ];
  for (const s of summaries) {
    const cost = s.neuronsPerQuestion === undefined ? 'not reported' : s.neuronsPerQuestion.toFixed(1);
    const perDay = s.questionsPerDay === undefined ? 'not reported' : String(s.questionsPerDay);
    lines.push(
      `| ${s.model} | ${s.passed} of ${s.counted} | ${s.unanswerablePassed} of ${s.unanswerableCounted} | ${s.skipped} | ${cost} | ${perDay} |`,
    );
  }
  return lines.join('\n');
}
