import { describe, expect, test } from 'vitest';
import { nextCard, ratedCount, readRatings, renderCard, renderRound } from './app-swipe';
import type { SwipeCard } from './screens.generated';

// Placeholder cards, not real bills.
function card(rank: number, overrides: Partial<SwipeCard> = {}): SwipeCard {
  return {
    rank, card_key: `119-hr-${rank}`, card_kind: 'bill', bill_key: `119-hr-${rank}`, title: `Placeholder Act ${rank} (record)`,
    short_title: `Placeholder Act ${rank}`, summary_first_sentence: 'This bill changes a placeholder.',
    congressgov_url: 'https://www.congress.gov/bill/119th-congress/house-bill/1', chambers: 'both', margin_pct: 2,
    last_vote_date: '2026-03-01', reason: 'House voted 216 to 214; 2 funders lobbied on it', amendment_purpose: null,
    rolls: [], blocs: [], funders: [
      { client_name: 'A CORP', filing_count: 1, filings: [] }, { client_name: 'B CORP', filing_count: 1, filings: [] },
    ],
    ...overrides,
  };
}

describe('the rating cards', () => {
  test('a card names the bill, what it does, credited, and who lobbied without saying for or against', () => {
    const html = renderCard(card(1), 1, 5);
    expect(html).toContain('Bill 1 of 5');
    expect(html).toContain('<h2>Placeholder Act 1</h2>');
    expect(html).toContain('This bill changes a placeholder.');
    expect(html).toContain('Summary by the Congressional Research Service.');
    expect(html).toContain('Funders who lobbied on it: A CORP, B CORP.');
    expect(html).toContain('A filing shows who lobbied, not which side they took.');
    expect(html).toContain('data-rate="support"');
    expect(html).toContain('data-rate="oppose"');
    expect(html).toContain('data-rate="skip"');
  });

  test('a card with no summary says so, never blank', () => {
    expect(renderCard(card(1, { summary_first_sentence: null }), 1, 5)).toContain('No summary yet.');
  });

  test('an amendment card is named for its bill and shows the amendment purpose', () => {
    const html = renderCard(card(1, { card_kind: 'amendment', amendment_purpose: 'To add a placeholder.' }), 1, 5);
    expect(html).toContain('<h2>Amendment to Placeholder Act 1</h2>');
    expect(html).toContain('To add a placeholder.');
  });

  test('many funders are cut to three and counted', () => {
    const funders = ['A', 'B', 'C', 'D', 'E'].map((name) => ({ client_name: name, filing_count: 1, filings: [] }));
    expect(renderCard(card(1, { funders }), 1, 5)).toContain('A, B, C and 2 more');
  });

  test('a bill link is only an https one, and markup in a title is escaped', () => {
    const html = renderCard(card(1, { congressgov_url: 'javascript:alert(1)', short_title: '<b>x</b>' }), 1, 5);
    expect(html).not.toContain('javascript:');
    expect(html).toContain('&#60;b&#62;x&#60;/b&#62;');
  });
});

describe('ratings', () => {
  test('stored ratings are read, and anything else is dropped', () => {
    expect(readRatings('{"a":"support","b":"maybe","c":"skip"}')).toEqual({ a: 'support', c: 'skip' });
    expect(readRatings('not json')).toEqual({});
    expect(readRatings(null)).toEqual({});
    expect(readRatings('[1]')).toEqual({});
  });

  test('the next card is the first unrated one in rank order, and a skip counts as rated', () => {
    const cards = [card(1), card(2), card(3)];
    expect(nextCard(cards, {})?.card_key).toBe('119-hr-1');
    expect(nextCard(cards, { '119-hr-1': 'skip' })?.card_key).toBe('119-hr-2');
    expect(nextCard(cards, { '119-hr-1': 'skip', '119-hr-2': 'support', '119-hr-3': 'oppose' })).toBe(null);
    expect(ratedCount(cards, { '119-hr-1': 'skip', 'old-card': 'support' })).toBe(1);
  });

  test('a round shows each choice and offers more only while the list has more', () => {
    const cards = [card(1), card(2)];
    const html = renderRound(cards, { '119-hr-1': 'support' });
    expect(html).toContain('Placeholder Act 1');
    expect(html).toContain('Support');
    expect(html).toContain('id="swipe-more"');
    expect(renderRound(cards, { '119-hr-1': 'support', '119-hr-2': 'skip' })).not.toContain('swipe-more');
  });
});
