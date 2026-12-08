import { describe, expect, test } from 'vitest';
import { decisionRow, renderReview } from './review';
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

describe('renderReview', () => {
  test('shows each waiting item with its text escaped, its bill and the proposed side', () => {
    const html = renderReview({ schema: 'review/1', filed_thru: '2026-12-02', items: [letter] });
    expect(html).toContain('Waiting (1)');
    expect(html).toContain('We urge you to oppose H.R. 9999 &#60;now&#62;.');
    expect(html).toContain('<b>Placeholder Act of 2026</b> (119-hr-9999)');
    expect(html).toContain('Proposed: AGAINST · Named the bill');
    expect(html).toContain('href="https://placeholdertrade.example/letters/hr9999"');
  });

  test('says why a hidden link is hidden', () => {
    const html = renderReview({ schema: 'review/1', filed_thru: null, items: [statement] });
    expect(html).toContain('link hidden until the call');
    expect(html).not.toContain('href=');
  });

  test('says so when nothing is waiting', () => {
    const screen: ReviewScreen = { schema: 'review/1', filed_thru: null, items: [] };
    expect(renderReview(screen)).toContain('Nothing is waiting for a call.');
  });
});

describe('decisionRow', () => {
  test('matches the decisions seed column order and quotes the reason', () => {
    expect(decisionRow(letter, 'approved', ' Names the bill, asks for "No". ', '2026-12-08')).toBe(
      '"funder_letter:placeholder-2","funder_letter","119-hr-9999","against","named_the_bill",' +
        '"approved","Names the bill, asks for ""No"".","2026-12-08"',
    );
  });
});
