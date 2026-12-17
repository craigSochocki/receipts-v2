// Member search in the header (Dec 17, Craig picked "Header search"): a search button on every app page opens the
// bottom sheet, where a visitor finds any member by name, state or seat. ZIP and location lookups come next.

import { loadScreen } from './data';
import { escapeHtml } from './member-receipt';
import { openSheet } from './sheet';
import type { ExploreScreen, ExploreSeat } from './screens.generated';

const STATE_NAMES: Record<string, string> = {
  AL: 'Alabama', AK: 'Alaska', AZ: 'Arizona', AR: 'Arkansas', CA: 'California', CO: 'Colorado', CT: 'Connecticut',
  DE: 'Delaware', FL: 'Florida', GA: 'Georgia', HI: 'Hawaii', ID: 'Idaho', IL: 'Illinois', IN: 'Indiana', IA: 'Iowa',
  KS: 'Kansas', KY: 'Kentucky', LA: 'Louisiana', ME: 'Maine', MD: 'Maryland', MA: 'Massachusetts', MI: 'Michigan',
  MN: 'Minnesota', MS: 'Mississippi', MO: 'Missouri', MT: 'Montana', NE: 'Nebraska', NV: 'Nevada', NH: 'New Hampshire',
  NJ: 'New Jersey', NM: 'New Mexico', NY: 'New York', NC: 'North Carolina', ND: 'North Dakota', OH: 'Ohio',
  OK: 'Oklahoma', OR: 'Oregon', PA: 'Pennsylvania', RI: 'Rhode Island', SC: 'South Carolina', SD: 'South Dakota',
  TN: 'Tennessee', TX: 'Texas', UT: 'Utah', VT: 'Vermont', VA: 'Virginia', WA: 'Washington', WV: 'West Virginia',
  WI: 'Wisconsin', WY: 'Wyoming',
};

export const MAX_RESULTS = 12;

const stateOf = (seat: ExploreSeat) => seat.seat.slice(0, 2);

const fold = (text: string) => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();

export function seatLabel(seat: ExploreSeat): string {
  const state = STATE_NAMES[stateOf(seat)] ?? stateOf(seat);
  if (seat.chamber === 'S') return `Senate · ${state}`;
  const district = seat.seat.slice(3);
  return `House · ${state} ${district === 'AL' ? 'at large' : Number(district)}`;
}

// Senators first, then House seats in district order, so a state's list reads like a delegation.
function bySeat(a: ExploreSeat, b: ExploreSeat): number {
  if (a.chamber !== b.chamber) return a.chamber === 'S' ? -1 : 1;
  return a.seat.localeCompare(b.seat);
}

// A query matches a member's name, a two-letter state, a state's name, or a seat like MI-11.
export function findMembers(seats: ExploreSeat[], query: string): ExploreSeat[] {
  const wanted = fold(query);
  if (wanted.length < 2) return [];
  const upper = wanted.toUpperCase();
  const stateCode = STATE_NAMES[upper] ? upper : Object.keys(STATE_NAMES).find((code) => fold(STATE_NAMES[code]) === wanted);
  const seated = seats.filter((seat) => seat.name !== null);
  if (stateCode) return seated.filter((seat) => stateOf(seat) === stateCode).sort(bySeat);
  const seatId = upper.replace(/\s+/g, '').replace(/^([A-Z]{2})-?(\d)$/, '$1-0$2').replace(/^([A-Z]{2})(\d)/, '$1-$2');
  const bySeatId = seated.filter((seat) => seat.chamber === 'H' && seat.seat === seatId);
  if (bySeatId.length > 0) return bySeatId;
  const words = wanted.split(/\s+/);
  return seated.filter((seat) => words.every((word) => fold(seat.name ?? '').includes(word))).sort(bySeat);
}

function partyLetter(party: string | null): string {
  if (party === 'Democrat') return 'D';
  if (party === 'Republican') return 'R';
  return party === null ? '' : 'I';
}

export function renderResults(found: ExploreSeat[], query: string): string {
  if (fold(query).length < 2) return '';
  if (found.length === 0) return `<p class="sm mut">No member matches “${escapeHtml(query.trim())}”. Try a last name or a state.</p>`;
  const rows = found.slice(0, MAX_RESULTS).map((seat) => {
    const party = partyLetter(seat.party);
    const inner = `<span class="ms-name">${escapeHtml(seat.name ?? '')}${party ? ` <span class="mut">(${party})</span>` : ''}</span>` +
      `<span class="xs mut">${escapeHtml(seatLabel(seat))}</span>`;
    return seat.candidate_id === null
      ? `<li><div class="ms-row">${inner}</div></li>`
      : `<li><a class="ms-row" href="/receipts/app/profile?id=${encodeURIComponent(seat.candidate_id)}">${inner}</a></li>`;
  });
  const more = found.length > MAX_RESULTS ? `<p class="xs mut">${found.length - MAX_RESULTS} more. Add a word to narrow it.</p>` : '';
  return `<ul class="ms-results">${rows.join('')}</ul>${more}`;
}

const SHEET_BODY = '<label class="ms-label" for="ms-query">Name, state or district</label>' +
  '<input id="ms-query" class="ms-input" type="search" autocomplete="off" enterkeyhint="search" placeholder="Tlaib, Michigan or MI-12" />' +
  '<div id="ms-results" aria-live="polite"></div>';

export function initMemberSearch(button: HTMLElement, doc: Document = document): void {
  let seats: Promise<ExploreSeat[]> | null = null;
  const load = () => (seats ??= loadScreen<ExploreScreen>('explore.json').then(
    ({ screen }) => screen.seats,
    (error) => { seats = null; throw error; },
  ));

  button.addEventListener('click', () => {
    load().catch(() => {});
    openSheet('Find a member', SHEET_BODY, doc);
    const input = doc.getElementById('ms-query') as HTMLInputElement;
    const results = doc.getElementById('ms-results') as HTMLElement;
    input.focus();
    input.addEventListener('input', async () => {
      const query = input.value;
      try {
        const found = findMembers(await load(), query);
        if (input.value === query) results.innerHTML = renderResults(found, query);
      } catch {
        results.innerHTML = '<p class="sm mut">The member list didn’t load. Check your connection and try again.</p>';
      }
    });
  });
}
