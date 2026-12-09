// The new app's member page (SPEC.md, evidence screen): one member's money and every filed gift behind it,
// in the app's receipt look, and the Votes tab (lib/app-votes.ts). Promises wait for their step. Pure builders, so tests read the markup.

import type { Change } from './data';
import { filingLink } from './filing-link';
import { money } from './format';
import { blocName, escapeHtml, hasNoMoney, shortDate } from './member-receipt';
import { partyDot } from './party-dot';
import { peopleFundedLine } from './people-funded';
import type { BlocLine, ExploreSeat, Figure, LedgerPage, LedgerPageRef, LedgerRow, MemberScreen, TopDonor } from './screens.generated';

const DASH = '—';

const MARKS: Record<string, string> = {
  behind: "Behind FEC's own summary: the bulk file hasn't caught up yet",
  filings_disagree: "Filings disagree with FEC's own summary",
  summary_missing: 'No FEC summary yet',
};

function amount(cents: number | null): string {
  return cents === null ? DASH : money(cents);
}

function line(label: string, value: string, extra = ''): string {
  return `<div class="lr${extra}"><div class="ln"><span>${escapeHtml(label)}</span><span>${escapeHtml(value)}</span></div></div>`;
}

// FEC files party as a code; the three common ones read as words, any other shows as filed.
const PARTIES: Record<string, string> = { DEM: 'Democrat', REP: 'Republican', IND: 'Independent' };

function where(screen: MemberScreen): string {
  const party = screen.party === null ? 'Party not filed' : PARTIES[screen.party] ?? screen.party;
  const seat = screen.candidate_id.startsWith('S')
    ? `${screen.state} Senate`
    : `${screen.state} ${screen.district === null ? 'district not filed' : screen.district === '00' ? 'at large' : `district ${Number(screen.district)}`}`;
  return `${party} · ${seat}${screen.is_incumbent ? ' · incumbent' : ''}`;
}

function moneyLines(figures: Figure[]): string {
  const kept = figures.filter((figure) => !figure.key.startsWith('bloc:'));
  const known = kept.filter((figure) => figure.value !== null);
  const total = known.length === 0 ? null : known.reduce((sum, figure) => sum + (figure.value ?? 0), 0);
  return kept.map((figure) => line(figure.label, amount(figure.value))).join('') + line('Total', amount(total), ' tot');
}

function topDonorRow(donor: TopDonor): string {
  const kind = donor.kind === 'committee' ? 'Committee' : donor.city === null ? 'Person' : `Person, ${donor.city}`;
  const flags = donor.blocs.map(blocName).join(', ');
  return `<div class="lr${donor.blocs.length > 0 ? ' paid' : ''}"><div class="ln"><span>${escapeHtml(donor.name)}</span>` +
    `<span>${escapeHtml(money(donor.amount_cents))}</span></div>` +
    `<div class="xs mut">${escapeHtml(kind)} · ${donor.gift_count} ${donor.gift_count === 1 ? 'gift' : 'gifts'}</div>` +
    (flags === '' ? '' : `<div class="xs">${escapeHtml(flags)}</div>`) + '</div>';
}

// The ten biggest givers by what was kept; empty when nothing is filed.
export function topDonors(donors: TopDonor[]): string {
  if (donors.length === 0) return '';
  return '<p class="kick">Who gave the most</p>' + `<div class="ledger">${donors.map(topDonorRow).join('')}</div>` +
    '<p class="xs mut">Top ten by what was kept: refunds netted, memo rows left out. A person is one giver by name and city, so ' +
    'two people of one name in one city would show as one.</p>';
}

const TRACKED_BLOCS = ['aipac', 'corporate_pac'];

function blocRow(bloc: BlocLine): string {
  return `<div class="lr paid"><div class="ln"><span>${escapeHtml(blocName(bloc.bloc))} · ${bloc.contribution_count} ` +
    `${bloc.contribution_count === 1 ? 'gift' : 'gifts'}</span><span>${escapeHtml(money(bloc.amount_cents))}</span></div>` +
    `<div class="xs mut">Rule: ${escapeHtml(bloc.rule)}</div></div>`;
}

function noBlocRow(name: string): string {
  return `<div class="lr"><div class="ln"><span>${escapeHtml(blocName(name))}</span><span>None</span></div>` +
    '<div class="xs mut">No gifts in these filings.</div></div>';
}

// AIPAC's PAC and corporate PACs always get a row once something is filed, so "none" reads as a finding.
function blocLines(screen: MemberScreen): string {
  if (hasNoMoney(screen)) return '<p class="sm mut">Nothing is filed yet, so there is nothing to sort into blocs.</p>';
  const tracked = TRACKED_BLOCS.map((name) => {
    const bloc = screen.blocs.find((line) => line.bloc === name);
    return bloc === undefined ? noBlocRow(name) : blocRow(bloc);
  });
  return [...tracked, ...screen.blocs.filter((line) => !TRACKED_BLOCS.includes(line.bloc)).map(blocRow)].join('');
}

function changes(list: Change[], pinned: string | null): string {
  if (pinned === null || list.length === 0) return '';
  const lines = list.map((change) => line(change.label, `${amount(change.was)} → ${amount(change.now)}`)).join('');
  return `<div class="box dashed"><div class="kick">Changed since ${escapeHtml(pinned)}</div>${lines}</div>`;
}

function ledgerList(refs: LedgerPageRef[]): string {
  if (refs.length === 0) return '<p class="sm mut">No filed gifts yet.</p>';
  return refs.map((ref) =>
    `<div class="filing"><button type="button" class="lr ledger-open" data-path="${escapeHtml(ref.path)}" aria-expanded="false">` +
      `<div class="ln"><span>Filing ${escapeHtml(ref.file_number)}${ref.page > 1 ? `, page ${ref.page}` : ''} ›</span>` +
      `<span>${ref.rows} ${ref.rows === 1 ? 'row' : 'rows'}</span></div>` +
      `<div class="xs mut">Committee ${escapeHtml(ref.committee_id)}</div></button>` +
      `<div class="ledger-slot" data-path="${escapeHtml(ref.path)}"></div></div>`,
  ).join('');
}

export interface MemberOptions {
  changes?: Change[];
  pinned?: string | null;
  seat?: ExploreSeat | null; // the member's line in explore.json, for the People-funded callout
}

export function renderAppMember(screen: MemberScreen, options: MemberOptions = {}): string {
  const empty = hasNoMoney(screen)
    ? '<p class="stamp grey">No receipts yet</p><p class="sm mut">Nothing is filed for this cycle yet, so every figure shows a dash rather than a zero.</p>'
    : '';
  const mark = MARKS[screen.summary_status];
  return [
    `<p class="kick">${escapeHtml(where(screen))}</p>`,
    `<h1>${partyDot(screen.party)}${escapeHtml(screen.display_name ?? 'Name not filed')}</h1>`,
    '<div class="tabs" role="tablist" id="member-tabs">' +
      '<button role="tab" aria-selected="true" aria-controls="member-money" data-tab="money">Money</button>' +
      '<button role="tab" aria-selected="false" aria-controls="member-votes" data-tab="votes">Votes</button>' +
      '<button role="tab" aria-selected="false" aria-disabled="true" title="Comes with the promises step">Promises</button>' +
      '</div>',
    '<div id="member-money" role="tabpanel">',
    changes(options.changes ?? [], options.pinned ?? null),
    empty,
    peopleFundedLine(options.seat ?? null),
    '<p class="kick">2025–26 cycle, as filed</p>',
    `<div class="ledger">${moneyLines(screen.figures)}</div>`,
    mark === undefined ? '' : `<p class="flag">${escapeHtml(mark)}${screen.summary_as_of ? ` (summary thru ${escapeHtml(shortDate(screen.summary_as_of))})` : ''}</p>`,
    topDonors(screen.top_donors ?? []), // a snapshot published before top_donors has none
    '<p class="kick">Money from blocs</p>',
    `<div class="ledger">${blocLines(screen)}</div>`,
    '<p class="sm"><a class="lnk" href="/receipts/app/explore?tab=donors">See the biggest donors across Congress ›</a></p>',
    '<p class="kick">Evidence: every filed gift</p>',
    '<p class="sm mut">Each filing opens to its gifts, one row each, with FEC\'s own ID for the row.</p>',
    `<div class="ledger">${ledgerList(screen.ledger_pages)}</div>`,
    `<p class="xs mut">Filed thru ${escapeHtml(shortDate(screen.filed_thru))} · FEC summary thru ${escapeHtml(shortDate(screen.summary_as_of))}</p>`,
    '</div>',
    '<div id="member-votes" role="tabpanel" hidden></div>',
  ].join('');
}

function source(row: LedgerRow): string {
  const link = row.image_number === null ? null : filingLink(row.image_number);
  const image = row.image_number === null
    ? 'image not filed'
    : link === null ? `image ${escapeHtml(row.image_number)}` : `<a href="${escapeHtml(link)}" rel="noopener">image ${escapeHtml(row.image_number)}</a>`;
  return `<div class="fid">FEC row ${escapeHtml(row.source_id)} · ${image}</div>`;
}

function gift(row: LedgerRow): string {
  const who = row.contributor_name ?? row.donor_committee_id ?? 'Name not filed';
  const details = [shortDate(row.contribution_date), row.city, row.employer].filter((part): part is string => part !== null && part !== DASH);
  const flags = [row.is_memo ? 'memo, not counted' : '', row.blocs.map(blocName).join(', ')].filter(Boolean).join(' · ');
  return `<div class="lr${row.blocs.length > 0 ? ' paid' : ''}${row.is_memo ? ' memo' : ''}">` +
    `<div class="ln"><span>${escapeHtml(who)}</span><span>${escapeHtml(money(row.amount_cents))}</span></div>` +
    (details.length > 0 ? `<div class="xs mut">${escapeHtml(details.join(' · '))}</div>` : '') +
    (flags ? `<div class="xs">${escapeHtml(flags)}</div>` : '') +
    source(row) + '</div>';
}

export function renderAppLedger(page: LedgerPage): string {
  return page.rows.map(gift).join('') +
    `<p class="xs mut">Memo rows are shown as filed and aren't counted in the totals. Filed thru ${escapeHtml(shortDate(page.filed_thru))}.</p>`;
}
