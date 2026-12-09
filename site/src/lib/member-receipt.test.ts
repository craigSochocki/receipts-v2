import { describe, expect, test } from 'vitest';
import { escapeHtml, renderLedgerPage, renderMemberReceipt } from './member-receipt';
import type { LedgerPage, MemberScreen } from './screens.generated';

// Placeholder people and figures, not real filings.
const member: MemberScreen = {
  schema: 'member/1',
  candidate_id: 'H6XX01001',
  display_name: 'Alex Placeholder',
  party: 'DEM',
  state: 'XX',
  district: '01',
  is_incumbent: true,
  filed_thru: '2026-03-21',
  summary_as_of: '2026-03-31',
  summary_status: 'matches',
  figures: [
    { key: 'individual_itemized_cents', label: 'Individual gifts', value: 280050 },
    { key: 'committee_contributions_cents', label: 'Committee gifts', value: 600000 },
    { key: 'bloc:aipac', label: 'Gifts matched to aipac', value: 500000 },
  ],
  blocs: [{ bloc: 'aipac', rule: 'Named committee: AIPAC PAC', amount_cents: 500000, contribution_count: 1 }],
  top_donors: [],
  ledger_pages: [{ path: 'ledger/H6XX01001/C90000001-1000001-1.json', committee_id: 'C90000001', file_number: '1000001', page: 1, rows: 2 }],
};

const noMoneyMember: MemberScreen = {
  ...member,
  candidate_id: 'H6XX02002',
  filed_thru: null,
  summary_as_of: null,
  figures: member.figures.slice(0, 2).map((figure) => ({ ...figure, value: null })),
  blocs: [],
  ledger_pages: [],
};

const ledger: LedgerPage = {
  schema: 'ledger/1',
  candidate_id: 'H6XX01001',
  committee_id: 'C90000001',
  file_number: '1000001',
  page: 1,
  filed_thru: '2026-03-21',
  rows: [
    {
      source_id: '4032620261234567890',
      source_file: 'indiv',
      image_number: '202603219000000001',
      file_number: '1000001',
      contributor_name: 'PLACEHOLDER, JAMIE',
      city: 'DETROIT',
      employer: 'SELF',
      contribution_date: '2026-03-21',
      amount_cents: -2500,
      is_memo: false,
      donor_committee_id: null,
      blocs: [],
    },
    {
      source_id: '4032620261234567891',
      source_file: 'indiv',
      image_number: null,
      file_number: '1000001',
      contributor_name: 'PLACEHOLDER, SAM',
      city: null,
      employer: null,
      contribution_date: '2026-03-20',
      amount_cents: 10000,
      is_memo: true,
      donor_committee_id: null,
      blocs: ['aipac'],
    },
  ],
};

describe('member receipt', () => {
  test('no money shows the empty stamp and dashes', () => {
    const html = renderMemberReceipt(noMoneyMember);
    expect(html).toContain('NO RECEIPTS YET');
    expect(html).not.toContain('$0');
    expect(html).toContain('<span>Individual gifts</span><span>—</span>');
  });

  test('a senator is shown by state and Senate, not by district', () => {
    const senator = { ...member, candidate_id: 'S4XX00033', district: '00', is_incumbent: false };
    expect(renderMemberReceipt(senator)).toContain('DEM · XX Senate');
  });

  test('a name, party or district FEC left blank reads not filed', () => {
    const html = renderMemberReceipt({ ...member, display_name: null, party: null, district: null });
    expect(html).toContain('<h1 class="receipt-name">Name not filed</h1>');
    expect(html).toContain('Party not filed · XX district not filed · incumbent');
  });

  test('figures show as money, blocs with their rule', () => {
    const html = renderMemberReceipt(member);
    expect(html).toContain('<span>Individual gifts</span><span>$2,800.50</span>');
    expect(html).toContain('AIPAC (1)');
    expect(html).toContain('Rule: Named committee: AIPAC PAC');
    expect(html).not.toContain('NO RECEIPTS YET');
  });

  test('behind mark shows the summary date', () => {
    const html = renderMemberReceipt({ ...member, summary_status: 'behind', summary_as_of: '2026-11-30' });
    expect(html).toContain("Behind FEC&#39;s summary (summary thru 11/30/2026)");
  });

  test('matches shows no mark', () => {
    expect(renderMemberReceipt(member)).not.toContain('receipt-mark');
  });

  test('footer shows both dates', () => {
    const html = renderMemberReceipt(member);
    expect(html).toContain('<span>Filed thru</span><span>03/21/2026</span>');
    expect(html).toContain('<span>FEC summary thru</span><span>03/31/2026</span>');
  });

  test('pinned and changed names what moved', () => {
    const changes = [{ key: 'individual_itemized_cents', label: 'Individual gifts', was: 100, now: 250 }];
    const html = renderMemberReceipt(member, { changes, pinned: '2026-12-07' });
    expect(html).toContain('Figures changed since 2026-12-07');
    expect(html).toContain('<span>Individual gifts</span><span>$1 → $2.50</span>');
  });

  test('pinned with nothing changed says nothing', () => {
    expect(renderMemberReceipt(member, { changes: [], pinned: '2026-12-07' })).not.toContain('changed since');
  });

  test('names from a filing are escaped', () => {
    expect(renderMemberReceipt({ ...member, display_name: '<b>x</b>' })).toContain('&#60;b&#62;x');
    expect(escapeHtml(`"'&`)).toBe('&#34;&#39;&#38;');
  });

  test('each ledger page is a button that loads on demand', () => {
    expect(renderMemberReceipt(member)).toContain('data-path="ledger/H6XX01001/C90000001-1000001-1.json"');
  });
});

describe('ledger page', () => {
  test('a refund shows negative and a memo row is flagged', () => {
    const html = renderLedgerPage(ledger);
    expect(html).toContain('-$25');
    expect(html).toContain('class="ledger-memo"');
    expect(html).toContain('memo · AIPAC');
  });

  test('city shows, the source ID always shows', () => {
    const html = renderLedgerPage(ledger);
    expect(html).toContain('DETROIT · SELF');
    expect(html).toContain('4032620261234567890');
  });

  test('no filing link until the pattern is confirmed', () => {
    const html = renderLedgerPage(ledger);
    expect(html).not.toContain('<a ');
    expect(html).toContain('image 202603219000000001');
  });
});
