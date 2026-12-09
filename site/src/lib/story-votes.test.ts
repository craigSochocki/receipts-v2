import { describe, expect, test } from 'vitest';
import type { SwipeBloc, SwipeCard } from './screens.generated';
import { clampPosition, renderCarousel } from './story-votes';

// Placeholder bills and counts, not real votes.
function card(key: string, blocs: SwipeBloc[], overrides: Partial<SwipeCard> = {}): SwipeCard {
  return {
    rank: 1, card_key: key, card_kind: 'passage', bill_key: '119-hr-9999', title: 'A Placeholder Act', short_title: null,
    summary_first_sentence: null, congressgov_url: 'https://example.test', chambers: 'both', margin_pct: 4,
    last_vote_date: '2026-01-07', reason: 'placeholder', amendment_purpose: null, rolls: [], funders: [], blocs,
    ...overrides,
  } as SwipeCard;
}

const blocs: SwipeBloc[] = [
  { group: 'none', yes: 1, no: 0, other: 0 },
  { group: 'aipac', yes: 3, no: 1, other: 0 },
];

describe('renderCarousel', () => {
  test('shows one bill with its groups in the story order', () => {
    const html = renderCarousel([card('a', blocs), card('b', blocs)], 0);
    expect(html).toContain('Bill 1 of 2');
    expect(html).toContain('A Placeholder Act');
    expect(html.indexOf('AIPAC') < html.indexOf('Nothing filed')).toBe(true);
    expect(html).toContain('3 yes · 1 no');
  });

  test('disables Back on the first bill and Next on the last', () => {
    const cards = [card('a', blocs), card('b', blocs)];
    expect(renderCarousel(cards, 0)).toContain('id="story-prev" disabled');
    expect(renderCarousel(cards, 1)).toContain('id="story-next" disabled');
  });

  test('says nothing without cards, and clamps the position', () => {
    expect(renderCarousel([], 0)).toBe('');
    expect(clampPosition([card('a', blocs)], 5)).toBe(0);
    expect(clampPosition([card('a', blocs), card('b', blocs)], -1)).toBe(0);
  });

  test('names an amendment card as one', () => {
    expect(renderCarousel([card('a', blocs, { card_kind: 'amendment' })], 0)).toContain('Amendment to A Placeholder Act');
  });
});
