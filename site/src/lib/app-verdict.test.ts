import { describe, expect, test } from 'vitest';
import { findPicks, pickable, picksForDistricts, positionOn, reasonsFor, renderChoices, renderMemberStep, renderResult, scoreOf } from './app-verdict';
import type { ExplainerEntries } from './app-swipe';
import type { MemberVotesScreen, SwipeCard } from './screens.generated';
import type { Dot } from './story';

// Placeholder bills, members and votes, not real records.
function card(key: string, rolls: { roll: string; chamber: string }[]): SwipeCard {
  return {
    rank: 1, card_key: key, card_kind: 'bill', bill_key: key, title: `Act ${key}`, short_title: `Act ${key}`,
    summary_first_sentence: null, congressgov_url: 'https://example.test', issue: null, chambers: 'both', margin_pct: 1,
    last_vote_date: '2026-01-01', reason: 'r', amendment_purpose: null, amendment_key: null, funders: [], blocs: [],
    rolls: rolls.map((item) => ({ ...item, kind: 'passage', yea: 1, nay: 1 })),
  } as SwipeCard;
}

const votes: MemberVotesScreen = {
  schema: 'member-votes/1', candidate_id: 'H0XX00001', bioguide_id: 'X000001', filed_thru: null, procedural: [], funding: null,
  votes: [
    { roll: '119-2-H-1', position: 'yes' }, { roll: '119-2-H-2', position: 'no' },
    { roll: '119-2-H-3', position: 'not_voting' }, { roll: '119-2-S-4', position: 'yes' },
  ],
};
const cards = [
  card('a', [{ roll: '119-2-H-1', chamber: 'H' }]),
  card('b', [{ roll: '119-2-H-2', chamber: 'H' }]),
  card('c', [{ roll: '119-2-H-3', chamber: 'H' }]),
  card('d', [{ roll: '119-2-S-4', chamber: 'S' }]),
  card('e', [{ roll: '119-2-H-9', chamber: 'H' }]),
];
const pick = { candidate_id: 'H0XX00001', name: 'Alex Placeholder', seat: 'XX-01', chamber: 'H' as const, party: 'Democrat', mark: 'not_clean', aipac_cents: 5_000_00 };

describe('the match', () => {
  test('support matches yes and oppose matches no', () => {
    const reasons = reasonsFor(cards, { a: 'support', b: 'oppose' }, votes, 'H');
    expect(reasons.map((reason) => reason.match)).toEqual([true, true]);
    expect(scoreOf(reasons)).toEqual({ matches: 2, counted: 2, percent: 100 });
  });

  test('a crossed rating does not match, and the percent is whole', () => {
    const score = scoreOf(reasonsFor(cards, { a: 'oppose', b: 'oppose' }, votes, 'H'));
    expect(score).toEqual({ matches: 1, counted: 2, percent: 50 });
  });

  test('skips, absences and bills with no vote in the member\'s chamber are left out', () => {
    const reasons = reasonsFor(cards, { a: 'skip', c: 'support', d: 'support', e: 'support' }, votes, 'H');
    expect(reasons.map((reason) => reason.match)).toEqual([null, null, null, null]);
    expect(scoreOf(reasons)).toEqual({ matches: 0, counted: 0, percent: null });
    expect(positionOn(cards[3], votes, 'H')).toBe(null);
    expect(positionOn(cards[3], votes, 'S')).toBe('yes');
  });

  test('the result says so without a score, and shows each reason', () => {
    const html = renderResult(pick, reasonsFor(cards, { c: 'support' }, votes, 'H'));
    expect(html).toContain('no match score');
    expect(html).toContain('did not vote');
    expect(renderResult(pick, reasonsFor(cards, { a: 'support' }, votes, 'H'))).toContain('Matches you: 100%');
  });

  test("links the member's full record to their profile", () => {
    const html = renderResult(pick, reasonsFor(cards, {}, votes, 'H'));
    expect(html).toContain(`href="/receipts/app/profile?id=${pick.candidate_id}"`);
  });
});

describe('the plain-English line in the reasons', () => {
  const entries: ExplainerEntries = {
    a: {
      status: 'published', plain_english: 'In plain words.', if_it_passes: 'If it passes: it takes effect.',
      short_line: 'Act a, in plain words.', source: 'CRS summary', source_hash: 'a'.repeat(64),
    },
    b: { status: 'held', source_hash: 'b'.repeat(64) },
  };

  test('a reason row carries the short line above the rating line, published only', () => {
    const html = renderResult(pick, reasonsFor(cards, { a: 'support', b: 'oppose' }, votes, 'H'), entries);
    expect(html).toContain('Act a, in plain words.');
    expect(html.indexOf('Act a, in plain words.')).toBeLessThan(html.indexOf('You supported'));
    expect(html.split('in plain words.')).toHaveLength(2);
  });

  test('without the screen the result is unchanged', () => {
    const reasons = reasonsFor(cards, { a: 'support' }, votes, 'H');
    expect(renderResult(pick, reasons, null)).toBe(renderResult(pick, reasons));
  });
});

describe('the header and why line', () => {
  test('names the party and seat, and puts the why sentence under the stamp', () => {
    const html = renderResult(pick, reasonsFor(cards, { a: 'support' }, votes, 'H'));
    expect(html).toContain('Democrat · House XX-01');
    expect(html).toContain('pd pd-D');
    expect(html.indexOf('Matches you: 100%')).toBeLessThan(html.indexOf('class="why"'));
    expect(html).toContain('<b>Earned it:</b>');
    expect(html).toContain("AIPAC's PAC this cycle");
  });
});

describe('the picker', () => {
  const dots = [
    { chamber: 'H', seat: { seat: 'XX-01', party: 'Democrat', name: 'Alex Placeholder', candidate_id: 'H0XX00001' }, money: null },
    { chamber: 'S', seat: { seat: 'XX', party: 'Republican', name: 'Sam Placeholder', candidate_id: 'S0XX00002' }, money: null },
    { chamber: 'H', seat: { seat: 'XX-02', party: null, name: null, candidate_id: null }, money: null },
  ] as unknown as Dot[];

  test('lists sworn members and finds them by name', () => {
    expect(pickable(dots).map((item) => item.name)).toEqual(['Alex Placeholder', 'Sam Placeholder']);
    expect(findPicks(pickable(dots), 'sam').map((item) => item.name)).toEqual(['Sam Placeholder']);
    expect(findPicks(pickable(dots), 'a')).toEqual([]);
  });

  test('says when no one matches', () => {
    expect(renderChoices([], 'zzz')).toContain('No member by that name');
    expect(renderChoices(pickable(dots), 'placeholder')).toContain('data-member="H0XX00001"');
  });

  test('a ZIP’s districts name the House member for each, then the state’s senators', () => {
    const picks = pickable(dots);
    expect(picksForDistricts(picks, ['XX-01']).map((item) => item.name)).toEqual(['Alex Placeholder', 'Sam Placeholder']);
    expect(picksForDistricts(picks, ['XX-02'])).toEqual([picks[1]]);
    expect(picksForDistricts(picks, ['YY-01'])).toEqual([]);
  });

  test('an at-large district matches the 00 seat, and the member step offers name, ZIP and skip', () => {
    const atLarge = [{ candidate_id: 'H0XX00009', name: 'Jo Placeholder', seat: 'XX-00', chamber: 'H' as const, party: null, mark: null, aipac_cents: null }];
    expect(picksForDistricts(atLarge, ['XX-AL']).map((item) => item.name)).toEqual(['Jo Placeholder']);
    const step = renderMemberStep();
    expect(step).toContain('id="member-search"');
    expect(step).toContain('id="member-zip"');
    expect(step).toContain('id="member-skip"');
  });
});
