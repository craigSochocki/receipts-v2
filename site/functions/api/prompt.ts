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

Rules:
- Money columns end in _cents and hold whole cents. Return them as they are.
- When the rows are about members or candidates, include candidate_id, and display_name from ask_candidates.
- Give every output column a distinct name.
- Order the rows so the answer to the question comes first.
- Never guess a value the views don't hold. If the views can't answer the question, answer ${UNANSWERABLE} alone.`;
}
