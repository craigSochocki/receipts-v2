// HTML for the member receipt proof page, built from a member screen file and its ledger pages.
// Pure string builders so the tests can read the markup without a browser.

import type { Change } from './data';
import { filingLink } from './filing-link';
import { money } from './format';
import type { BlocLine, Figure, LedgerPage, LedgerPageRef, LedgerRow, MemberScreen } from './screens.generated';

const DASH = '—';

const BLOC_NAMES: Record<string, string> = {
  aipac: 'AIPAC',
  udp: 'United Democracy Project',
  corporate_pac: 'Corporate PACs',
};

const MARKS: Record<string, string> = {
  behind: "Behind FEC's summary",
  filings_disagree: "Filings disagree with FEC's summary",
  summary_missing: 'No FEC summary yet',
};

export function escapeHtml(text: string): string {
  return text.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
}

export function shortDate(iso: string | null): string {
  if (iso === null) return DASH;
  const [year, month, day] = iso.split('-');
  return `${month}/${day}/${year}`;
}

function amount(cents: number | null): string {
  return cents === null ? DASH : money(cents);
}

export function blocName(bloc: string): string {
  return BLOC_NAMES[bloc] ?? bloc;
}

function districtName(district: string | null): string {
  if (district === null) return 'district not filed';
  return district === '00' ? 'at large' : `district ${Number(district)}`;
}

// An FEC candidate ID starts with the office it was filed for: H House, S Senate.
function isSenator(screen: MemberScreen): boolean {
  return screen.candidate_id.startsWith('S');
}

function seat(screen: MemberScreen): string {
  const party = screen.party ?? 'Party not filed';
  const incumbent = screen.is_incumbent ? ' · incumbent' : '';
  const where = isSenator(screen) ? 'Senate' : districtName(screen.district);
  return `${party} · ${screen.state} ${where}${incumbent}`;
}

function row(label: string, value: string): string {
  return `<div class="receipt-row"><span>${escapeHtml(label)}</span><span>${escapeHtml(value)}</span></div>`;
}

function figureRows(figures: Figure[]): string {
  return figures
    .filter((figure) => !figure.key.startsWith('bloc:'))
    .map((figure) => row(figure.label, amount(figure.value)))
    .join('');
}

function blocRows(blocs: BlocLine[]): string {
  if (blocs.length === 0) return '';
  const lines = blocs.map(
    (line) =>
      `${row(`${blocName(line.bloc)} (${line.contribution_count})`, money(line.amount_cents))}` +
      `<p class="bloc-rule">Rule: ${escapeHtml(line.rule)}</p>`,
  );
  return `<div class="receipt-rule"></div><p class="receipt-head">Matched to blocs</p>${lines.join('')}`;
}

function mark(screen: MemberScreen): string {
  const text = MARKS[screen.summary_status];
  if (text === undefined) return '';
  const asOf = screen.summary_as_of ? ` (summary thru ${shortDate(screen.summary_as_of)})` : '';
  return `<p class="receipt-mark">${escapeHtml(text + asOf)}</p>`;
}

function changesBox(changes: Change[], pinned: string | null): string {
  if (pinned === null || changes.length === 0) return '';
  const lines = changes.map((change) => row(change.label, `${amount(change.was)} → ${amount(change.now)}`));
  return `<div class="receipt-changes"><p class="receipt-head">Figures changed since ${escapeHtml(pinned)}</p>${lines.join('')}</div>`;
}

export function hasNoMoney(screen: MemberScreen): boolean {
  return screen.figures.every((figure) => figure.value === null) && screen.ledger_pages.length === 0;
}

function ledgerButtons(refs: LedgerPageRef[]): string {
  if (refs.length === 0) return '';
  const buttons = refs.map(
    (ref) =>
      `<li><button type="button" class="ledger-open" data-path="${escapeHtml(ref.path)}">` +
      `${escapeHtml(ref.committee_id)} filing ${escapeHtml(ref.file_number)}, page ${ref.page} (${ref.rows} rows)</button>` +
      `<div class="ledger-slot" data-path="${escapeHtml(ref.path)}"></div></li>`,
  );
  return `<div class="receipt-rule"></div><p class="receipt-head">Evidence ledger</p><ul class="ledger-list">${buttons.join('')}</ul>`;
}

export interface ReceiptOptions {
  changes?: Change[];
  pinned?: string | null;
}

export function renderMemberReceipt(screen: MemberScreen, options: ReceiptOptions = {}): string {
  const empty = hasNoMoney(screen)
    ? '<p class="receipt-stamp receipt-stamp-empty">NO RECEIPTS YET</p>'
    : '';
  return [
    `<h1 class="receipt-name">${escapeHtml(screen.display_name ?? 'Name not filed')}</h1>`,
    `<p class="receipt-seat">${escapeHtml(seat(screen))}</p>`,
    '<div class="receipt-rule"></div>',
    changesBox(options.changes ?? [], options.pinned ?? null),
    empty,
    figureRows(screen.figures),
    mark(screen),
    blocRows(screen.blocs),
    ledgerButtons(screen.ledger_pages),
    '<div class="receipt-rule"></div>',
    row('Filed thru', shortDate(screen.filed_thru)),
    row('FEC summary thru', shortDate(screen.summary_as_of)),
  ].join('');
}

function imageCell(imageNumber: string | null): string {
  if (imageNumber === null) return DASH;
  const link = filingLink(imageNumber);
  return link === null
    ? escapeHtml(imageNumber)
    : `<a href="${escapeHtml(link)}" rel="noopener">filing ${escapeHtml(imageNumber)}</a>`;
}

function ledgerRow(item: LedgerRow): string {
  const who = item.contributor_name ?? item.donor_committee_id ?? DASH;
  const where = [item.city, item.employer].filter((part): part is string => part !== null).join(' · ');
  const blocs = item.blocs.map(blocName).join(', ');
  const flags = [item.is_memo ? 'memo' : '', blocs].filter(Boolean).join(' · ');
  return (
    `<tr class="${item.is_memo ? 'ledger-memo' : ''}">` +
    `<td>${escapeHtml(shortDate(item.contribution_date))}</td>` +
    `<td>${escapeHtml(who)}${where ? `<br><small>${escapeHtml(where)}</small>` : ''}` +
    `${flags ? `<br><small class="ledger-flags">${escapeHtml(flags)}</small>` : ''}</td>` +
    `<td class="num">${escapeHtml(money(item.amount_cents))}</td>` +
    `<td><small>${escapeHtml(item.source_id)}<br>image ${imageCell(item.image_number)}</small></td>` +
    '</tr>'
  );
}

export function renderLedgerPage(page: LedgerPage): string {
  return (
    '<table class="ledger"><thead><tr><th>Date</th><th>From</th><th>Amount</th><th>Source</th></tr></thead>' +
    `<tbody>${page.rows.map(ledgerRow).join('')}</tbody></table>` +
    `<p class="ledger-note">Memo rows are shown as filed and aren't counted in the totals. Page filed thru ${escapeHtml(shortDate(page.filed_thru))}.</p>`
  );
}
