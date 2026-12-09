import { describe, expect, test } from 'vitest';
import { renderAppLedger, renderAppMember } from './app-member';
import type { LedgerPage, MemberScreen } from './screens.generated';

// Placeholder people and figures, not real filings.
const member: MemberScreen = {
  schema: 'member/1', candidate_id: 'H6XX01001', display_name: 'Alex <Placeholder>', party: 'DEM', state: 'XX',
  district: '01', is_incumbent: true, filed_thru: '2026-03-21', summary_as_of: '2026-03-31', summary_status: 'behind',
  figures: [
    { key: 'individual_itemized_cents', label: 'Individual gifts', value: 280050 },
    { key: 'committee_contributions_cents', label: 'Committee gifts', value: 600000 },
    { key: 'bloc:aipac', label: 'Gifts matched to aipac', value: 500000 },
  ],
  blocs: [{ bloc: 'aipac', rule: 'listed as AIPAC in named_committees', amount_cents: 500000, contribution_count: 1 }],
  top_donors: [
    { name: 'PLACEHOLDER TRACKED PAC', kind: 'committee', committee_id: 'C90000002', city: null, amount_cents: 500000, gift_count: 1, blocs: ['aipac'] },
    { name: 'PLACEHOLDER, RILEY', kind: 'individual', committee_id: null, city: 'PLACEHOLDER CITY', amount_cents: 30000, gift_count: 2, blocs: [] },
  ],
  ledger_pages: [{ path: 'ledger/H6XX01001/C90000001-1000001-1.json', committee_id: 'C90000001', file_number: '1000001', page: 1, rows: 2 }],
};

const empty: MemberScreen = {
  ...member, summary_status: 'matches', filed_thru: null, summary_as_of: null, blocs: [], top_donors: [], ledger_pages: [],
  figures: member.figures.slice(0, 2).map((figure) => ({ ...figure, value: null })),
};

const page: LedgerPage = {
  schema: 'ledger/1', candidate_id: 'H6XX01001', committee_id: 'C90000001', file_number: '1000001', page: 1,
  filed_thru: '2026-03-21',
  rows: [
    {
      source_id: '4032620261234567890', source_file: 'indiv', image_number: '202603219000000001', file_number: '1000001',
      contributor_name: 'PLACEHOLDER, JAMIE', city: 'DETROIT', employer: 'SELF', contribution_date: '2026-03-21',
      amount_cents: 2500_00, is_memo: false, donor_committee_id: null, blocs: [],
    },
    {
      source_id: '4032620261234567891', source_file: 'pas2', image_number: null, file_number: '1000001',
      contributor_name: null, city: null, employer: null, contribution_date: null,
      amount_cents: 5000_00, is_memo: true, donor_committee_id: 'C00797670', blocs: ['aipac'],
    },
  ],
};

describe('renderAppMember', () => {
  const html = renderAppMember(member);

  test('names the seat with the party in words and escapes the name', () => {
    expect(html).toContain('Democrat · XX district 1 · incumbent');
    expect(html).toContain('Alex &#60;Placeholder&#62;');
  });

  test('stamps a People-funded member from its explore line, and nothing without one', () => {
    expect(html).not.toContain('People-funded');
    const seat = {
      chamber: 'H', seat: 'XX-01', party: 'Democrat', caucus: null, name: 'Placeholder', candidate_id: 'H6XX01001',
      individual_itemized_cents: 280050, individual_unitemized_cents: 100000, aipac_earmark_cents: null,
      committee_contributions_cents: 0, blocs: [], current_mark: null, career_mark: null,
    };
    expect(renderAppMember(member, { seat })).toContain('100% of this cycle');
  });

  test('lists both money figures with a total, and each bloc with its rule', () => {
    expect(html).toContain('$2,800.50');
    expect(html).toContain('$8,800.50');
    expect(html).toContain('AIPAC · 1 gift');
    expect(html).toContain('Rule: listed as AIPAC in named_committees');
  });

  test('a member file from before top_donors still renders', () => {
    const { top_donors: _gone, ...old } = member;
    expect(renderAppMember(old as unknown as MemberScreen).includes('Who gave the most')).toBe(false);
  });

  test("marks a member behind FEC's summary", () => {
    expect(html).toContain("Behind FEC&#39;s own summary");
  });

  test('opens each filing from a button, with promises waiting', () => {
    expect(html).toContain('data-path="ledger/H6XX01001/C90000001-1000001-1.json"');
    expect(html).toContain('aria-disabled="true"');
  });

  test('the Votes tab is open, beside the money, which is the tab shown first', () => {
    expect(html).toContain('data-tab="votes">Votes</button>');
    expect(html).toContain('<div id="member-votes" role="tabpanel" hidden></div>');
    expect(html.indexOf('id="member-money"')).toBeLessThan(html.indexOf('Individual gifts'));
  });

  test('a member with nothing filed gets the grey stamp and dashes, never $0', () => {
    const blank = renderAppMember(empty);
    expect(blank).toContain('No receipts yet');
    expect(blank).not.toContain('$0');
    expect(blank).toContain('No filed gifts yet.');
  });

  test('puts the party dot beside the name', () => {
    expect(renderAppMember(member)).toContain('<h1><span class="pd pd-D"');
  });

  test('AIPAC and corporate PACs always get a row once money is filed, "None" when there are no gifts', () => {
    const none = renderAppMember({ ...member, blocs: [] });
    expect(none).toContain('AIPAC</span><span>None');
    expect(none).toContain('Corporate PACs</span><span>None');
    const some = renderAppMember(member);
    expect(some).toContain('AIPAC · 1 gift');
    expect(some).toContain('Corporate PACs</span><span>None');
  });

  test('a member with nothing filed gets no bloc rows, and a link to the biggest donors', () => {
    expect(renderAppMember(empty)).toContain('nothing to sort into blocs');
    expect(renderAppMember(empty)).not.toContain('<span>None</span>');
    expect(renderAppMember(member)).toContain('href="/receipts/app/explore?tab=donors"');
  });

  test('shows what changed since a shared snapshot', () => {
    const changed = renderAppMember(member, {
      pinned: '2026-12-01', changes: [{ key: 'individual_itemized_cents', label: 'Individual gifts', was: 100, now: 280050 }],
    });
    expect(changed).toContain('Changed since 2026-12-01');
  });

  test('the top givers come before the blocs, with their kind, gift count and bloc, and the grouping rule', () => {
    const html = renderAppMember(member);
    expect(html.indexOf('Who gave the most') < html.indexOf('Money from blocs')).toBe(true);
    expect(html).toContain('PLACEHOLDER TRACKED PAC');
    expect(html).toContain('Committee · 1 gift');
    expect(html).toContain('Person, PLACEHOLDER CITY · 2 gifts');
    expect(html).toContain('A person is one giver by name and city');
  });

  test('a member with no gifts shows no top-givers section', () => {
    expect(renderAppMember(empty)).not.toContain('Who gave the most');
  });
});

describe('renderAppLedger', () => {
  const html = renderAppLedger(page);

  test("every gift carries FEC's own row ID and its image number", () => {
    expect(html).toContain('FEC row 4032620261234567890 · image 202603219000000001');
    expect(html).toContain('FEC row 4032620261234567891 · image not filed');
  });

  test('a committee gift names the committee, flags its bloc and marks a memo as not counted', () => {
    expect(html).toContain('C00797670');
    expect(html).toContain('memo, not counted · AIPAC');
    expect(html).toContain('lr paid memo');
  });

});
