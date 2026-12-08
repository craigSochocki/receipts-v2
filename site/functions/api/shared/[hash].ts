// GET /api/shared/<hash>: the frozen answer as it was shared, and the same query rerun on the
// snapshot the views show today, with what moved (ARCHITECTURE.md, Versioning).

import { changes, type Changes } from '../changes';
import { runQuery, shownSnapshot } from '../records';
import { sharedKey, type Env, type Shared } from '../share';

export type Reopened =
  | { shared: Shared; recheck: 'same snapshot' }
  | { shared: Shared; recheck: 'rerun'; today: { snapshot_id: string; rows: Shared['rows'] }; changes: Changes }
  | { shared: Shared; recheck: 'cannot'; reason: string };

export async function reopen(shared: Shared, env: Env): Promise<Reopened> {
  const today = await shownSnapshot(env.RECEIPTS_DB);
  if (today === null) return { shared, recheck: 'cannot', reason: "Today's records aren't loaded yet." };
  if (today === shared.snapshot_id) return { shared, recheck: 'same snapshot' };

  const ran = await runQuery(env.RECEIPTS_DB, shared.query);
  if (!ran.ok) return { shared, recheck: 'cannot', reason: ran.reason };
  if (ran.rows.length > 0 && ran.columns.join() !== shared.columns.join()) {
    return { shared, recheck: 'cannot', reason: 'The records changed shape, so this query no longer runs the same way.' };
  }
  return {
    shared,
    recheck: 'rerun',
    today: { snapshot_id: today, rows: ran.rows },
    changes: changes(shared.columns, shared.rows, ran.rows),
  };
}

interface Context {
  params: { hash?: string | string[] };
  env: Env;
}

export async function onRequestGet({ params, env }: Context): Promise<Response> {
  const hash = typeof params.hash === 'string' ? params.hash : '';
  if (!/^[0-9a-f]{64}$/.test(hash)) return new Response('Not found', { status: 404 });
  const file = await env.RECEIPTS_SHARED.get(sharedKey(hash));
  if (file === null) return new Response('Not found', { status: 404 });
  const shared = JSON.parse(await file.text()) as Shared;
  return Response.json(await reopen(shared, env), { headers: { 'Cache-Control': 'public, max-age=300' } });
}
