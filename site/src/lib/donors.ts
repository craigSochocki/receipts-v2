// The explore screen's Donors tab (SPEC.md, end of the story): a ranked list from donors.json, and for the
// donor you tap, a hub of every candidate its money reached, from donors/<id>.json. Craig picked the list
// first, Dec 7; the whole donor web can come later.

import { money } from './format';
import { escapeHtml } from './member-receipt';
import type { BlocMatch, DonorScreen } from './screens.generated';
import { type Dot, partyShade } from './story';

// Shape of donors.json. PR 56 adds this to the generated types; once both land, import it from there.
export interface DonorIndexLine {
  committee_id: string;
  name: string | null;
  blocs: BlocMatch[];
  given_cents: number;
  recipient_count: number;
}

export interface DonorIndexScreen {
  schema: 'donors/1';
  filed_thru: string | null;
  donor_count: number;
  donors: DonorIndexLine[];
}

export const DONOR_PAGE = 50;
export const HUB_SPOKES = 24;
const RECIPIENT_PAGE = 50;

const BLOC_TAGS: Record<string, string> = { aipac: "AIPAC's PAC", corporate_pac: 'Corporate PAC' };

function plural(n: number, word: string): string {
  return `${n} ${word}${n === 1 ? '' : 's'}`;
}

function donorTags(line: Pick<DonorIndexLine, 'blocs'>): string[] {
  return line.blocs.map((match) => BLOC_TAGS[match.bloc]).filter((tag): tag is string => tag !== undefined);
}

export function donorRows(index: DonorIndexScreen, shown: number): string {
  if (index.donors.length === 0) return '<p class="sm mut">No committee gifts are published yet.</p>';
  const rows = index.donors.slice(0, shown).map((line, i) => {
    const about = [...donorTags(line), `gave to ${plural(line.recipient_count, 'candidate')}`].join(' · ');
    return `<button type="button" class="lr donor-open" data-committee="${escapeHtml(line.committee_id)}">` +
      `<div class="ln"><span class="rank-name"><span class="rank">${i + 1}</span>` +
      `<span>${escapeHtml(line.name ?? line.committee_id)}&nbsp;›</span></span>` +
      `<span>${escapeHtml(money(line.given_cents))}</span></div><div class="xs mut">${escapeHtml(about)}</div></button>`;
  });
  const left = index.donors.length - shown;
  const more = left > 0
    ? `<button type="button" class="lnk" id="donors-more">Show ${Math.min(DONOR_PAGE, left)} more of ${index.donors.length}</button>`
    : '';
  const note = `The ${plural(index.donors.length, 'committee')} that gave the most to House and Senate candidates, ` +
    `2025–26, of ${index.donor_count} that gave. Tap one to see where its money went.`;
  return `<p class="xs mut">${escapeHtml(note)}</p><div class="ledger">${rows.join('')}</div>${more}`;
}

const HUB_X = 160;
const HUB_Y = 110;
const HUB_RING = 88;
const LARGEST_SPOKE = 7;
const SMALLEST_SPOKE = 1.5;

// A spoke's dot has an area in proportion to the money, the way the story sizes seats.
export function spokeRadius(cents: number, largest: number): number {
  if (largest <= 0) return SMALLEST_SPOKE;
  return Math.max(SMALLEST_SPOKE, Math.round(LARGEST_SPOKE * Math.sqrt(cents / largest) * 100) / 100);
}

function spokeShade(seat: Dot | undefined): string {
  return seat === undefined ? 'seat-empty' : partyShade(seat);
}

export function renderHub(donor: DonorScreen, seats: Map<string, Dot>): string {
  const spokes = donor.recipients.slice(0, HUB_SPOKES);
  const largest = spokes[0]?.amount_cents ?? 0;
  const parts = spokes.map((recipient, i) => {
    const angle = -Math.PI / 2 + (2 * Math.PI * i) / spokes.length;
    const x = Math.round((HUB_X + HUB_RING * Math.cos(angle)) * 10) / 10;
    const y = Math.round((HUB_Y + HUB_RING * Math.sin(angle)) * 10) / 10;
    const name = recipient.display_name ?? recipient.candidate_id;
    return `<line x1="${HUB_X}" y1="${HUB_Y}" x2="${x}" y2="${y}"/>` +
      `<circle cx="${x}" cy="${y}" r="${spokeRadius(recipient.amount_cents, largest)}" ` +
      `class="${spokeShade(seats.get(recipient.candidate_id))}"><title>${escapeHtml(`${name}: ${money(recipient.amount_cents)}`)}</title></circle>`;
  });
  return `<svg class="hub" viewBox="0 0 320 220" role="img" aria-label="${escapeHtml(hubLabel(donor))}">` +
    `${parts.join('')}<rect x="${HUB_X - 7}" y="${HUB_Y - 7}" width="14" height="14" class="hub-donor"/></svg>`;
}

function hubLabel(donor: DonorScreen): string {
  return `${donor.name ?? donor.committee_id} and the ${plural(Math.min(HUB_SPOKES, donor.recipients.length), 'candidate')} it gave the most`;
}

function seatWhere(seat: Dot | undefined): string {
  if (seat === undefined) return 'No seat in the 120th Congress';
  return `${seat.chamber === 'H' ? 'House' : 'Senate'} · ${seat.seat.seat}${seat.seat.party ? ` · ${seat.seat.party}` : ''}`;
}

export function renderDonor(donor: DonorScreen, seats: Map<string, Dot>, showAll = false): string {
  const given = donor.figures.find((figure) => figure.key === 'given_cents')?.value ?? null;
  const tags = donorTags(donor);
  const head = `<div class="kick">Donor</div><div class="row-sp"><strong>${escapeHtml(donor.name ?? donor.committee_id)}</strong>` +
    `<span class="num">${given === null ? '—' : escapeHtml(money(given))}</span></div>` +
    `<div class="xs mut">${escapeHtml([...tags, `FEC ${donor.committee_id}`].join(' · '))}</div>`;
  const shown = showAll ? donor.recipients : donor.recipients.slice(0, RECIPIENT_PAGE);
  const rows = shown.map((recipient) => {
    const seat = seats.get(recipient.candidate_id);
    return `<a class="lr" href="/receipts/app/member?id=${encodeURIComponent(recipient.candidate_id)}">` +
      `<div class="ln"><span>${escapeHtml(recipient.display_name ?? recipient.candidate_id)} ›</span>` +
      `<span>${escapeHtml(money(recipient.amount_cents))}</span></div>` +
      `<div class="xs mut">${escapeHtml(`${seatWhere(seat)} · ${plural(recipient.contribution_count, 'gift')}`)}</div></a>`;
  });
  const more = shown.length < donor.recipients.length
    ? `<button type="button" class="lnk" id="donor-all">Show all ${donor.recipients.length}</button>`
    : '';
  const key = `Its ${plural(Math.min(HUB_SPOKES, donor.recipients.length), 'biggest recipient')}, sized by money. ` +
    'Colored dots hold a seat in the 120th Congress, by party; outlines do not.';
  return `<button type="button" class="lnk" id="donor-back">‹ All donors</button>${head}` +
    `<div class="fig">${renderHub(donor, seats)}</div><p class="xs mut">${escapeHtml(key)}</p>` +
    `<div class="ledger">${rows.join('')}</div>${more}`;
}

export function seatsById(dots: Dot[]): Map<string, Dot> {
  const seats = new Map<string, Dot>();
  for (const dot of dots) if (dot.seat.candidate_id !== null) seats.set(dot.seat.candidate_id, dot);
  return seats;
}
