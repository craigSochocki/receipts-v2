import { describe, expect, test } from 'vitest';
import { renderBills, UPCOMING_EMPTY } from './app-bills';
import type { RollCallsScreen, SwipeCard } from './screens.generated';

// Placeholder bills and votes, not real records.
function card(rank: number, overrides: Partial<SwipeCard> = {}): SwipeCard {
  return {
    rank, card_key: `119-hr-${rank}`, card_kind: 'bill', bill_key: `119-hr-${rank}`, title: `Act ${rank} (record)`, short_title: `Act ${rank}`,
    summary_first_sentence: 'This bill changes a placeholder.', congressgov_url: 'https://www.congress.gov/bill/1', chambers: 'house', margin_pct: 1,
    last_vote_date: '2026-03-01', reason: 'r', amendment_purpose: null,
    rolls: [{ roll: '119-2-H-5', chamber: 'H', kind: 'passage', yea: 216, nay: 214 }],
    funders: [{ client_name: 'PLACEHOLDER CORP', filing_count: 1, filings: ['https://lda.gov/f/1', 'http://bad.example/f'] }],
    blocs: [{ group: 'aipac', yes: 3, no: 1, other: 0 }],
    ...overrides,
  } as SwipeCard;
}

const rolls = {
  schema: 'roll-calls/1',
  roll_calls: [{ roll: '119-2-H-5', roll_number: 5, result: 'Passed', source_url: 'https://clerk.example/roll5', chamber: 'H' }],
} as unknown as RollCallsScreen;

describe('the Bills tab', () => {
  test('decided lists each bill in rank order with its votes, funders and groups', () => {
    const html = renderBills('decided', [card(2), card(1)], rolls);
    expect(html.indexOf('Act 1') < html.indexOf('Act 2')).toBe(true);
    expect(html).toContain('House 216–214 · Passed');
    expect(html).toContain('href="https://clerk.example/roll5"');
    expect(html).toContain('PLACEHOLDER CORP');
    expect(html).toContain('href="https://lda.gov/f/1"');
    expect(html).not.toContain('href="http://bad.example');
    expect(html).toContain('3 yes · 1 no');
  });

  test('decided says what is missing for Who got their way, and what to expect with no bills', () => {
    expect(renderBills('decided', [card(1)], rolls)).toContain('Poll support and each funder');
    expect(renderBills('decided', [], null)).toContain('No decided bills on the list yet');
  });

  test('a vote with no roll call file shows the tally without a link', () => {
    const html = renderBills('decided', [card(1)], null);
    expect(html).toContain('House 216–214');
    expect(html).not.toContain('roll call 5');
  });

  test('upcoming says forecasts are not in the record yet and guesses nothing', () => {
    expect(renderBills('upcoming', [card(1)], rolls)).toContain(UPCOMING_EMPTY);
    expect(renderBills('upcoming', [card(1)], rolls)).not.toContain('Act 1');
  });

  test('an amendment is named as one', () => {
    expect(renderBills('decided', [card(1, { card_kind: 'amendment' })], rolls)).toContain('Amendment to Act 1');
  });
});
