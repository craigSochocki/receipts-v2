// The explore screen (SPEC.md, end of the story): the chamber from story step 10, seated by money group,
// colored by party or by the Clean mark, with filter chips that run in the browser on explore.json
// (live-layer plan, choice 1). The ask box waits.

import { money } from './format';
import { escapeHtml } from './member-receipt';
import { type Dot, GROUP_LABELS, GROUPS, groupOf, partyShade, raised, type Step, wedges } from './story';

export type ChipRow = 'chamber' | 'party' | 'group';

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
];

export type Filters = Record<ChipRow, Set<string>>;

export function noFilters(): Filters {
  return { chamber: new Set(), party: new Set(), group: new Set() };
}

function valueOf(dot: Dot, row: ChipRow): string | null {
  if (row === 'chamber') return dot.chamber;
  if (row === 'party') {
    const party = dot.seat.party;
    return party === null ? null : party === 'Democrat' || party === 'Republican' ? party : 'other';
  }
  return groupOf(dot);
}

// Chips in one row widen the match (House or Senate); rows narrow it (House and Democrat).
export function matches(dot: Dot, filters: Filters): boolean {
  return (Object.keys(filters) as ChipRow[]).every((row) => {
    const picked = filters[row];
    if (picked.size === 0) return true;
    const value = valueOf(dot, row);
    return value !== null && picked.has(value);
  });
}

export function anyFilter(filters: Filters): boolean {
  return Object.values(filters).some((picked) => picked.size > 0);
}

export function renderChips(filters: Filters): string {
  return CHIP_ROWS.map(({ row, label, chips }) =>
    `<div class="kick chip-row">${escapeHtml(label)}</div><div class="chips">` +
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
export type ColorBy = 'party' | 'clean';

export const COLOR_BY: Chip[] = [{ value: 'party', label: 'Party' }, { value: 'clean', label: 'Clean' }];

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

export function cleanShade(dot: Dot): string {
  return { career: 'mark-career', clean: 'mark-clean', not_clean: 'mark-not', no_money: 'seat-empty' }[cleanMark(dot)];
}

export function shadeFor(colorBy: ColorBy): (dot: Dot) => string {
  return colorBy === 'clean' ? cleanShade : partyShade;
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
  ['not_clean', 'grey: not clean'],
  ['no_money', 'outline: no money filed'],
];

export function keyLine(dots: Dot[], colorBy: ColorBy): string {
  if (colorBy === 'party') return 'Blue Democrat, red Republican, grey Independent, outline not decided yet.';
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
      ? `<a class="lr" href="/receipts/app/member?id=${encodeURIComponent(dot.seat.candidate_id)}">${inner}</a>`
      : `<div class="lr">${inner}</div>`;
  });
  const more = rows.length > shown
    ? `<button type="button" class="lnk" id="members-more">Show ${Math.min(MEMBER_PAGE, rows.length - shown)} more of ${rows.length}</button>`
    : '';
  return `<p class="xs mut">Most money first, 2025–26 cycle.</p><div class="ledger">${lines.join('')}</div>${more}`;
}
