// Reading D1 for the ask box and for shares: which snapshot the views show, and one guarded
// query run on them. Nothing here writes.

import { guard, ROW_CAP } from './guard';
import VIEWS from './views.json';

export type Row = Record<string, unknown>;

export interface RecordsDB {
  prepare(sql: string): { all(): Promise<{ results: Row[]; meta?: { rows_written?: number } }> };
}

export type Ran =
  | { ok: true; columns: string[]; rows: Row[]; truncated: boolean }
  | { ok: false; reason: string };

const SHOWN_SNAPSHOT = 'SELECT l.snapshot_id FROM loads AS l JOIN shown_load AS s ON s.load = l.load';

export async function shownSnapshot(db: RecordsDB): Promise<string | null> {
  const { results } = await db.prepare(SHOWN_SNAPSHOT).all();
  const id = results[0]?.snapshot_id;
  return typeof id === 'string' ? id : null;
}

export async function runQuery(db: RecordsDB, query: string): Promise<Ran> {
  const checked = guard(query, VIEWS, ROW_CAP + 1);
  if (!checked.ok) return checked;

  let ran;
  try {
    ran = await db.prepare(checked.sql).all();
  } catch {
    return { ok: false, reason: "The query didn't run on the records." };
  }
  if ((ran.meta?.rows_written ?? 0) > 0) {
    // The guard should make this impossible; if it ever happens, show nothing and say so.
    console.error('An ask query wrote to D1', query);
    return { ok: false, reason: 'The query was not a plain read.' };
  }
  const rows = ran.results.slice(0, ROW_CAP);
  return { ok: true, columns: Object.keys(rows[0] ?? {}), rows, truncated: ran.results.length > ROW_CAP };
}
