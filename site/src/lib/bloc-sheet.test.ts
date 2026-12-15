import { describe, expect, test } from 'vitest';
import { BLOC_SHEET_SHOWN, blocSheet, renderBlocButtons, takers } from './bloc-sheet';
import type { ExploreSeat, SeatLine } from './screens.generated';
import type { Dot } from './story';

// Placeholder seats, not real filings.
function dot(name: string, id: string | null, blocs: [string, number][]): Dot {
  const seat: SeatLine = {
    seat: 'XX-01', party: 'Democrat', caucus: null, name, candidate_id: id, basis: 'called',
    money_matched: false, current_mark: null, current_years: null, career_mark: null,
  };
  const money: ExploreSeat = {
    chamber: 'H', seat: 'XX-01', party: 'Democrat', caucus: null, name, candidate_id: id,
    individual_itemized_cents: 1, individual_unitemized_cents: null, aipac_earmark_cents: null, committee_contributions_cents: null,
    blocs: blocs.map(([bloc, cents]) => ({ bloc, rule: 'placeholder', amount_cents: cents, contribution_count: 2 })),
    current_mark: null, career_mark: null,
  };
  return { chamber: 'H', seat, money };
}

describe('takers', () => {
  test('lists only members with the bloc, most money first', () => {
    const dots = [dot('Low', 'A', [['aipac', 100]]), dot('None', 'B', []), dot('High', 'C', [['aipac', 900]])];
    expect(takers(dots, 'aipac').map((t) => t.dot.seat.name)).toEqual(['High', 'Low']);
  });
});

describe('blocSheet', () => {
  test('links members with an id to their page and shows the amount', () => {
    const { title, html } = blocSheet([dot('Pat', 'C001', [['aipac', 250_000]])], 'aipac');
    expect(title).toBe('AIPAC');
    expect(html.includes('href="/receipts/app/profile?id=C001"')).toBe(true);
    expect(html.includes('$2,500')).toBe(true);
  });
  test('says so when nobody took from the bloc', () => {
    expect(blocSheet([dot('Pat', null, [])], 'aipac').html.includes('No member')).toBe(true);
  });
  test('caps the list and says how many there are', () => {
    const many = Array.from({ length: BLOC_SHEET_SHOWN + 3 }, (_, i) => dot(`M${i}`, `C${i}`, [['aipac', 100 + i]]));
    const { html } = blocSheet(many, 'aipac');
    expect(html.split('class="lr"').length - 1).toBe(BLOC_SHEET_SHOWN);
    expect(html.includes(`Top ${BLOC_SHEET_SHOWN} of ${BLOC_SHEET_SHOWN + 3}`)).toBe(true);
  });
});

test('renderBlocButtons has a button per sheet bloc', () => {
  expect(renderBlocButtons().includes('data-bloc="corporate_pac"')).toBe(true);
});
