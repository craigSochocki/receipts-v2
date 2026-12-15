import { describe, expect, test } from 'vitest';
import { renderProfile } from './app-profile';
import type { ProfileFunder, ProfileScreen } from './screens.generated';

// PLACEHOLDER data shaped like profiles/<id>.json.
function funder(n: number, extra: Partial<ProfileFunder> = {}): ProfileFunder {
  return {
    committee_id: `C0000000${n}`, name: `PLACEHOLDER PAC ${n}`, amount_cents: 500000 - n, gift_count: 1,
    gifts: [{ source_id: `41000${n}`, contribution_date: '2026-03-21', amount_cents: 500000 - n, image_number: '202604159000000102' }],
    challenger_amount_cents: null, lobbied_bill_count: 0, bills: [], ...extra,
  };
}

const LOBBIED: ProfileFunder = funder(1, {
  lobbied_bill_count: 3,
  bills: [{
    bill_key: '119-hr-9999', title: 'Placeholder Act', congressgov_url: 'https://www.congress.gov/bill/119th-congress/house-bill/9999',
    filings: ['https://lda.gov/filings/public/filing/abc/print/'],
    votes: [{ roll: '119-2-H-2', vote_date: '2026-03-05', question: 'On Passage', position: 'no', source_url: 'https://clerk.house.gov/evs/2026/roll002.xml' }],
  }],
});

function screen(extra: Partial<ProfileScreen> = {}): ProfileScreen {
  return {
    schema: 'profile/1', candidate_id: 'H6XX01001', display_name: 'Alex Placeholder', party: 'DEM', state: 'MI',
    district: '01', is_incumbent: true, filed_thru: '2026-09-30', lobbying_retrieved_on: '2026-12-15',
    challenger: null, other_challengers: 0, funders: [LOBBIED], ...extra,
  };
}

const CHALLENGER = { candidate_id: 'H8XX01009', display_name: 'Frankie Placeholder', party: 'REP', raised_cents: 1200000 };

describe('renderProfile', () => {
  test('shows the member alone until a challenger files', () => {
    const html = renderProfile(screen());
    expect(html).toContain('Alex Placeholder');
    expect(html).toContain("No challenger has filed for this seat's next election yet.");
    expect(html).not.toContain('pf-row');
  });

  test('puts the challenger beside the member, with a dash where the funder gave them nothing', () => {
    const html = renderProfile(screen({ challenger: CHALLENGER, other_challengers: 2 }));
    expect(html).toContain('Frankie Placeholder');
    expect(html).toContain('raised $12,000 · 2 others have filed');
    expect(html).toContain('<div class="pf-money">—</div><p class="xs mut">No votes yet.</p>');
  });

  test('a funder row holds the money, each filed gift and the vote on the bill it lobbied on, with sources', () => {
    const html = renderProfile(screen());
    expect(html).toContain('Funder 1: PLACEHOLDER PAC 1');
    expect(html).toContain('$4,999.99');
    expect(html).toContain('FEC row 410001 · image 202604159000000102');
    expect(html).toContain('Voted on 1 of the 3 bills it lobbied on');
    expect(html).toContain('<strong>Voted no</strong>');
    expect(html).toContain('<a href="https://clerk.house.gov/evs/2026/roll002.xml" rel="noopener">House roll call 2</a>');
    expect(html).toContain('<a href="https://lda.gov/filings/public/filing/abc/print/" rel="noopener">filing 1</a>');
    expect(html).toContain('not which side it took');
  });

  test('a funder with no matching votes says so, with how many bills it lobbied on', () => {
    expect(renderProfile(screen({ funders: [funder(2, { lobbied_bill_count: 4 })] })))
      .toContain('No matching votes yet. Lobbied on 4 bills.');
    expect(renderProfile(screen({ funders: [funder(2)] }))).toContain('No matching votes yet.</p>');
  });

  test('shows ten funders, then a button for the rest', () => {
    const funders = Array.from({ length: 12 }, (_, i) => funder(i + 1));
    const html = renderProfile(screen({ funders }));
    expect(html).toContain('Funder 10:');
    expect(html).not.toContain('Funder 11:');
    expect(html).toContain('Show all 12 funders');
    expect(renderProfile(screen({ funders }), 12)).toContain('Funder 12:');
  });

  test('a member no committee gave to shows no receipts yet, not $0', () => {
    const html = renderProfile(screen({ funders: [] }));
    expect(html).toContain('No receipts yet');
    expect(html).not.toContain('$0');
  });

  test('never links a non-https source and escapes names', () => {
    const html = renderProfile(screen({ funders: [funder(3, { name: '<b>PAC</b>' })], challenger: { ...CHALLENGER, display_name: null } }));
    expect(html).toContain('&#60;b&#62;PAC&#60;/b&#62;');
    const unsafe = { ...LOBBIED.bills[0], congressgov_url: 'javascript:alert(1)' };
    expect(renderProfile(screen({ funders: [{ ...LOBBIED, bills: [unsafe] }] }))).not.toContain('javascript:');
    expect(html).toContain('Name not filed');
  });
});
