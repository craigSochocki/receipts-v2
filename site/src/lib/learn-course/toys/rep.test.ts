import { describe, expect, it } from 'vitest';
import type { CongressLine, SeatLine } from '../../screens.generated';
import { HEMI, chambers, repPick } from '../pictures';
import { choiceLabel, findDistricts, foundLine, houseSeats, pickDistrict } from './rep';
import { REP_PICTURES } from './rep-pictures';

const seat = (id: string, name: string | null): SeatLine => ({
  seat: id, party: null, caucus: null, name, candidate_id: null, basis: 'sworn', money_matched: false,
  current_mark: null, current_years: null, career_mark: null,
});
// Placeholder names, in seating order rather than by state.
const HOUSE = [seat('NY-12', 'Placeholder One'), seat('IL-07', 'Placeholder Two'), seat('AK-00', 'Placeholder Three'), seat('IL-05', null)];
const line = (congress: number, chamber: string, seats: SeatLine[]): CongressLine => ({ congress, chamber, seats, figures: [] });

const files: Record<string, unknown> = {
  '/zip-districts/120/100.json': { '10001': ['NY-12'] },
  '/zip-districts/120/606.json': { '60614': ['IL-05', 'IL-07'] },
};
const fetcher = (async (url: string) =>
  url in files ? new Response(JSON.stringify(files[url])) : new Response('', { status: 404 })) as unknown as typeof fetch;

describe('find your rep', () => {
  it('reads real districts for a ZIP, and none for a ZIP the files lack', async () => {
    expect(await findDistricts('10001', fetcher)).toEqual(['NY-12']);
    expect(await findDistricts(' 60614 ', fetcher)).toEqual(['IL-05', 'IL-07']);
    expect(await findDistricts('00000', fetcher)).toEqual([]);
  });

  it('throws when the file fails to load, so a failure never reads as "not found"', async () => {
    const down = (async () => new Response('', { status: 500 })) as unknown as typeof fetch;
    await expect(findDistricts('10001', down)).rejects.toThrow();
  });

  it('uses the House of the Congress the ZIP files cover', () => {
    expect(houseSeats([line(119, 'H', []), line(120, 'S', []), line(120, 'H', HOUSE)])).toBe(HOUSE);
    expect(() => houseSeats([line(119, 'H', HOUSE)])).toThrow();
  });

  it('lights the district\'s own place in the seating order', () => {
    expect(pickDistrict(HOUSE, '60614', 'IL-07')).toEqual({ zip: '60614', district: 'IL-07', name: 'Placeholder Two', repIdx: 1, st: 'IL' });
    expect(pickDistrict(HOUSE, '99501', 'AK-AL')).toMatchObject({ district: 'AK-AL', repIdx: 2, st: 'AK' });
  });

  it('names the rep, and says so when a seat has no member', () => {
    expect(foundLine(pickDistrict(HOUSE, '10001', 'NY-12'))).toBe('Found your rep in the 120th Congress: Placeholder One (NY-12). Your 2 senators from NY are lit too. Keep scrolling.');
    expect(foundLine(pickDistrict(HOUSE, '60614', 'IL-05'))).toBe('Found your seat, IL-05, but no member is listed for it yet. Your 2 senators from IL are lit too. Keep scrolling.');
  });

  it('lights nothing for DC and Puerto Rico, which have no voting member', () => {
    for (const st of ['DC', 'PR']) {
      const s = pickDistrict(HOUSE, '20001', `${st}-AL`);
      expect(s.repIdx).toBeNull();
      expect(foundLine(s)).toContain('can’t vote on final passage of bills');
      expect(REP_PICTURES[105]({ phase: 0, toys: { rep: s } }).svg).not.toContain('var(--you)');
    }
  });

  it('refuses a district the seat list does not hold', () => {
    expect(() => pickDistrict(HOUSE, '94110', 'CA-11')).toThrow();
  });

  it('labels each choice of a split ZIP with its member', () => {
    expect(choiceLabel(HOUSE, 'IL-07')).toBe('IL-07 · Placeholder Two');
    expect(choiceLabel(HOUSE, 'IL-05')).toBe('IL-05');
  });

  it('ignores the sample dot an earlier version saved', () => {
    expect(repPick({ rep: { zip: '10001', repIdx: 431, st: 'NY' } })).toEqual({ repIdx: null, st: null });
  });

  it('draws the picked seat, and only it, in your color', () => {
    const svg = chambers('r', repPick({ rep: pickDistrict(HOUSE, '60614', 'IL-07') }));
    const lit = [...svg.matchAll(/data-k='(hs\d+)'[^>]*var\(--you\)/g)].map((m) => m[1]);
    expect(lit).toEqual(['hs1']);
    expect(HEMI).toHaveLength(435);
  });
});
