// POST /api/ask with {question}. The AI writes one query, the guard checks it, and D1 runs it
// against the ask_* views. The answer is the rows themselves (choice 9): no AI prose.
// Nothing here writes to D1 or the record bucket.

import { guard, ROW_CAP } from './guard';
import { systemPrompt, UNANSWERABLE } from './prompt';
import VIEWS from './views.json';

// Provisional until the public test set picks one (live-layer plan Task 7).
export const MODEL = '@cf/zai-org/glm-4.7-flash';
const GATEWAY = 'receipts-ask';
const MAX_QUESTION = 300;

type Row = Record<string, unknown>;

export interface Env {
  RECEIPTS_DB: {
    prepare(sql: string): { all(): Promise<{ results: Row[]; meta?: { rows_written?: number } }> };
  };
  AI: {
    run(model: string, input: object, options: object): Promise<unknown>;
  };
}

export type Answer =
  | { snapshot_id: string; query: string; columns: string[]; rows: Row[]; truncated: boolean }
  | { unanswerable: true; snapshot_id: string; reason: string; query?: string }
  | { busy: true };

interface Context {
  request: Request;
  env: Env;
}

const SHOWN_SNAPSHOT = 'SELECT l.snapshot_id FROM loads AS l JOIN shown_load AS s ON s.load = l.load';

function aiText(output: unknown): string {
  const reply = output as { response?: unknown; choices?: { message?: { content?: unknown } }[] };
  const text = reply.response ?? reply.choices?.[0]?.message?.content;
  return typeof text === 'string' ? text : '';
}

// Models sometimes wrap the query in a code fence even when told not to.
export function queryFrom(text: string): string {
  const fenced = /```(?:sql)?\s*([\s\S]*?)```/i.exec(text);
  return (fenced?.[1] ?? text).trim();
}

async function shownSnapshot(env: Env): Promise<string | null> {
  const { results } = await env.RECEIPTS_DB.prepare(SHOWN_SNAPSHOT).all();
  const id = results[0]?.snapshot_id;
  return typeof id === 'string' ? id : null;
}

export async function ask(question: string, env: Env): Promise<Answer> {
  const snapshot_id = await shownSnapshot(env);
  if (snapshot_id === null) return { busy: true };

  const output = await env.AI.run(
    MODEL,
    {
      messages: [
        { role: 'system', content: systemPrompt(VIEWS) },
        { role: 'user', content: question },
      ],
    },
    { gateway: { id: GATEWAY }, rejectIfBusy: true },
  );
  const query = queryFrom(aiText(output));
  if (query === '' || query.toUpperCase().startsWith(UNANSWERABLE)) {
    return { unanswerable: true, snapshot_id, reason: "The filings we hold can't answer that yet." };
  }

  const checked = guard(query, VIEWS, ROW_CAP + 1);
  if (!checked.ok) return { unanswerable: true, snapshot_id, reason: checked.reason, query };

  let ran;
  try {
    ran = await env.RECEIPTS_DB.prepare(checked.sql).all();
  } catch {
    return { unanswerable: true, snapshot_id, reason: "The query didn't run on the records.", query };
  }
  if ((ran.meta?.rows_written ?? 0) > 0) {
    // The guard should make this impossible; if it ever happens, show nothing and say so.
    console.error('An ask query wrote to D1', query);
    return { unanswerable: true, snapshot_id, reason: 'The query was not a plain read.', query };
  }
  const rows = ran.results.slice(0, ROW_CAP);
  return {
    snapshot_id,
    query,
    columns: Object.keys(rows[0] ?? {}),
    rows,
    truncated: ran.results.length > ROW_CAP,
  };
}

function json(body: unknown, status = 200): Response {
  return Response.json(body, { status, headers: { 'Cache-Control': 'no-store' } });
}

export async function onRequestPost({ request, env }: Context): Promise<Response> {
  let question: unknown;
  try {
    ({ question } = (await request.json()) as { question?: unknown });
  } catch {
    return json({ error: 'Send JSON with a question.' }, 400);
  }
  if (typeof question !== 'string' || question.trim() === '' || question.length > MAX_QUESTION) {
    return json({ error: `Ask a question of up to ${MAX_QUESTION} characters.` }, 400);
  }
  try {
    return json(await ask(question.trim(), env));
  } catch (error) {
    // A Workers AI refusal, a gateway limit or D1's daily limit: the box shows sample questions.
    console.error('ask failed', error);
    return json({ busy: true });
  }
}
