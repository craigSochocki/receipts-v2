// The explore screen (SPEC.md, end of the story): the chamber from story step 10, seated by money group,
// colored by party, by the Clean mark or by how Dirty a seat is, with filter chips that run in the browser on explore.json
// (live-layer plan, choice 1). The ask box waits.

import { money } from './format';
import { escapeHtml } from './member-receipt';
import { isPeopleFunded } from './people-funded';
import { type Dot, GROUP_LABELS, GROUPS, groupOf, partyShade, raised, type Step, wedges } from './story';

export type ChipRow = 'chamber' | 'party' | 'group' | 'mark';

export interface Chip {
  value: string;
  label: string;
}

export const CHIP_ROWS: { row: ChipRow; label: string; chips: Chip[] }[] = [
  { row: 'chamber', label: 'Chamber', chips: [{ value: 'H', label: 'House' }, { value: 'S', label: 'Senate' }] },
  {
    row: 'party', label: 'Party',
    chips: [{ value: 'Democrat', label: 'Democrat' }, { value: 'Republican', label: 'Republican' }, { value: 'other', label: 'Independent' }],
  },
  { row: 'group', label: 'Money', chips: GROUPS.map((group) => ({ value: group, label: GROUP_LABELS[group] })) },
  {
    row: 'mark', label: 'Mark',
    chips: [{ value: 'clean', label: 'Clean' }, { value: 'dirty', label: 'Dirty' }, { value: 'people', label: 'People-funded' }],
  },
];

export type Filters = Record<ChipRow, Set<string>>;

export function noFilters(): Filters {
  return { chamber: new Set(), party: new Set(), group: new Set(), mark: new Set() };
}

// A seat can carry two mark chips at once: Clean or Dirty, and People-funded.
function valuesOf(dot: Dot, row: ChipRow): (string | null)[] {
  if (row === 'chamber') return [dot.chamber];
  if (row === 'party') {
    const party = dot.seat.party;
    return [party === null ? null : party === 'Democrat' || party === 'Republican' ? party : 'other'];
  }
  if (row === 'mark') return [markChip(dot), isPeopleFunded(dot.money) ? 'people' : null];
  return [groupOf(dot)];
}

// Chips in one row widen the match (House or Senate); rows narrow it (House and Democrat).
export function matches(dot: Dot, filters: Filters): boolean {
  return (Object.keys(filters) as ChipRow[]).every((row) => {
    const picked = filters[row];
    if (picked.size === 0) return true;
    return valuesOf(dot, row).some((value) => value !== null && picked.has(value));
  });
}

export function anyFilter(filters: Filters): boolean {
  return Object.values(filters).some((picked) => picked.size > 0);
}

export function renderChips(filters: Filters): string {
  return CHIP_ROWS.map(({ row, label, chips }) =>
    `<div class="kick chip-row">${escapeHtml(label)}</div><div class="chips" role="group" aria-label="${escapeHtml(label)}">` +
      chips.map((chip) =>
        `<button type="button" class="chip" data-row="${row}" data-value="${escapeHtml(chip.value)}" ` +
          `aria-pressed="${filters[row].has(chip.value)}">${escapeHtml(chip.label)}</button>`,
      ).join('') + '</div>',
  ).join('');
}

export function countLine(dots: Dot[], filters: Filters): string {
  if (!anyFilter(filters)) return `${dots.length} seats. Pick chips to light up the seats that match.`;
  const n = dots.filter((dot) => matches(dot, filters)).length;
  return n === 0 ? 'No seats match these chips.' : `${n} of ${dots.length} seats match.`;
}

// The "Color by" switch: the dots keep their seats and only change color.
export type ColorBy = 'party' | 'clean' | 'dirty';

export const COLOR_BY: Chip[] = [
  { value: 'party', label: 'Party' },
  { value: 'clean', label: 'Clean' },
  { value: 'dirty', label: 'Dirty' },
];

export type CleanMark = 'career' | 'clean' | 'not_clean' | 'no_money';

// Career Clean (all FEC history) is the stricter mark, so it wins over Clean (this term).
export function cleanMark(dot: Dot): CleanMark {
  const current = dot.money?.current_mark ?? dot.seat.current_mark;
  const career = dot.money?.career_mark ?? dot.seat.career_mark;
  if (career === 'clean') return 'career';
  if (current === 'clean') return 'clean';
  if (current === 'not_clean') return 'not_clean';
  return 'no_money';
}

// Dirty is Craig's word (Dec 7, "for now") for a seat that isn't Clean this term.
function markChip(dot: Dot): 'clean' | 'dirty' | null {
  const mark = cleanMark(dot);
  return mark === 'no_money' ? null : mark === 'not_clean' ? 'dirty' : 'clean';
}

export function cleanShade(dot: Dot): string {
  return { career: 'mark-career', clean: 'mark-clean', not_clean: 'mark-not', no_money: 'seat-empty' }[cleanMark(dot)];
}

// Dirty (Craig's pick, Dec 7): Dirty seats shaded darker the more corporate PAC and AIPAC
// money they took this cycle, in thirds; every other seat fades.
const SHADED_BLOCS = new Set(['aipac', 'corporate_pac']);

export function blocCents(dot: Dot): number {
  return (dot.money?.blocs ?? [])
    .filter((line) => SHADED_BLOCS.has(line.bloc))
    .reduce((sum, line) => sum + line.amount_cents, 0);
}

export function notCleanCuts(dots: Dot[]): [number, number] {
  const amounts = dots.filter((dot) => cleanMark(dot) === 'not_clean').map(blocCents).sort((a, b) => a - b);
  const at = (share: number) => amounts[Math.floor(share * amounts.length)] ?? 0;
  return [at(1 / 3), at(2 / 3)];
}

type NotCleanShade = 'nc-3' | 'nc-2' | 'nc-1' | 'nc-clean' | 'seat-empty';

function notCleanShade([low, high]: [number, number]): (dot: Dot) => NotCleanShade {
  return (dot) => {
    const mark = cleanMark(dot);
    if (mark === 'no_money') return 'seat-empty';
    if (mark !== 'not_clean') return 'nc-clean';
    const cents = blocCents(dot);
    return cents > high ? 'nc-3' : cents > low ? 'nc-2' : 'nc-1';
  };
}

export function shadeFor(colorBy: ColorBy, dots: Dot[]): (dot: Dot) => string {
  if (colorBy === 'dirty') return notCleanShade(notCleanCuts(dots));
  return colorBy === 'clean' ? cleanShade : partyShade;
}

const compact = new Intl.NumberFormat('en-US', {
  style: 'currency', currency: 'USD', notation: 'compact', minimumFractionDigits: 0, maximumFractionDigits: 1,
});

function notCleanKey(dots: Dot[]): string {
  const cuts = notCleanCuts(dots);
  const shade = notCleanShade(cuts);
  const counts = new Map<NotCleanShade, number>();
  for (const dot of dots) counts.set(shade(dot), (counts.get(shade(dot)) ?? 0) + 1);
  const n = (key: NotCleanShade) => counts.get(key) ?? 0;
  const [low, high] = cuts.map((cents) => compact.format(cents / 100));
  const light = cuts[0] === 0 ? '$0' : `${low} or less`;
  return `Darker means more corporate PAC and AIPAC money this cycle: ${n('nc-3')} dark (over ${high}), ` +
    `${n('nc-2')} middle (over ${low}), ${n('nc-1')} light (${light}), ${n('nc-clean')} faint: Clean, ` +
    `${n('seat-empty')} outline: no money filed. A light seat may be Dirty another way, ` +
    'such as outside spending or an earlier cycle.';
}

export function renderColorBy(colorBy: ColorBy): string {
  return '<div class="kick chip-row">Color by</div><div class="chips" role="group" aria-label="Color by">' +
    COLOR_BY.map((option) =>
      `<button type="button" class="chip" data-color-by="${option.value}" ` +
        `aria-pressed="${option.value === colorBy}">${escapeHtml(option.label)}</button>`,
    ).join('') + '</div>';
}

const KEY_LABELS: [CleanMark, string][] = [
  ['career', 'ringed: Career Clean'],
  ['clean', 'solid: Clean this term'],
  ['not_clean', 'grey: Dirty'],
  ['no_money', 'outline: no money filed'],
];

export function keyLine(dots: Dot[], colorBy: ColorBy): string {
  if (colorBy === 'party') return 'Blue Democrat, red Republican, grey Independent, outline not decided yet.';
  if (colorBy === 'dirty') return notCleanKey(dots);
  const counts = new Map<CleanMark, number>();
  for (const dot of dots) counts.set(cleanMark(dot), (counts.get(cleanMark(dot)) ?? 0) + 1);
  return KEY_LABELS.map(([mark, label]) => `${counts.get(mark) ?? 0} ${label}`).join(', ') + '.';
}

// The picture: story step 10's chambers, each seated in money-group order.
export const chamberStep: Step = {
  caption: '',
  layout: wedges,
  shade: partyShade,
  labels: [{ x: 108, y: 187, text: 'House' }, { x: 268, y: 187, text: 'Senate' }],
};

export const MEMBER_PAGE = 50;

// The Members tab: the seats that match, most money first, each opening its member page.
// A seat with nothing filed sorts last and shows a dash.
export function memberRows(dots: Dot[], filters: Filters, shown: number): string {
  const rows = dots.filter((dot) => matches(dot, filters))
    .sort((a, b) => (raised(b) ?? -1) - (raised(a) ?? -1) || a.seat.seat.localeCompare(b.seat.seat));
  if (rows.length === 0) return '<p class="sm mut">No seats match these chips.</p>';
  const lines = rows.slice(0, shown).map((dot) => {
    const total = raised(dot);
    const name = dot.seat.name ?? 'Not decided yet';
    const where = `${dot.chamber === 'H' ? 'House' : 'Senate'} · ${dot.seat.seat}${dot.seat.party ? ` · ${dot.seat.party}` : ''}`;
    const inner = `<div class="ln"><span>${escapeHtml(name)}${dot.seat.candidate_id ? ' ›' : ''}</span>` +
      `<span>${total === null ? '—' : escapeHtml(money(total))}</span></div><div class="xs mut">${escapeHtml(where)}</div>`;
    return dot.seat.candidate_id
      ? `<a class="lr" href="/receipts/app/profile?id=${encodeURIComponent(dot.seat.candidate_id)}">${inner}</a>`
      : `<div class="lr">${inner}</div>`;
  });
  const more = rows.length > shown
    ? `<button type="button" class="lnk" id="members-more">Show ${Math.min(MEMBER_PAGE, rows.length - shown)} more of ${rows.length}</button>`
    : '';
  return `<p class="xs mut">Most money first, 2025–26 cycle.</p><div class="ledger">${lines.join('')}</div>${more}`;
}
