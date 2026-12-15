import { describe, expect, test } from 'vitest';
import { renderCard, renderDone, renderSaved, waiting } from './review';
import type { ReviewItem, ReviewScreen } from './screens.generated';

// Placeholder proposals: an invented group and bill, not real records.
const letter: ReviewItem = {
  item_id: 'funder_letter:placeholder-2',
  item_kind: 'funder_letter',
  source_name: 'Placeholder Trade Group',
  said_on: '2026-02-10',
  source_url: 'https://placeholdertrade.example/letters/hr9999',
  exact_text: 'We urge you to oppose H.R. 9999 <now>.',
  bill_key: '119-hr-9999',
  bill_title: 'Placeholder Act of 2026',
  bill_summary: 'Placeholder summary.',
  proposed_side: 'against',
  match_type: 'named_the_bill',
  reasoning: 'Names H.R. 9999 and asks for a No.',
  proposed_on: '2026-12-02',
};

const statement: ReviewItem = { ...letter, item_id: 'statement:placeholder-1', item_kind: 'statement', source_url: null };

const screen = (items: ReviewItem[]): ReviewScreen => ({ schema: 'review/1', filed_thru: '2026-12-02', items });

describe('renderCard', () => {
  test('shows one item with its text escaped, its bill, the proposed side and the count waiting', () => {
    const html = renderCard(letter, 275, '2026-12-02');
    expect(html).toContain('275 waiting');
    expect(html).toContain('We urge you to oppose H.R. 9999 &#60;now&#62;.');
    expect(html).toContain('<b>Placeholder Act of 2026</b> (119-hr-9999)');
    expect(html).toContain('Proposed: <b>AGAINST</b> · Named the bill');
    expect(html).toContain('href="https://placeholdertrade.example/letters/hr9999"');
    expect(html).toContain('Your reason (optional)');
    expect(html).toContain('data-decision="approved">Approve</button>');
    expect(html).toContain('data-decision="rejected">Reject</button>');
  });

  test('says why a hidden link is hidden', () => {
    const html = renderCard(statement, 1, null);
    expect(html).toContain('link hidden until the call');
    expect(html).not.toContain('href=');
  });

  test('labels a promise only one AI read', () => {
    expect(renderCard({ ...statement, match_type: 'no_bill_one_read' }, 1, null)).toContain('One AI read only');
  });
});

describe('waiting', () => {
  test('drops an item already called on the same proposal, and keeps one whose proposal changed', () => {
    const called = { item_id: letter.item_id, proposed_bill_key: '119-hr-9999', proposed_side: 'against', match_type: 'named_the_bill' };
    expect(waiting(screen([letter, statement]), [called])).toEqual([statement]);
    expect(waiting(screen([letter]), [{ ...called, proposed_side: 'for' }])).toEqual([letter]);
  });
});

describe('renderSaved and renderDone', () => {
  test('stamps SAVED with the call and the seconds left to undo', () => {
    const html = renderSaved('rejected', 10);
    expect(html).toContain('stamp review-stamp rejected">Saved</span>');
    expect(html).toContain('Rejected.');
    expect(html).toContain('Undo (10)');
  });

  test('says so when nothing is waiting', () => {
    expect(renderDone(screen([]))).toContain('Nothing is waiting for a call.');
  });
});
