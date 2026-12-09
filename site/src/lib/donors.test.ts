import { describe, expect, test } from 'vitest';
import { type DonorIndexScreen, donorRows, HUB_SPOKES, renderDonor, renderHub, seatsById, spokeRadius } from './donors';
import type { DonorScreen, SeatLine } from './screens.generated';
import type { Dot } from './story';

// Placeholder donors and seats, not real filings.
function line(id: string, given: number, blocs: string[] = []) {
  return {
    committee_id: id, name: `Placeholder PAC ${id}`, given_cents: given, recipient_count: 2,
    blocs: blocs.map((bloc) => ({ bloc, rule: 'placeholder' })),
  };
}

const index: DonorIndexScreen = {
  schema: 'donors/1', filed_thru: '2026-11-30', donor_count: 900,
  donors: [line('C00000001', 500000, ['aipac']), line('C00000002', 300000, ['corporate_pac']), line('C00000003', 1000)],
};

function seat(candidate: string, party: string): Dot {
  const seatLine: SeatLine = {
    seat: 'XX-01', party, caucus: null, name: 'Placeholder', candidate_id: candidate, basis: 'called',
    money_matched: true, current_mark: null, current_years: null, career_mark: null,
  };
  return { chamber: 'H', seat: seatLine, money: null };
}

const donor: DonorScreen = {
  schema: 'donor/1', committee_id: 'C00000001', name: 'Placeholder PAC', blocs: [{ bloc: 'aipac', rule: 'placeholder' }],
  filed_thru: '2026-11-30', figures: [{ key: 'given_cents', label: 'Given', value: 500000 }],
  recipients: [
    { candidate_id: 'H6XX01001', display_name: 'Seat Holder', amount_cents: 400000, contribution_count: 2 },
    { candidate_id: 'H6XX09009', display_name: 'Lost Race', amount_cents: 100000, contribution_count: 1 },
  ],
};

const seats = seatsById([seat('H6XX01001', 'Democrat')]);

describe('the donor list', () => {
  test('ranks donors with their bloc tags and offers more when some are hidden', () => {
    const html = donorRows(index, 2);
    expect(html).toContain('<span class="rank">1</span><span>Placeholder PAC C00000001&nbsp;›</span>');
    expect(html).toContain("AIPAC&#39;s PAC · gave to 2 candidates");
    expect(html).toContain('Corporate PAC · gave to 2 candidates');
    expect(html).not.toContain('C00000003 ›');
    expect(html).toContain('Show 1 more of 3');
    expect(html).toContain('of 900 that gave');
  });
});

describe('a donor hub', () => {
  test('sizes spokes by area and caps the largest', () => {
    expect(spokeRadius(400000, 400000)).toBe(7);
    expect(spokeRadius(100000, 400000)).toBe(3.5);
    expect(spokeRadius(1, 400000)).toBe(1.5);
  });

  test('colors seat holders by party and leaves everyone else an outline', () => {
    const hub = renderHub(donor, seats);
    expect(hub.match(/<circle/g)).toHaveLength(2);
    expect(hub).toContain('class="seat-dem"');
    expect(hub).toContain('class="seat-empty"');
  });

  test(`draws at most ${HUB_SPOKES} spokes`, () => {
    const many = { ...donor, recipients: Array.from({ length: 40 }, (_, i) => ({ ...donor.recipients[0], candidate_id: `H${i}` })) };
    expect(renderHub(many, seats).match(/<circle/g)).toHaveLength(HUB_SPOKES);
  });

  test('lists every recipient with its seat, linked to its member page', () => {
    const html = renderDonor(donor, seats);
    expect(html).toContain('href="/receipts/app/member?id=H6XX01001"');
    expect(html).toContain('House · XX-01 · Democrat · 2 gifts');
    expect(html).toContain('No seat in the 120th Congress · 1 gift');
    expect(html).not.toContain('donor-all');
  });
});
