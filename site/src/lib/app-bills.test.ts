import { describe, expect, test } from 'vitest';
import { renderBills, renderUpcoming, UPCOMING_UNPUBLISHED } from './app-bills';
import type { RollCallsScreen, SwipeCard, UpcomingItem } from './screens.generated';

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
    const html = renderBills('decided', [card(2), card(1)], rolls, null, '2026-09-01');
    expect(html.indexOf('Act 1') < html.indexOf('Act 2')).toBe(true);
    expect(html).toContain('House 216–214 · Passed');
    expect(html).toContain('href="https://clerk.example/roll5"');
    expect(html).toContain('PLACEHOLDER CORP');
    expect(html).toContain('href="https://lda.gov/f/1"');
    expect(html).not.toContain('href="http://bad.example');
    expect(html).toContain('3 yes · 1 no');
  });

  test('decided says what is missing for Who got their way, and what to expect with no bills', () => {
    expect(renderBills('decided', [card(1)], rolls, null, '2026-09-01')).toContain('Poll support and each funder');
    expect(renderBills('decided', [], null, null, '2026-09-01')).toContain('No decided bills on the list yet');
  });

  test('a vote with no roll call file shows the tally without a link', () => {
    const html = renderBills('decided', [card(1)], null, null, '2026-09-01');
    expect(html).toContain('House 216–214');
    expect(html).not.toContain('roll call 5');
  });

  test('an amendment is named as one', () => {
    expect(renderBills('decided', [card(1, { card_kind: 'amendment' })], rolls, null, '2026-09-01')).toContain('Amendment to Act 1');
  });
});

// Placeholder schedule items, not real bills.
function item(overrides: Partial<UpcomingItem> = {}): UpcomingItem {
  return {
    week_date: '2026-08-31', category: 'suspension', legis_num: 'H.R. 9991', bill_key: '119-hr-9991', floor_text: 'Placeholder Act, as amended',
    source_url: 'https://docs.house.gov/billsthisweek/20260831/20260831.xml', title: 'To do a placeholder thing.', short_title: 'Placeholder Act',
    summary_first_sentence: 'This bill changes a placeholder.', sponsor_name: 'Pat Placeholder', sponsor_party: 'Democrat', sponsor_state: 'MI',
    cosponsor_count: 1, latest_action: 'Reported by committee.', latest_action_on: '2026-08-20', congressgov_url: 'https://www.congress.gov/bill/1',
    ...overrides,
  };
}

const upcoming = (items: UpcomingItem[], last: string | null = '2026-08-31') =>
  ({ schema: 'upcoming/1' as const, filed_thru: last, items });

describe('the Upcoming view', () => {
  test('lists each scheduled bill with its title, summary, sponsor and sources', () => {
    const html = renderBills('upcoming', [card(1)], rolls, upcoming([item()]), '2026-09-01');
    for (const text of ['Week of 08/31/2026', 'Placeholder Act', 'H.R. 9991', 'This bill changes a placeholder.',
      'Sponsor: Pat Placeholder (D-MI) · 1 cosponsor<', 'two-thirds', 'Latest action, 08/20/2026: Reported by committee.',
      'href="https://www.congress.gov/bill/1"', 'href="https://docs.house.gov/billsthisweek/20260831/20260831.xml"']) {
      expect(html).toContain(text);
    }
    expect(html).not.toContain('Act 1');
  });

  test('an item that is not one bill shows the words the House printed and no made-up details', () => {
    const html = renderUpcoming(upcoming([item({
      bill_key: null, legis_num: 'Senate Amendment to H.R. 9993', title: null, short_title: null, summary_first_sentence: null,
      sponsor_name: null, sponsor_party: null, sponsor_state: null, cosponsor_count: null, latest_action: null,
      latest_action_on: null, congressgov_url: null,
    })]), '2026-09-01');
    expect(html).toContain('Placeholder Act, as amended');
    expect(html).not.toContain('Sponsor');
    expect(html).not.toContain('Congress.gov');
    expect(html).not.toContain('No official summary');
  });

  test('says plainly when nothing is scheduled, and names the last week posted', () => {
    const html = renderUpcoming(upcoming([]), '2026-09-08');
    expect(html).toContain('No House votes are scheduled right now.');
    expect(html).toContain('began 08/31/2026');
    expect(renderUpcoming(upcoming([], null), '2026-09-08')).not.toContain('The last week');
  });

  test('a week shows through its Sunday and not after, even from an old file', () => {
    expect(renderUpcoming(upcoming([item()]), '2026-09-06')).toContain('Placeholder Act');
    expect(renderUpcoming(upcoming([item()]), '2026-09-07')).toContain('No House votes are scheduled');
  });

  test('a file that is not there is not reported as an empty schedule', () => {
    const html = renderUpcoming(null, '2026-09-01');
    expect(html).toContain(UPCOMING_UNPUBLISHED);
    expect(html).not.toContain('No House votes');
  });
});
