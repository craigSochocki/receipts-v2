import { describe, expect, test } from 'vitest';
import { findPicks, pickable, picksForDistricts, positionOn, reasonsFor, renderChoices, renderMemberStep, renderResult, scorecard } from './app-verdict';
import type { ExplainerEntries } from './app-swipe';
import type { Ratings } from './app-swipe';
import { defaultDials } from './verdict-dials';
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
const pick = { candidate_id: 'H0XX00001', name: 'Alex Placeholder', seat: 'XX-01', chamber: 'H' as const, party: 'Democrat' };
const scored = (ratings: Ratings, file: MemberVotesScreen = votes, dials = defaultDials()) => scorecard(cards, ratings, file, 'H', dials);


describe('the match', () => {
  test('support matches yes and oppose matches no', () => {
    const reasons = reasonsFor(cards, { a: 'support', b: 'oppose' }, votes, 'H');
    expect(reasons.map((reason) => reason.match)).toEqual([true, true]);
    expect(scored({ a: 'support', b: 'oppose' }).result.score).toBe(100);
  });

  test('a crossed rating does not match', () => {
    expect(scored({ a: 'oppose', b: 'oppose' }).result.score).toBe(50);
  });

  test('skips, absences and bills with no vote in the member\'s chamber are left out', () => {
    const reasons = reasonsFor(cards, { a: 'skip', c: 'support', d: 'support', e: 'support' }, votes, 'H');
    expect(reasons.map((reason) => reason.match)).toEqual([null, null, null, null]);
    expect(scored({ a: 'skip', c: 'support', d: 'support', e: 'support' }).result.score).toBe(null);
    expect(positionOn(cards[3], votes, 'H')).toBe(null);
    expect(positionOn(cards[3], votes, 'S')).toBe('yes');
  });

  test('the result says so without a score, and shows each reason', () => {
    const html = renderResult(pick, scored({ c: 'support' }));
    expect(html).toContain('there is no score yet');
    expect(html).toContain('did not vote');
    expect(renderResult(pick, scored({ a: 'support' }))).toContain('Verdict score: 100 of 100');
  });

  test('the rated bills start folded under their count', () => {
    const html = renderResult(pick, scored({ a: 'support', b: 'skip' }));
    expect(html).toContain('<details class="factor" data-factor="Bills"><summary><span>Bills you rated</span><span>2</span></summary>');
  });

  test("links the member's full record to their profile", () => {
    const html = renderResult(pick, scored({}));
    expect(html).toContain(`href="/receipts/app/profile?id=${pick.candidate_id}"`);
  });
});

describe('the plain-English line in the reasons', () => {
  const entries: ExplainerEntries = {
    a: {
      status: 'published', plain_english: 'In plain words.', if_it_passes: 'If it passes: it takes effect.',
      short_line: 'Act a, in plain words.', question: null, note: null, source: 'CRS summary', source_hash: 'a'.repeat(64),
    },
    b: { status: 'held', source_hash: 'b'.repeat(64) },
  };

  test('a reason row carries the short line above the rating line, published only', () => {
    const html = renderResult(pick, scored({ a: 'support', b: 'oppose' }), entries);
    expect(html).toContain('Act a, in plain words.');
    expect(html.indexOf('Act a, in plain words.')).toBeLessThan(html.indexOf('You supported'));
    expect(html.split('in plain words.')).toHaveLength(2);
  });

  test('without the screen the result is unchanged', () => {
    const reasons = scored({ a: 'support' });
    expect(renderResult(pick, reasons, null)).toBe(renderResult(pick, reasons));
  });
});

describe('the header and why line', () => {
  test('names the party and seat, and puts the why sentence under the stamp', () => {
    const html = renderResult(pick, scored({ a: 'support' }));
    expect(html).toContain('Democrat · House XX-01');
    expect(html).toContain('pd pd-D');
    expect(html.indexOf('Verdict score: 100 of 100')).toBeLessThan(html.indexOf('class="why"'));
    expect(html).toContain('<b>Earned it:</b>');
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
    const atLarge = [{ candidate_id: 'H0XX00009', name: 'Jo Placeholder', seat: 'XX-00', chamber: 'H' as const, party: null }];
    expect(picksForDistricts(atLarge, ['XX-AL']).map((item) => item.name)).toEqual(['Jo Placeholder']);
    const step = renderMemberStep();
    expect(step).toContain('id="member-search"');
    expect(step).toContain('id="member-zip"');
    expect(step).toContain('id="member-skip"');
  });
});

describe('funding and procedural votes in the verdict', () => {
  const funding = {
    score: 60, reason: null, years: '2025-2026', corporate_pac_cents: 30_000_00, aipac_cents: 10_000_00,
    udp_for_cents: 0, total_raised_cents: 100_000_00,
  };
  const gate = {
    roll: '119-2-H-8', bill_key: 'b', kind: 'recommit', side: 'for', position: 'no', weight: 0.35, leader_no: false, vote_date: '2026-01-07', title: null,
    question: 'On Motion to Recommit', result: 'Failed', source_url: 'https://clerk.example/roll8',
  };

  test('funding is blended at the money dial, and the weights are printed on the lines', () => {
    const card = scored({ a: 'support', b: 'oppose' }, { ...votes, funding });
    expect(card.result.score).toBe(86); // 100 x 65% + 60 x 35%
    const html = renderResult(pick, card);
    expect(html).toContain('<span>Votes</span><span>100, weighted 65%</span>');
    expect(html).toContain('<span>Funding</span><span>60, weighted 35%</span>');
    expect(html).toContain('$40,000 in corporate PAC and AIPAC money');
    expect(html).toContain('<span>Promises</span><span>not scored yet</span>');
    expect(html).not.toContain('PLACEHOLDER');
  });

  test('a procedural vote counts only on a bill the visitor supported or opposed', () => {
    const file = { ...votes, procedural: [gate] };
    expect(scored({ a: 'support' }, file).gates).toEqual([]);
    expect(scored({ b: 'skip' }, file).gates).toEqual([]);
    const card = scored({ b: 'oppose' }, file);
    expect(card.gates.map((item) => item.match)).toEqual([false]);
    expect(card.result.score).toBe(75); // the final vote matched; the procedural one is capped at a quarter
    const html = renderResult(pick, card);
    expect(html).toContain('Whether to send the bill back to committee: for the bill · does not match you');
    expect(html).toContain('We do not check whether a bill\'s text was changed after a procedural vote.');
    expect(html).toContain('The procedural votes moved the stamp by one level.');
  });

  test('the majority leader\'s no on failed cloture is shown with a note and moves nothing', () => {
    const no = { ...gate, kind: 'cloture_passage', side: 'against', weight: 0, leader_no: true, result: 'Cloture Motion Rejected' };
    const card = scored({ b: 'support', a: 'support' }, { ...votes, procedural: [no] });
    expect(card.result).toEqual(scored({ b: 'support', a: 'support' }).result);
    const html = renderResult(pick, card);
    expect(html).toContain('Whether to end debate on the bill: against the bill · not scored');
    expect(html).toContain('they may have voted no to keep the bill alive');
    expect(html).not.toContain('counts 0 of a final vote');
  });

  test('a vote to kill an amendment is shown with a note, takes no side and moves nothing', () => {
    const killed = {
      ...gate, kind: 'table_amendment', side: 'none', position: 'yes', weight: 0,
      title: 'Motion to Table Placeholder Amdt. No. 5', result: 'Motion to Table Agreed to',
    };
    const card = scored({ b: 'support', a: 'support' }, { ...votes, procedural: [killed] });
    expect(card.result).toEqual(scored({ b: 'support', a: 'support' }).result);
    const html = renderResult(pick, card);
    expect(html).toContain('Whether to kill an amendment to the bill: voted yes · not scored');
    expect(html).toContain('Motion to Table Placeholder Amdt. No. 5');
    expect(html).toContain('An amendment can help a bill or hurt it');
    expect(html).not.toContain('As majority leader');
  });

  test('with no funding score votes carry the verdict, and the line says so', () => {
    const html = renderResult(pick, scored({ a: 'support' }));
    expect(html).toContain('<span>Votes</span><span>100, weighted 100%</span>');
    expect(html).toContain('votes alone decide');
  });

  test('a file published before these fields still scores the final votes', () => {
    const { procedural: _procedural, funding: _funding, ...older } = votes;
    expect(scored({ a: 'support' }, older as MemberVotesScreen).result.score).toBe(100);
  });
});
