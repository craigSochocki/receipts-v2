// HTML for the hidden Congress page: each chamber of the 119th and 120th as a half circle of seats.
// Pure string builders so the tests can read the markup without a browser.

import { number } from './format';
import { escapeHtml, shortDate } from './member-receipt';
import type { CongressLine, SeatLine, StoryScreen } from './screens.generated';

const DASH = '—';
const CHAMBERS: Record<string, string> = { H: 'House', S: 'Senate' };
const ROWS: Record<string, number> = { H: 12, S: 5 };
const INNER = 0.4;
const WIDTH = 200;

export const VIEWS = ['party', 'current', 'career'] as const;
export type View = (typeof VIEWS)[number];

const VIEW_NAMES: Record<View, string> = { party: 'Party', current: 'Clean', career: 'Career Clean' };
const MARK_WORDS: Record<string, string> = { clean: 'clean', not_clean: 'not clean', no_money: 'no money' };
const BASIS_WORDS: Record<string, string> = {
  sworn: 'sworn in',
  vacant: 'vacant',
  carried_over: 'term continues',
  certified: 'won, certified',
  called: 'won, called, not certified yet',
  not_decided: 'not decided',
};

export interface SeatPoint {
  x: number;
  y: number;
}

// Seats spread over rows in proportion to each row's length, then read left to right,
// so seats next to each other in seating order sit next to each other in the picture.
export function seatPoints(count: number, rows: number): SeatPoint[] {
  const radii = Array.from({ length: rows }, (_, i) => (rows === 1 ? 1 : INNER + ((1 - INNER) * i) / (rows - 1)));
  const total = radii.reduce((sum, r) => sum + r, 0);
  const perRow = radii.map((r) => Math.floor((count * r) / total));
  perRow[rows - 1] += count - perRow.reduce((sum, n) => sum + n, 0);
  const seats = radii.flatMap((r, row) =>
    Array.from({ length: perRow[row] }, (_, j) => ({
      angle: perRow[row] === 1 ? Math.PI / 2 : Math.PI - (Math.PI * j) / (perRow[row] - 1),
      r,
    })),
  );
  seats.sort((a, b) => b.angle - a.angle || b.r - a.r);
  const half = WIDTH / 2;
  return seats.map(({ angle, r }) => ({
    x: Math.round((half + half * 0.95 * r * Math.cos(angle)) * 10) / 10,
    y: Math.round((half - half * 0.95 * r * Math.sin(angle)) * 10) / 10,
  }));
}

export function seatClass(seat: SeatLine, view: View): string {
  if (view === 'party') {
    if (seat.party === null) return 'seat-empty';
    const side = seat.caucus ?? seat.party;
    if (side === 'Democrat') return 'seat-dem';
    if (side === 'Republican') return 'seat-rep';
    return 'seat-other';
  }
  const mark = view === 'current' ? seat.current_mark : seat.career_mark;
  return mark === null ? 'seat-empty' : `seat-${mark.replace('_', '-')}`;
}

function seatTitle(seat: SeatLine): string {
  const who = seat.name ?? DASH;
  const party = seat.party ? `, ${seat.party}` : '';
  return `${seat.seat}: ${who}${party} (${BASIS_WORDS[seat.basis] ?? seat.basis})`;
}

function chamberPicture(line: CongressLine, view: View): string {
  const rows = ROWS[line.chamber] ?? 8;
  const points = seatPoints(line.seats.length, rows);
  const dot = line.chamber === 'S' ? 4.2 : 2.6;
  const circles = line.seats.map((seat, i) =>
    `<circle cx="${points[i].x}" cy="${points[i].y}" r="${dot}" class="${seatClass(seat, view)}">` +
      `<title>${escapeHtml(seatTitle(seat))}</title></circle>`,
  );
  const label = `${CHAMBERS[line.chamber]}, ${number(line.seats.length)} seats, shaded by ${VIEW_NAMES[view]}`;
  return `<svg class="hemicycle" viewBox="0 0 ${WIDTH} ${WIDTH / 2 + 4}" role="img" aria-label="${escapeHtml(label)}">` +
    `${circles.join('')}</svg>`;
}

function figureLines(line: CongressLine, prefix: string): string {
  return line.figures
    .filter((figure) => figure.key.startsWith(prefix))
    .map((figure) => `<li>${escapeHtml(figure.label)}: <b>${figure.value === null ? DASH : number(figure.value)}</b></li>`)
    .join('');
}

function seatRow(seat: SeatLine): string {
  const linked = seat.candidate_id !== null && seat.money_matched;
  const name = seat.name === null
    ? DASH
    : linked
      ? `<a href="/receipts/member?id=${escapeHtml(seat.candidate_id ?? '')}" rel="nofollow">${escapeHtml(seat.name)}</a>`
      : escapeHtml(seat.name);
  const matched = seat.name !== null && !seat.money_matched ? ' <i>money not matched yet</i>' : '';
  const clean = seat.current_mark === null
    ? DASH
    : `${MARK_WORDS[seat.current_mark]}${seat.current_years ? ` (${escapeHtml(seat.current_years)})` : ''}`;
  const career = seat.career_mark === null ? DASH : MARK_WORDS[seat.career_mark];
  return `<tr><td>${escapeHtml(seat.seat)}</td><td>${name}${matched}</td><td>${escapeHtml(seat.party ?? DASH)}</td>` +
    `<td>${escapeHtml(BASIS_WORDS[seat.basis] ?? seat.basis)}</td><td>${clean}</td><td>${career}</td></tr>`;
}

function chamberSection(line: CongressLine): string {
  const pictures = VIEWS.map((view) =>
    `<div class="chamber-view" data-view="${view}"${view === 'party' ? '' : ' hidden'}>${chamberPicture(line, view)}</div>`,
  );
  const called = line.seats.filter((seat) => seat.basis === 'called').length;
  const certified = line.seats.filter((seat) => seat.basis === 'certified').length;
  const results = called + certified > 0
    ? `<p class="receipt-about">${number(certified)} winners certified, ${number(called)} called but not certified yet.</p>`
    : '';
  return [
    `<h3>${CHAMBERS[line.chamber]}</h3>`,
    ...pictures,
    results,
    `<ul class="figures">${figureLines(line, 'seats:')}</ul>`,
    `<ul class="figures">${figureLines(line, 'current:')}${figureLines(line, 'career:')}</ul>`,
    `<details><summary><h3>Every seat</h3></summary><table class="seat-table">` +
      '<thead><tr><th>Seat</th><th>Member</th><th>Party</th><th>Status</th><th>Clean</th><th>Career Clean</th></tr></thead>' +
      `<tbody>${line.seats.map(seatRow).join('')}</tbody></table></details>`,
  ].join('');
}

export function renderCongress(screen: StoryScreen): string {
  const congresses = [119, 120].map((congress) => {
    const chambers = screen.congresses.filter((line) => line.congress === congress);
    return `<section class="congress" data-congress="${congress}"${congress === 120 ? '' : ' hidden'}>` +
      `<h2>${congress}th Congress</h2>${chambers.map(chamberSection).join('')}</section>`;
  });
  const credits = screen.credits.map((credit) =>
    credit.url === null
      ? `<p class="receipt-about">${escapeHtml(credit.text)}</p>`
      : `<p class="receipt-about"><a href="${escapeHtml(credit.url)}">${escapeHtml(credit.text)}</a></p>`,
  );
  return [
    '<h1>Congress, seat by seat</h1>',
    '<p class="receipt-about">A hidden page for checking the build as it goes. Not the finished design.</p>',
    '<div class="toggle" role="group" aria-label="Congress">' +
      '<button type="button" data-show-congress="119" aria-pressed="false">119th, serving now</button>' +
      '<button type="button" data-show-congress="120" aria-pressed="true">120th, sworn in January 3</button></div>',
    '<div class="toggle" role="group" aria-label="Shade seats by">' +
      VIEWS.map((view) =>
        `<button type="button" data-show-view="${view}" aria-pressed="${view === 'party'}">${VIEW_NAMES[view]}</button>`,
      ).join('') + '</div>',
    '<p class="receipt-about"><b>Clean</b>: no money kept from a corporate PAC or AIPAC, and no outside spending ' +
      'for them or against their strongest opponent, in their current term from the election that won it. ' +
      '<b>Career Clean</b>: the same, over every FEC filing on record.</p>',
    ...congresses,
    `<p class="receipt-about">FILED THRU ${shortDate(screen.filed_thru)} · Results as of ${
      screen.results_as_of ? escapeHtml(screen.results_as_of.slice(0, 10)) : DASH
    }</p>`,
    ...credits,
  ].join('');
}
