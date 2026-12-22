import { describe, expect, test } from 'vitest';
import { evidenceLink, renderEvidence, type Evidence } from './app-evidence';
import type { CountedRollCall, SwipeCard } from './screens.generated';

// Placeholder bill, votes and filings, not real records.
const card = {
  rank: 1, card_key: '119-hr-9', card_kind: 'bill', bill_key: '119-hr-9', title: 'Placeholder Act (record)', short_title: 'Placeholder Act',
  summary_first_sentence: 'This bill changes a placeholder.', congressgov_url: 'https://www.congress.gov/bill/119th-congress/house-bill/9',
  chambers: 'both', margin_pct: 2, last_vote_date: '2026-03-01', reason: 'r', amendment_purpose: null, blocs: [],
  rolls: [
    { roll: '119-2-H-5', chamber: 'H', kind: 'passage', yea: 216, nay: 214 },
    { roll: '119-2-S-7', chamber: 'S', kind: 'passage', yea: 51, nay: 49 },
  ],
  funders: [{ client_name: 'PLACEHOLDER CORP', filing_count: 2, filings: ['https://lda.gov/f/1', 'javascript:alert(1)'] }],
} as unknown as SwipeCard;

const roll = (number: number, chamber: string): CountedRollCall => ({
  roll: `119-2-${chamber}-${number}`, congress: 119, session: 2, chamber, roll_number: number, vote_date: '2026-03-01',
  question: 'On Passage', result: 'Passed', swipe_kind: 'passage', bill_key: '119-hr-9', document: null, title: null,
  amendment_purpose: null, yea: 1, nay: 1, present: 0, not_voting: 0, source_url: `https://example.test/${chamber}${number}`, by_party: [],
});

const input: Evidence = {
  card, memberName: 'Alex Placeholder', memberChamber: 'H', rating: 'support', retrievedOn: '2026-12-09',
  votes: { schema: 'member-votes/1', candidate_id: 'H0XX00001', bioguide_id: 'X000001', filed_thru: null, procedural: [], funding: null, votes: [{ roll: '119-2-H-5', position: 'yes' }] },
  rolls: { schema: 'roll-calls/1', roll_calls: [roll(5, 'H'), roll(7, 'S')] } as never,
};

describe('the evidence page', () => {
  test('links a reason to its evidence by card and member', () => {
    expect(evidenceLink(card, 'H0XX00001')).toBe('/receipts/app/evidence?card=119-hr-9&member=H0XX00001');
  });

  test('shows the bill, the visitor\'s choice, the member\'s vote with its source and the other chamber\'s', () => {
    const html = renderEvidence(input);
    expect(html).toContain('Placeholder Act');
    expect(html).toContain('You chose: Support.');
    expect(html).toContain('Voted yes');
    expect(html).toContain('href="https://example.test/H5"');
    expect(html).toContain('Not their chamber: the Senate voted on it.');
    expect(html).toContain('216–214');
  });

  test('lists the funders with filing links, never an unsafe link, and says what a filing shows', () => {
    const html = renderEvidence(input);
    expect(html).toContain('PLACEHOLDER CORP');
    expect(html).toContain('href="https://lda.gov/f/1"');
    expect(html).not.toContain('href="javascript:');
    expect(html).toContain('not which side they took');
    expect(html).toContain('Filings fetched 12/09/2026');
  });

  test('says when the member has no vote on file, and leaves out a choice the visitor did not make', () => {
    const html = renderEvidence({ ...input, rating: null, votes: { ...input.votes, votes: [] } });
    expect(html).toContain('No vote from them on file.');
    expect(html).not.toContain('You chose');
  });
});
