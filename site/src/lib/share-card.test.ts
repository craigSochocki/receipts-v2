import { describe, expect, test } from 'vitest';
import { scorecard } from './app-verdict';
import type { SwipeCard } from './screens.generated';
import { shareCard, shareSheet, shareText } from './share-card';
import { defaultDials } from './verdict-dials';

const who = { name: 'Alex <Placeholder>', party: 'Democrat', seat: 'XX-01', chamber: 'H' as const };
const bill = {
  card_key: 'a', card_kind: 'bill', bill_key: 'a', title: 'Secret Rated Act', issue: null, rolls: [{ roll: '119-2-H-1', chamber: 'H' }],
} as unknown as SwipeCard;
const card = scorecard([bill], { a: 'support' }, {
  schema: 'member-votes/1', candidate_id: 'H0XX00001', bioguide_id: 'X000001', filed_thru: null,
  votes: [{ roll: '119-2-H-1', position: 'yes' }], procedural: [], funding: null,
}, 'H', defaultDials());

test('the shared text names the member, the stamp and the score', () => {
  expect(shareText(who, card)).toBe('Alex <Placeholder>: EARNED IT, 100 of 100 on real votes and real money. Check yours:');
});

describe('shareCard', () => {
  test('shows the stamp and score, escapes the name, and carries no answers or dials', () => {
    const html = shareCard(who, card);
    expect(html).toContain('EARNED');
    expect(html).toContain('Verdict score: 100 of 100');
    expect(html).toContain('Alex &#60;Placeholder&#62;');
    for (const text of ['You supported', 'Secret Rated Act', 'Money dial']) expect(html).not.toContain(text);
  });
  test('carries the why sentence with every chip closed', () => {
    const html = shareCard(who, card);
    expect(html).toContain('<b>Earned it:</b>');
    expect(html).not.toContain('aria-expanded="true"');
  });
  test('the sheet has a Share button', () => {
    expect(shareSheet(who, card).html).toContain('id="share-go"');
  });
});
