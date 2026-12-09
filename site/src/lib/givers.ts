// A member's evidence, grouped by giver (Craig, Dec 9: "by giver, then by gift"). Gift rows come from the filing pages;
// a giver is one committee by its ID, or one person by name and city, the same rule as the top ten in member.json.
// What was kept nets refunds and leaves memo rows out. Pure.

import { source } from './app-member';
import { money, number } from './format';
import { blocName, escapeHtml, shortDate } from './member-receipt';
import type { LedgerRow } from './screens.generated';

export const GIVERS_SHOWN = 25;

export interface Giver {
  key: string;
  name: string;
  where: string; // "Committee" or "Person, CITY"
  kept_cents: number;
  blocs: string[];
  gifts: LedgerRow[]; // counted gifts, newest first
}

export interface Givers {
  list: Giver[]; // most kept first
  memos: LedgerRow[]; // shown as filed, never counted
}

function keyOf(row: LedgerRow): string {
  return row.donor_committee_id ?? `${(row.contributor_name ?? '').toLowerCase()}|${row.city ?? ''}`;
}

const byDateDesc = (a: LedgerRow, b: LedgerRow): number =>
  (b.contribution_date ?? '').localeCompare(a.contribution_date ?? '') || a.source_id.localeCompare(b.source_id);

export function groupGivers(rows: LedgerRow[]): Givers {
  const memos = rows.filter((row) => row.is_memo).sort(byDateDesc);
  const byKey = new Map<string, Giver>();
  for (const row of rows.filter((r) => !r.is_memo)) {
    const key = keyOf(row);
    const giver = byKey.get(key) ?? {
      key,
      name: row.contributor_name ?? row.donor_committee_id ?? 'Name not filed',
      where: row.donor_committee_id !== null ? 'Committee' : row.city === null ? 'Person' : `Person, ${row.city}`,
      kept_cents: 0, blocs: [], gifts: [],
    };
    giver.kept_cents += row.amount_cents;
    giver.gifts.push(row);
    giver.blocs = [...new Set([...giver.blocs, ...row.blocs])].sort();
    byKey.set(key, giver);
  }
  const list = [...byKey.values()].map((g) => ({ ...g, gifts: g.gifts.sort(byDateDesc) }))
    .sort((a, b) => b.kept_cents - a.kept_cents || a.name.localeCompare(b.name) || a.key.localeCompare(b.key));
  return { list, memos };
}

function giftLine(row: LedgerRow): string {
  const detail = [row.employer].filter((part): part is string => part !== null).join(' · ');
  return `<div class="lr${row.is_memo ? ' memo' : ''}"><div class="ln"><span>${escapeHtml(shortDate(row.contribution_date))}</span>` +
    `<span>${escapeHtml(money(row.amount_cents))}</span></div>` +
    (detail === '' ? '' : `<div class="xs mut">${escapeHtml(detail)}</div>`) +
    `${source(row)}<div class="xs mut">Filing ${escapeHtml(row.file_number)}</div></div>`;
}

function giverRow(giver: Giver): string {
  const n = giver.gifts.length;
  const flags = giver.blocs.map(blocName).join(', ');
  return `<details class="giver${giver.blocs.length > 0 ? ' paid' : ''}" data-key="${escapeHtml(giver.key)}"><summary><div class="ln"><span>${escapeHtml(giver.name)}</span>` +
    `<span>${escapeHtml(money(giver.kept_cents))}</span></div>` +
    `<div class="xs mut">${escapeHtml(giver.where)} · ${n} ${n === 1 ? 'gift' : 'gifts'}${flags === '' ? '' : ` · ${escapeHtml(flags)}`}</div></summary>` +
    `<div class="ledger">${giver.gifts.map(giftLine).join('')}</div></details>`;
}

export function renderGivers(givers: Givers, shown: number): string {
  if (givers.list.length === 0 && givers.memos.length === 0) return '<p class="sm mut">No filed gifts yet.</p>';
  const more = givers.list.length > shown
    ? `<button type="button" class="lnk" id="givers-more">Show ${Math.min(GIVERS_SHOWN, givers.list.length - shown)} more of ${number(givers.list.length)}</button>`
    : '';
  const memos = givers.memos.length === 0 ? '' :
    `<details class="giver"><summary><div class="ln"><span>Not counted: memo rows</span><span>${givers.memos.length}</span></div>` +
    '<div class="xs mut">Shown as filed. FEC marks these as already included elsewhere, so they are left out of every total.</div></summary>' +
    `<div class="ledger">${givers.memos.map(giftLine).join('')}</div></details>`;
  return `<p class="xs mut">${number(givers.list.length)} givers, most kept first. Refunds are netted. Tap one for its gifts.</p>` +
    `<div class="ledger">${givers.list.slice(0, shown).map(giverRow).join('')}</div>${more}${memos}`;
}

export const BLOC_GIVERS_SHOWN = 10;

// One bloc of one member, opened in the sheet: the givers whose gifts were matched to it, most kept first.
export function blocGiversSheet(rows: LedgerRow[], bloc: string): { title: string; html: string } {
  const list = groupGivers(rows.filter((row) => row.blocs.includes(bloc))).list;
  const title = blocName(bloc);
  if (list.length === 0) return { title, html: '<p class="sm mut">No gifts in these filings were matched to it.</p>' };
  const lines = list.slice(0, BLOC_GIVERS_SHOWN).map((giver) => {
    const n = giver.gifts.length;
    return `<div class="lr paid"><div class="ln"><span>${escapeHtml(giver.name)}</span><span>${escapeHtml(money(giver.kept_cents))}</span></div>` +
      `<div class="xs mut">${escapeHtml(giver.where)} · ${n} ${n === 1 ? 'gift' : 'gifts'}</div></div>`;
  });
  const more = list.length > BLOC_GIVERS_SHOWN ? `<p class="xs mut">Top ${BLOC_GIVERS_SHOWN} of ${list.length}. Every gift is in the evidence below.</p>` : '';
  return { title, html: `<p class="sm">Who gave, most first.</p><div class="ledger">${lines.join('')}</div>${more}` };
}
