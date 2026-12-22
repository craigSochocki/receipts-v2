// Find your rep (step 105): a ZIP code's real House districts, from the files the verdict page and member search
// read, and the district's place in the published seating order, which is the dot that lights.
import type { CongressLine, SeatLine } from '../../screens.generated';
import { STORY_CONGRESS } from '../../story';
import { districtId, zipDistricts } from '../../zip-lookup';

export interface RepState {
  zip: string | null;
  district: string | null;
  name: string | null;
  repIdx: number | null; // the seat's place in seating order; null for DC and Puerto Rico
  st: string | null;
}

export const START: RepState = { zip: null, district: null, name: null, repIdx: null, st: null };

// The ZIP files cover these two, but their delegates hold none of the 435 voting seats.
const NON_VOTING: Record<string, string> = { DC: 'DC', PR: 'Puerto Rico' };

// Every district a ZIP touches; none when the files don't have it. Throws when they can't load.
export async function findDistricts(zip: string, fetcher: typeof fetch = fetch): Promise<string[]> {
  return (await zipDistricts(STORY_CONGRESS, zip, fetcher)) ?? [];
}

export function houseSeats(congresses: CongressLine[]): SeatLine[] {
  const house = congresses.find((line) => line.congress === STORY_CONGRESS && line.chamber === 'H');
  if (house === undefined) throw new Error(`No House seats for the ${STORY_CONGRESS}th Congress`);
  return house.seats;
}

const seatIndex = (house: SeatLine[], district: string) => house.findIndex((seat) => districtId(seat.seat) === district);

export function pickDistrict(house: SeatLine[], zip: string, district: string): RepState {
  const st = district.slice(0, 2);
  if (st in NON_VOTING) return { zip, district, name: null, repIdx: null, st };
  const repIdx = seatIndex(house, district);
  if (repIdx === -1) throw new Error(`${district} is not in the seat list`);
  return { zip, district, name: house[repIdx].name, repIdx, st };
}

export function choiceLabel(house: SeatLine[], district: string): string {
  const name = house[seatIndex(house, district)]?.name;
  return name ? `${district} · ${name}` : district;
}

export function foundLine(s: RepState): string {
  if (!s.district || !s.st) return '';
  const place = NON_VOTING[s.st];
  if (place) return `${place} elects a House delegate who can’t vote on final passage of bills, and has no senators, so no dot lights. Keep scrolling.`;
  const rep = s.name
    ? `Found your rep in the ${STORY_CONGRESS}th Congress: ${s.name} (${s.district}).`
    : `Found your seat, ${s.district}, but no member is listed for it yet.`;
  return `${rep} Your 2 senators from ${s.st} are lit too. Keep scrolling.`;
}
