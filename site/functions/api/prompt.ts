// The ask box's instructions to the AI. The view descriptions come from views.json, which the
// pipeline writes from the published classes, so the AI reads the same words the code defines.

import type { AllowList } from './guard';

export const UNANSWERABLE = 'UNANSWERABLE';

type Described = AllowList & Readonly<Record<string, { readonly about?: string }>>;

export function systemPrompt(views: Described): string {
  const described = Object.entries(views)
    .map(([name, view]) => `${name}(${view.columns.join(', ')})\n${view.about ?? ''}`)
    .join('\n\n');
  return `You turn a visitor's question about US congressional campaign money into one SQLite query.

Answer with the query alone: one SELECT (or WITH ... SELECT), no comments, no explanation, no code fences.
Read only these views. Each line names a view and its columns, then says what its rows hold.

${described}

Facts the views don't say:
- "This cycle" is the 2025-2026 election cycle. ask_candidate_totals, ask_candidate_bloc_money, ask_contributions and ask_employer_gifts hold this cycle only; in ask_outside_spending it is cycle 2026. ask_member_marks reads each member's term (mark_kind current) or every cycle on file (mark_kind career).
- ask_seats holds two Congresses: the 119th, sitting now, and the 120th, elected in 2026. "The new Congress" is the 120th.
- ask_contributions holds gifts from committees and refunds to them, never single gifts from individuals, so a question about one person's gifts or an individual donor can't be answered. ask_employer_gifts sums individuals' gifts by the employer they filed.
- The blocs in ask_candidate_bloc_money are corporate_pac and aipac.
- Votes, bills, polls, stances and promises aren't in these views yet.

Rules:
- Money columns end in _cents and hold whole cents. Return them as they are.
- When the rows are about members or candidates, include candidate_id, and display_name from ask_candidates.
- Give every output column a distinct name.
- Order the rows so the answer to the question comes first.
- Never guess a value the views don't hold. If the views can't answer the question, answer ${UNANSWERABLE} alone.`;
}

// What the Function sends the model, shared with the eval so the test set measures the same call.
// Many Workers AI models stop at 256 tokens unless told otherwise, which cuts a query short.
export const MAX_TOKENS = 1024;

export function aiInput(question: string, views: Described) {
  return {
    messages: [
      { role: 'system', content: systemPrompt(views) },
      { role: 'user', content: question },
    ],
    max_tokens: MAX_TOKENS,
  };
}

export function aiText(output: unknown): string {
  const reply = output as { response?: unknown; choices?: { message?: { content?: unknown } }[] };
  const text = reply.response ?? reply.choices?.[0]?.message?.content;
  return typeof text === 'string' ? text : '';
}

// Models sometimes wrap the query in a code fence even when told not to.
export function queryFrom(text: string): string {
  const fenced = /```(?:sql)?\s*([\s\S]*?)```/i.exec(text);
  return (fenced?.[1] ?? text).trim();
}
