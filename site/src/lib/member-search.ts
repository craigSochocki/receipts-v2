// Member search in the header (Dec 17, Craig picked "Header search"): a search button on every app page opens the
// bottom sheet, where a visitor finds any member by name, state or seat, or their own House member and senators by
// ZIP code or location. A ZIP split between districts shows each House member to pick from (Dec 6 verdict design).

import { districtChoices, districtId, isZip, zipDistricts } from './zip-lookup';
export { isZip, zipDistricts } from './zip-lookup';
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
  const district = districtId(seat.seat).slice(3);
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
  const bySeatId = seated.filter((seat) => seat.chamber === 'H' && districtId(seat.seat) === districtId(seatId));
  if (bySeatId.length > 0) return bySeatId;
  const words = wanted.split(/\s+/);
  return seated.filter((seat) => words.every((word) => fold(seat.name ?? '').includes(word))).sort(bySeat);
}

function partyLetter(party: string | null): string {
  if (party === 'Democrat') return 'D';
  if (party === 'Republican') return 'R';
  return party === null ? '' : 'I';
}

function memberRow(seat: ExploreSeat): string {
  const party = partyLetter(seat.party);
  const inner = `<span class="ms-name">${escapeHtml(seat.name ?? '')}${party ? ` <span class="mut">(${party})</span>` : ''}</span>` +
    `<span class="xs mut">${escapeHtml(seatLabel(seat))}</span>`;
  return seat.candidate_id === null
    ? `<li><div class="ms-row">${inner}</div></li>`
    : `<li><a class="ms-row" href="/receipts/app/profile?id=${encodeURIComponent(seat.candidate_id)}">${inner}</a></li>`;
}

export function renderResults(found: ExploreSeat[], query: string): string {
  if (fold(query).length < 2) return '';
  if (found.length === 0) return `<p class="sm mut">No member matches “${escapeHtml(query.trim())}”. Try a last name or a state.</p>`;
  const rows = found.slice(0, MAX_RESULTS).map(memberRow);
  const more = found.length > MAX_RESULTS ? `<p class="xs mut">${found.length - MAX_RESULTS} more. Add a word to narrow it.</p>` : '';
  return `<ul class="ms-results">${rows.join('')}</ul>${more}`;
}

export interface Representatives {
  house: ExploreSeat[]; // one, or each district a split ZIP touches, largest share first
  senators: ExploreSeat[];
}

// The House member for each district, then the state's two senators.
export function representatives(seats: ExploreSeat[], districts: string[]): Representatives {
  const house = districts
    .map((district) => seats.find((seat) => seat.chamber === 'H' && districtId(seat.seat) === districtId(district) && seat.name !== null))
    .filter((seat): seat is ExploreSeat => seat !== undefined);
  const states = new Set(districts.map((district) => district.slice(0, 2)));
  const senators = seats.filter((seat) => seat.chamber === 'S' && states.has(stateOf(seat)) && seat.name !== null).sort(bySeat);
  return { house, senators };
}

export function renderRepresentatives(found: Representatives, where: string): string {
  if (found.house.length === 0 && found.senators.length === 0) {
    return `<p class="sm mut">No members found for ${escapeHtml(where)}. Try a name or a state.</p>`;
  }
  const split = found.house.length > 1;
  const house = split
    ? `<p class="ms-head">Your House member</p><p class="sm mut ms-note">${escapeHtml(where)} spans ${found.house.length} House districts. Pick the one you live in.</p>` +
      `<ul class="ms-results ms-pick">${found.house.map(memberRow).join('')}</ul>`
    : found.house.length === 1
      ? `<p class="ms-head">Your House member</p><ul class="ms-results">${memberRow(found.house[0])}</ul>`
      : '';
  const senate = found.senators.length > 0
    ? `<p class="ms-head">Your senators</p><ul class="ms-results">${found.senators.map(memberRow).join('')}</ul>`
    : '';
  return `<p class="xs mut">For ${escapeHtml(where)}</p>${house}${senate}`;
}

interface Located {
  districts: Record<string, string>;
  zip: string | null;
}

// The district the Census geocoder names for this Congress, else the ZIP code it names, looked up in our files.
export async function locatedDistricts(
  congress: number,
  found: Located,
  fetcher: typeof fetch = fetch,
): Promise<{ districts: string[]; where: string } | null> {
  const district = found.districts[String(congress)];
  if (district !== undefined) return { districts: [district], where: 'your location' };
  if (found.zip === null) return null;
  const districts = await zipDistricts(congress, found.zip, fetcher);
  return districts === null ? null : { districts, where: `ZIP ${found.zip}, where you are` };
}

const SHEET_BODY = '<button type="button" class="ms-locate" id="ms-locate">' +
  '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4" /><path d="M12 2v4M12 18v4M2 12h4M18 12h4" /></svg>' +
  'Use my location</button>' +
  '<label class="ms-label" for="ms-query">Or a ZIP code, name, state or district</label>' +
  '<input id="ms-query" class="ms-input" type="search" autocomplete="postal-code" enterkeyhint="search" placeholder="48220, Tlaib or MI-12" />' +
  '<div id="ms-results" aria-live="polite"></div>';

const NO_LOAD = '<p class="sm mut">The member list didn’t load. Check your connection and try again.</p>';
const NOT_FOUND = '<p class="sm mut">We couldn’t place you in a district. Enter your ZIP code instead.</p>';

function position(): Promise<GeolocationPosition> {
  return new Promise((resolve, reject) => navigator.geolocation.getCurrentPosition(resolve, reject, {
    enableHighAccuracy: false, timeout: 10_000, maximumAge: 600_000,
  }));
}

export function initMemberSearch(button: HTMLElement, doc: Document = document): void {
  let explore: Promise<ExploreScreen> | null = null;
  const load = () => (explore ??= loadScreen<ExploreScreen>('explore.json').then(
    ({ screen }) => screen,
    (error) => { explore = null; throw error; },
  ));

  button.addEventListener('click', () => {
    load().catch(() => {});
    openSheet('Find a member', SHEET_BODY, doc);
    const input = doc.getElementById('ms-query') as HTMLInputElement;
    const locate = doc.getElementById('ms-locate') as HTMLButtonElement;
    const results = doc.getElementById('ms-results') as HTMLElement;
    input.focus();

    const show = async (districts: string[] | null, where: string) => {
      const { seats } = await load();
      if (!districts?.length) {
        return `<p class="sm mut">No district found for ${escapeHtml(where)}. Try a name or state.</p>`;
      }
      const found = representatives(seats, districts);
      const crossesStates = districts.some((id) => id.slice(0, 2) !== districts[0].slice(0, 2));
      if (districts.length > 1 && (crossesStates || found.house.length !== districts.length)) {
        return districtChoices(seats, districts, where);
      }
      return renderRepresentatives(found, where);
    };

    results.addEventListener('click', async (event) => {
      const district = (event.target as HTMLElement).closest<HTMLElement>('[data-district]')?.dataset.district;
      if (district) results.innerHTML = await show([district], district);
    });

    input.addEventListener('input', async () => {
      const query = input.value;
      try {
        const screen = await load();
        const html = isZip(query)
          ? await show(await zipDistricts(screen.congress, query.trim()), `ZIP ${query.trim()}`)
          : renderResults(findMembers(screen.seats, query), query);
        if (input.value === query) results.innerHTML = html;
      } catch {
        if (input.value === query) results.innerHTML = NO_LOAD;
      }
    });

    locate.addEventListener('click', async () => {
      if (!('geolocation' in navigator)) {
        results.innerHTML = NOT_FOUND;
        return;
      }
      locate.disabled = true;
      results.innerHTML = '<p class="sm mut">Finding your district…</p>';
      try {
        const { coords } = await position();
        const response = await fetch(`/api/district?lat=${coords.latitude}&lon=${coords.longitude}`);
        if (!response.ok) throw new Error(`district: ${response.status}`);
        const { congress } = await load();
        const found = await locatedDistricts(congress, (await response.json()) as Located);
        results.innerHTML = found === null ? NOT_FOUND : await show(found.districts, found.where);
      } catch (error) {
        const denied = typeof GeolocationPositionError !== 'undefined' && error instanceof GeolocationPositionError &&
          error.code === error.PERMISSION_DENIED;
        results.innerHTML = denied
          ? '<p class="sm mut">Location is off for this site. Enter your ZIP code instead.</p>'
          : NOT_FOUND;
        input.focus();
      } finally {
        locate.disabled = false;
      }
    });
  });
}
