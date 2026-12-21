import { describe, expect, it } from 'vitest';
import {
  findMembers, isZip, locatedDistricts, MAX_RESULTS, renderRepresentatives, renderResults, representatives, seatLabel, zipDistricts,
} from './member-search';
import type { ExploreSeat } from './screens.generated';

function seat(chamber: string, id: string, name: string | null, party = 'Democrat', candidate = 'H6MI12001'): ExploreSeat {
  return {
    chamber, seat: id, party, caucus: null, name, candidate_id: candidate,
    individual_itemized_cents: null, individual_unitemized_cents: null, aipac_earmark_cents: null,
    committee_contributions_cents: null, blocs: [], current_mark: null, career_mark: null,
  };
}

const SEATS = [
  seat('H', 'MI-12', 'Rashida Tlaib'),
  seat('H', 'MI-02', 'John Moolenaar', 'Republican'),
  seat('S', 'MI-S2', 'Elissa Slotkin'),
  seat('H', 'AK-AL', 'Nick Begich', 'Republican'),
  seat('H', 'TX-09', 'José Ramírez'),
  seat('H', 'OH-03', null),
];

describe('findMembers', () => {
  it('finds a member by any part of their name, ignoring case and accents', () => {
    expect(findMembers(SEATS, 'tlaib').map((s) => s.name)).toEqual(['Rashida Tlaib']);
    expect(findMembers(SEATS, 'jose ramirez').map((s) => s.name)).toEqual(['José Ramírez']);
  });

  it('lists a state delegation, senators first, from its code or its name', () => {
    const delegation = ['Elissa Slotkin', 'John Moolenaar', 'Rashida Tlaib'];
    expect(findMembers(SEATS, 'mi').map((s) => s.name)).toEqual(delegation);
    expect(findMembers(SEATS, 'Michigan').map((s) => s.name)).toEqual(delegation);
  });

  it('finds a House seat written several ways', () => {
    for (const query of ['MI-12', 'mi12', 'MI 12']) expect(findMembers(SEATS, query).map((s) => s.name)).toEqual(['Rashida Tlaib']);
    expect(findMembers(SEATS, 'MI-2').map((s) => s.name)).toEqual(['John Moolenaar']);
  });

  it('waits for two letters and leaves out vacant seats', () => {
    expect(findMembers(SEATS, 't')).toEqual([]);
    expect(findMembers(SEATS, 'oh')).toEqual([]);
  });
});

describe('renderResults', () => {
  it('links each member to their profile with party and seat', () => {
    const html = renderResults(findMembers(SEATS, 'tlaib'), 'tlaib');
    expect(html).toContain('href="/receipts/app/profile?id=H6MI12001"');
    expect(html).toContain('(D)');
    expect(html).toContain('House · Michigan 12');
  });

  it('says so when nothing matches, and how many more there are past the cap', () => {
    expect(renderResults([], 'zzz')).toContain('No member matches “zzz”');
    const many = Array.from({ length: MAX_RESULTS + 3 }, (_, i) => seat('H', `CA-${i}`, `Member ${i}`));
    expect(renderResults(many, 'member')).toContain('3 more');
  });
});

describe('seatLabel', () => {
  it('names at-large and Senate seats in words', () => {
    expect(seatLabel(SEATS[3])).toBe('House · Alaska at large');
    expect(seatLabel(SEATS[2])).toBe('Senate · Michigan');
  });
});

describe('ZIP and location lookup', () => {
  const DELEGATION = [
    seat('H', 'MI-11', 'Haley Stevens', 'Democrat', 'H8MI11001'),
    seat('H', 'MI-12', 'Rashida Tlaib'),
    seat('S', 'MI-S1', 'Gary Peters', 'Democrat', 'S8MI00001'),
    seat('S', 'MI-S2', 'Elissa Slotkin', 'Democrat', 'S4MI00002'),
    seat('S', 'OH-S1', 'Bernie Moreno', 'Republican', 'S4OH00001'),
  ];
  const files: Record<string, Record<string, string[]>> = { '/zip-districts/120/482.json': { '48220': ['MI-11'], '48221': ['MI-12', 'MI-11'] } };
  const fetcher = (async (url: string) => (url in files
    ? new Response(JSON.stringify(files[url]))
    : new Response('', { status: 404 }))) as unknown as typeof fetch;

  it('knows a ZIP code when it sees one', () => {
    expect(isZip('48220')).toBe(true);
    expect(isZip(' 48220 ')).toBe(true);
    expect(isZip('4822')).toBe(false);
    expect(isZip('MI-12')).toBe(false);
  });

  it('reads a ZIP from its three-digit file, and says null for a ZIP it lacks', async () => {
    expect(await zipDistricts(120, '48221', fetcher)).toEqual(['MI-12', 'MI-11']);
    expect(await zipDistricts(120, '48299', fetcher)).toBeNull();
    expect(await zipDistricts(120, '99501', fetcher)).toBeNull();
  });

  it('finds the House member for each district and the state senators', () => {
    const found = representatives(DELEGATION, ['MI-12', 'MI-11']);
    expect(found.house.map((s) => s.name)).toEqual(['Rashida Tlaib', 'Haley Stevens']);
    expect(found.senators.map((s) => s.name)).toEqual(['Gary Peters', 'Elissa Slotkin']);
  });

  it('asks the visitor to pick when a ZIP spans districts', () => {
    const html = renderRepresentatives(representatives(DELEGATION, ['MI-12', 'MI-11']), 'ZIP 48221');
    expect(html).toContain('ZIP 48221 spans 2 House districts. Pick the one you live in.');
    expect(html).toContain('ms-pick');
    expect(html).toContain('Your senators');
    const single = renderRepresentatives(representatives(DELEGATION, ['MI-11']), 'ZIP 48220');
    expect(single).not.toContain('spans');
    expect(single).toContain('Haley Stevens');
  });

  it('uses the geocoder district for this Congress, else the ZIP it found', async () => {
    expect(await locatedDistricts(120, { districts: { '120': 'MI-11' }, zip: '48221' }, fetcher))
      .toEqual({ districts: ['MI-11'], where: 'your location' });
    expect(await locatedDistricts(120, { districts: { '119': 'MI-12' }, zip: '48221' }, fetcher))
      .toEqual({ districts: ['MI-12', 'MI-11'], where: 'ZIP 48221, where you are' });
    expect(await locatedDistricts(120, { districts: {}, zip: null }, fetcher)).toBeNull();
  });

  it('says so when no member is found', () => {
    expect(renderRepresentatives({ house: [], senators: [] }, 'ZIP 00601')).toContain('No members found for ZIP 00601');
  });
});

it('matches an at-large ZIP to an at-large seat in the published screen', () => {
  const alaska = seat('H', 'AK-00', 'Alaska Placeholder');
  expect(representatives([alaska], ['AK-AL']).house).toEqual([alaska]);
  expect(seatLabel(alaska)).toBe('House · Alaska at large');
});
