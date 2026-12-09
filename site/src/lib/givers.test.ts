import { describe, expect, test } from 'vitest';
import { blocGiversSheet, GIVERS_SHOWN, groupGivers, renderGivers } from './givers';
import type { LedgerRow } from './screens.generated';

// Placeholder gifts, not real filings.
function row(id: string, over: Partial<LedgerRow>): LedgerRow {
  return {
    source_id: id, source_file: 'indiv', image_number: '2026000001', file_number: '1000001', contributor_name: 'PLACEHOLDER, JAMIE',
    city: 'DETROIT', employer: null, contribution_date: '2026-03-01', amount_cents: 1000_00, is_memo: false,
    donor_committee_id: null, blocs: [], ...over,
  };
}

const rows = [
  row('a', { amount_cents: 2500_00, contribution_date: '2026-03-01' }),
  row('b', { amount_cents: -500_00, contribution_date: '2026-04-01' }),
  row('c', { contributor_name: 'PLACEHOLDER PAC', city: null, donor_committee_id: 'C90000002', amount_cents: 9000_00, blocs: ['aipac'] }),
  row('d', { contributor_name: 'PLACEHOLDER PAC', city: null, donor_committee_id: 'C90000002', amount_cents: 7000_00, is_memo: true }),
  row('e', { contributor_name: 'Placeholder, Jamie', amount_cents: 100_00 }),
];

describe('groupGivers', () => {
  const { list, memos } = groupGivers(rows);

  test('one person is one giver by name and city, refunds netted, biggest kept first', () => {
    expect(list.map((giver) => giver.name)).toEqual(['PLACEHOLDER PAC', 'PLACEHOLDER, JAMIE']);
    expect(list[1].kept_cents).toBe(2100_00);
    expect(list[1].gifts.length).toBe(3);
  });

  test('a committee is one giver by its ID and carries its blocs', () => {
    expect(list[0].where).toBe('Committee');
    expect(list[0].blocs).toEqual(['aipac']);
  });

  test('a memo row is never counted, and is listed apart', () => {
    expect(list[0].kept_cents).toBe(9000_00);
    expect(memos.map((m) => m.source_id)).toEqual(['d']);
  });

  test('gifts run newest first', () => {
    expect(list[1].gifts.map((g) => g.source_id)).toEqual(['b', 'a', 'e']);
  });
});

describe('renderGivers', () => {
  test('shows each giver with its total, gift count, and each gift with its FEC row', () => {
    const html = renderGivers(groupGivers(rows), GIVERS_SHOWN);
    expect(html.includes('$9,000')).toBe(true);
    expect(html.includes('3 gifts')).toBe(true);
    expect(html.includes('FEC row a · image 2026000001')).toBe(true);
    expect(html.includes('Not counted: memo rows')).toBe(true);
    expect(html.includes('data-key="C90000002"')).toBe(true);
  });
  test('says so when nothing is filed', () => {
    expect(renderGivers({ list: [], memos: [] }, GIVERS_SHOWN).includes('No filed gifts yet.')).toBe(true);
  });
  test('pages the list', () => {
    const many = Array.from({ length: GIVERS_SHOWN + 5 }, (_, i) => row(`m${i}`, { contributor_name: `G${i}`, city: `C${i}` }));
    const html = renderGivers(groupGivers(many), GIVERS_SHOWN);
    expect(html.includes('id="givers-more"')).toBe(true);
    expect(html.includes(`Show 5 more of ${GIVERS_SHOWN + 5}`)).toBe(true);
  });
});

describe('blocGiversSheet', () => {
  test('lists only the givers whose gifts were matched to the bloc', () => {
    const { title, html } = blocGiversSheet(rows, 'aipac');
    expect(title).toBe('AIPAC');
    expect(html.includes('PLACEHOLDER PAC')).toBe(true);
    expect(html.includes('JAMIE')).toBe(false);
  });
  test('says so when no gift matched', () => {
    expect(blocGiversSheet(rows, 'corporate_pac').html.includes('No gifts in these filings')).toBe(true);
  });
});
