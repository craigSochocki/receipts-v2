import { describe, expect, test } from 'vitest';
import { donorBlocs, type ProfileExtras, raisedCents, renderProfile } from './app-profile';
import type { CountedRollCall, MemberScreen, ProfileFunder, ProfileScreen, ProfileSummary } from './screens.generated';

// PLACEHOLDER data shaped like profiles/<id>.json.
function funder(n: number, extra: Partial<ProfileFunder> = {}): ProfileFunder {
  return {
    committee_id: `C0000000${n}`, name: `PLACEHOLDER PAC ${n}`, amount_cents: 500000 - n, gift_count: 1,
    gifts: [{ source_id: `41000${n}`, contribution_date: '2026-03-21', amount_cents: 500000 - n, image_number: '202604159000000102', earmarked: false }],
    challenger_amount_cents: null, lobbied_bill_count: 0, bills: [], donor_count: null, donor_blocs: [], ...extra,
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
    district: '01', bioguide_id: 'P000001', chamber_since: 2021, is_incumbent: true, filed_thru: '2026-09-30', lobbying_retrieved_on: '2026-12-15',
    challenger: null, other_challengers: 0, funders: [LOBBIED], summary: null, left_right: null, pro_israel: null, outside: null, all_cycles: null,
    ...extra,
  };
}

const CHALLENGER = { candidate_id: 'H8XX01009', display_name: 'Frankie Placeholder', party: 'REP', raised_cents: 1200000 };

const SUMMARY: ProfileSummary = {
  written_on: '2026-12-15',
  basis: 'two AI reads agreed',
  sentences: [{
    text: 'Alex Placeholder has [raised $2.1 million](raised) <b>so far</b>.',
    claims: [{ fact_id: 'raised', text: 'raised $2.1 million', detail: '$1,300,000 from people (itemized)', link: '/receipts/app/member?id=H6XX01001' }],
  }],
};

describe('where their votes place them', () => {
  test('puts the Voteview score on the left-to-right axis, the democracy axis left dashed and empty', () => {
    const html = renderProfile(screen({ left_right: { score: -0.5, congress: 119, chamber: 'House', party: 'DEM', party_middle: null, party_low: null, party_high: null } }));
    expect(html).toContain('<circle cx="90.0" cy="56" r="6" class="pf-ax-dot"/>');
    expect(html).toContain('Voteview places their votes in the 119th Congress House at -0.50');
    expect(html).toContain('stays dashed until our democracy test ships');
  });

  test('keeps a score past the edge inside the box', () => {
    const html = renderProfile(screen({ left_right: { score: 1.2, congress: 118, chamber: 'Senate', party: 'REP', party_middle: null, party_low: null, party_high: null } }));
    expect(html).toContain('<circle cx="330.0"');
    expect(html).toContain('118th Congress Senate at 1.20');
  });

  test('is left out when Voteview has no score for the member', () => {
    expect(renderProfile(screen())).not.toContain('Where their votes place them');
  });
});

describe('the pro-Israel PACs box', () => {
  const PACS = {
    years: '2025-2026',
    pacs: [
      { key: 'jstreetpac', name: 'JStreetPAC', source_url: 'https://jstreetpac.org/criteria', kept_cents: 1996900, helped_cents: 0, against_cents: 0 },
      { key: 'aipac_pac', name: 'AIPAC PAC', source_url: 'https://aipac.org/politics', kept_cents: 0, helped_cents: 0, against_cents: 0 },
      { key: 'udp', name: 'United Democracy Project', source_url: 'https://aipac.org/politics', kept_cents: 0, helped_cents: 50000000, against_cents: 0 },
    ],
  };

  test('lists each PAC on its own row, AIPAC at $0, under the key numbers', () => {
    const html = renderProfile(screen({ pro_israel: PACS }));
    expect(html).toContain('Pro-Israel PACs, 2025-2026');
    expect(html).toContain('<a href="https://jstreetpac.org/criteria" rel="noopener">JStreetPAC</a></span><span class="pf-pac-money"><b>$19,969</b>');
    expect(html).toContain('AIPAC PAC</a></span><span class="pf-pac-money"><b>$0</b></span>');
    expect(html).toContain('$500,000 spent to help them win');
    expect(html.indexOf('Pro-Israel PACs')).toBeLessThan(html.indexOf('Who funds them'));
  });

  test('is left out when the member has no money on file', () => {
    expect(renderProfile(screen())).not.toContain('Pro-Israel PACs');
  });
});

describe('the written summary', () => {
  test('opens the profile, labeled AI-written, each claim a closed chip over its record', () => {
    const html = renderProfile(screen({ summary: SUMMARY }));
    expect(html.indexOf('Who they are, from the record')).toBeLessThan(html.indexOf('Who funds them'));
    expect(html).toContain('AI-written, two AI reads agreed');
    expect(html).toContain('Alex Placeholder has <button type="button" class="claim" data-claim aria-expanded="false" aria-controls="pf-claim-0-0">raised $2.1 million');
    expect(html).toContain('<div class="figs" id="pf-claim-0-0" hidden><p>$1,300,000 from people (itemized) <a class="lnk" href="/receipts/app/member?id=H6XX01001">');
    expect(html).toContain(' &#60;b&#62;so far&#60;/b&#62;.');
  });

  test('is left out when no sentence holds tonight', () => {
    expect(renderProfile(screen())).not.toContain('Who they are');
    expect(renderProfile(screen({ summary: { ...SUMMARY, sentences: [] } }))).not.toContain('Who they are');
  });

  test('links a claim only to this site', () => {
    const outside = { ...SUMMARY.sentences[0], claims: [{ ...SUMMARY.sentences[0].claims[0], link: 'https://example.com' }] };
    expect(renderProfile(screen({ summary: { ...SUMMARY, sentences: [outside] } }))).not.toContain('example.com');
  });
});

describe('renderProfile', () => {
  test('shows the member alone, with no toggle, until a challenger files', () => {
    const html = renderProfile(screen());
    expect(html).toContain('Alex Placeholder');
    expect(html).toContain("No challenger has filed for this seat's next election yet.");
    expect(html).not.toContain('pf-row');
    expect(html).not.toContain('role="tablist"');
    expect(renderProfile(screen(), { view: 'compare' })).not.toContain('role="tablist"');
  });

  test('lands on the member alone once a challenger files, with a toggle to compare', () => {
    const html = renderProfile(screen({ challenger: CHALLENGER }));
    expect(html).not.toContain('Frankie Placeholder');
    expect(html).not.toContain('pf-row');
    expect(html).toContain('data-view="profile" aria-selected="true">Profile</button>');
    expect(html).toContain('data-view="compare" aria-selected="false">Compare with challenger</button>');
  });

  test('the compare view puts the challenger beside the member, with a dash where the funder gave them nothing', () => {
    const html = renderProfile(screen({ challenger: CHALLENGER, other_challengers: 2 }), { view: 'compare' });
    expect(html).toContain('data-view="compare" aria-selected="true"');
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
    expect(renderProfile(screen({ funders }), { funders: 12 })).toContain('Funder 12:');
  });

  test('a member no committee gave to shows no receipts yet, not $0', () => {
    const html = renderProfile(screen({ funders: [] }));
    expect(html).toContain('No receipts yet');
    expect(html).not.toContain('$0');
  });

  test('never links a non-https source and escapes names', () => {
    const html = renderProfile(screen({ funders: [funder(3, { name: '<b>PAC</b>' })], challenger: { ...CHALLENGER, display_name: null } }), { view: 'compare' });
    expect(html).toContain('&#60;b&#62;PAC&#60;/b&#62;');
    const unsafe = { ...LOBBIED.bills[0], congressgov_url: 'javascript:alert(1)' };
    expect(renderProfile(screen({ funders: [{ ...LOBBIED, bills: [unsafe] }] }))).not.toContain('javascript:');
    expect(html).toContain('Name not filed');
  });
});

// PLACEHOLDER files shaped like members/<id>.json, member-votes/<id>.json and roll-calls.json.
function member(individual: number | null, committee: number | null): MemberScreen {
  return {
    schema: 'member/1', candidate_id: 'H6XX01001', display_name: 'Alex Placeholder', party: 'DEM', state: 'MI',
    district: '01', is_incumbent: true, filed_thru: '2026-09-30', summary_as_of: null, summary_status: 'filed',
    figures: [
      { key: 'individual_itemized_cents', label: 'Individual gifts', value: individual },
      { key: 'committee_contributions_cents', label: 'Committee gifts', value: committee },
      { key: 'bloc:PLACEHOLDER', label: 'Gifts matched to PLACEHOLDER', value: 999 },
    ],
    blocs: [], top_donors: [], ledger_pages: [],
  };
}

function roll(n: number, extra: Partial<CountedRollCall> = {}): CountedRollCall {
  return {
    roll: `119-2-H-${n}`, congress: 119, session: 2, chamber: 'H', roll_number: n, vote_date: '2026-03-05',
    question: 'On Passage', result: 'Passed', swipe_kind: 'passage', bill_key: '119-hr-9999', document: 'H R 9999',
    title: `Placeholder Act ${n}`, amendment_purpose: null, yea: 220, nay: 210, present: 0, not_voting: 5,
    source_url: `https://clerk.house.gov/evs/2026/roll${n}.xml`, by_party: [], ...extra,
  };
}

function extras(positions: string[], rolls: CountedRollCall[] = positions.map((_, i) => roll(i + 1))): ProfileExtras {
  return {
    member: member(1000000, 250000),
    votes: {
      schema: 'member-votes/1', candidate_id: 'H6XX01001', bioguide_id: 'P000000', filed_thru: '2026-03-05',
      votes: positions.map((position, i) => ({ roll: `119-2-H-${i + 1}`, position })),
    },
    rolls: { schema: 'roll-calls/1', filed_thru: '2026-03-05', roll_calls: rolls },
  };
}

describe('the overview and sections', () => {
  test('raised adds itemized gifts from people and committee gifts, and is null when neither is filed', () => {
    expect(raisedCents(member(1000000, 250000))).toBe(1250000);
    expect(raisedCents(member(null, 250000))).toBe(250000);
    expect(raisedCents(member(null, null))).toBeNull();
    expect(raisedCents(null)).toBeNull();
  });

  test('shows only the key numbers with data behind them', () => {
    const html = renderProfile(screen(), { extras: extras(['yes', 'no', 'not_voting']) });
    expect(html).toContain('<b>$12,500</b><span class="xs mut">Raised from people and committees</span>');
    expect(html).toContain('<b>2 of 3</b><span class="xs mut">Key votes cast</span>');
    expect(html).not.toContain('Promises kept');
    expect(html).not.toContain('Breaks with party');
  });

  test('leaves the overview and votes out when their files did not load', () => {
    const html = renderProfile(screen());
    expect(html).not.toContain('Overview');
    expect(html).not.toContain('How they voted');
    expect(html).toContain('Who funds them, biggest first');
  });

  test('lists votes newest first with their sources, ten then a button for the rest', () => {
    const positions = Array.from({ length: 12 }, () => 'yes');
    const html = renderProfile(screen(), { extras: extras(positions) });
    expect(html).toContain('How they voted, newest first');
    expect(html).toContain('Placeholder Act 1</div>');
    expect(html).toContain('<strong>Voted yes</strong>');
    expect(html).toContain('<a href="https://clerk.house.gov/evs/2026/roll1.xml" rel="noopener">House roll call 1</a>');
    expect(html).not.toContain('Placeholder Act 11');
    expect(html).toContain('Show all 12 votes');
    expect(renderProfile(screen(), { extras: extras(positions), votes: 12 })).toContain('Placeholder Act 12');
  });

  test('names an amendment by its purpose and skips a vote whose roll call is missing', () => {
    const html = renderProfile(screen(), {
      extras: extras(['no', 'yes'], [roll(1, { swipe_kind: 'amendment', amendment_purpose: 'To cut placeholder funding' })]),
    });
    expect(html).toContain('Amendment: To cut placeholder funding');
    expect(html).not.toContain('roll2.xml');
  });

  test('the compare view keeps to the side-by-side funder rows', () => {
    const html = renderProfile(screen({ challenger: CHALLENGER }), { view: 'compare', extras: extras(['yes']) });
    expect(html).toContain('Frankie Placeholder');
    expect(html).not.toContain('Overview');
    expect(html).not.toContain('How they voted');
  });
});

describe('the money switch, all cycles', () => {
  const ALL = {
    contributions_cents: 300000000, first_cycle: 2016, last_cycle: 2026, funder_count: 40,
    races: [
      { cycle: 2016, contributions_cents: 50000000, campaigns: [{ fec_id: 'H6XX01001', office: 'House', contributions_cents: 50000000, individual_cents: 40000000, committee_cents: 9000000, party_cents: 1000000, own_cents: 0, total_receipts_cents: 60000000, coverage_end_date: '2016-12-31' }] },
      { cycle: 2020, contributions_cents: 250000000, campaigns: [
        { fec_id: 'H6XX01001', office: 'House', contributions_cents: 100000000, individual_cents: 80000000, committee_cents: 20000000, party_cents: 0, own_cents: 250000, total_receipts_cents: null, coverage_end_date: null },
        { fec_id: 'P00000001', office: 'President', contributions_cents: 150000000, individual_cents: 150000000, committee_cents: 0, party_cents: 0, own_cents: 0, total_receipts_cents: 150000000, coverage_end_date: '2020-12-31' },
      ] },
    ],
    funders: [{
      committee_id: 'C00000009', name: 'PLACEHOLDER <PAC>', amount_cents: 1500000, gift_count: 2, first_cycle: 2016, last_cycle: 2020,
      gifts: [{ source_id: '4100', cycle: 2016, contribution_date: '2016-03-01', amount_cents: 500000, image_number: '201603019000000001', earmarked: false }],
    }],
  };

  test('is left out when the member has no race on file', () => {
    expect(renderProfile(screen())).not.toContain('data-money');
  });

  test('opens on this campaign, with All cycles beside it', () => {
    const html = renderProfile(screen({ all_cycles: ALL }));
    expect(html).toContain('data-money="campaign" aria-selected="true"');
    expect(html).toContain('data-money="all" aria-selected="false"');
    expect(html).toContain('Who funds them, biggest first');
    expect(html).not.toContain('pf-race');
  });

  test('all cycles shows the lifetime total and one bar per cycle, newest first, each opening its campaigns', () => {
    const html = renderProfile(screen({ all_cycles: ALL }), { money: 'all' });
    expect(html).toContain('<b>$3,000,000</b><span class="xs mut">Raised from people, committees and parties, every race');
    expect(html).toContain('Cycles with a campaign, 2015–2026');
    expect(html.indexOf('2019–20')).toBeLessThan(html.indexOf('2015–16'));
    expect(html).toContain('<i style="width:100%">');
    expect(html).toContain('<i style="width:20%">');
    expect(html).toContain('href="https://www.fec.gov/data/candidate/P00000001/?cycle=2020"');
    expect(html).toContain('President · P00000001');
    expect(html).toContain('From people $400,000 · from committees $90,000 · from parties $10,000');
    expect(html).toContain('All receipts $600,000');
    expect(html).toContain('Report date not filed');
  });

  test('a campaign shows the candidate own money on its own line, outside the total, and only when there is some', () => {
    const html = renderProfile(screen({ all_cycles: ALL }), { money: 'all' });
    expect(html).toContain('Their own money $2,500, not counted in the total');
    expect(html.match(/Their own money/g)?.length).toBe(1);
    expect(html).toContain('<b>$3,000,000</b>');
  });

  test('all cycles lists lifetime funders with each gift, its cycle and filing, and says how many it leaves out', () => {
    const html = renderProfile(screen({ all_cycles: ALL }), { money: 'all' });
    expect(html).toContain('Funder 1: PLACEHOLDER &#60;PAC&#62;');
    expect(html).toContain('2 filed gifts, 2015–2020');
    expect(html).toContain('2015–16 · FEC row 4100');
    expect(html).toContain('The 1 biggest of 40 committees that gave.');
    expect(html).not.toContain('Pro-Israel PACs');
  });

  test('the compare view stays on this campaign', () => {
    const html = renderProfile(screen({ all_cycles: ALL, challenger: CHALLENGER }), { view: 'compare', money: 'all' });
    expect(html).not.toContain('data-money');
    expect(html).not.toContain('every race');
  });
});

describe('a conduit funder', () => {
  const CONDUIT = funder(2, {
    name: 'PLACEHOLDER CONDUIT PAC', donor_count: 41,
    donor_blocs: [
      { name: 'No PACs', amount_cents: 3637500, donors: 21 },
      { name: 'Democratic party establishment', amount_cents: 3260000, donors: 9 },
      { name: 'Democratic grassroots groups', amount_cents: 1604500, donors: 10 },
      { name: 'Other PACs', amount_cents: 700000, donors: 1 },
      { name: 'Donors not named in filings', amount_cents: 0, donors: 0 },
    ],
  });

  test('splits the money it passes on by donor bloc, with shares and a link to the method', () => {
    const html = renderProfile(screen({ funders: [CONDUIT] }));
    expect(html).toContain('<span class="pf-tag">conduit</span>');
    expect(html).toContain('Passes on gifts from 41 donors. Who they also give to:');
    expect(html).toContain('<span>No PACs</span><b>40%</b>');
    expect(html).toContain('<span>Democratic party establishment</span><b>35%</b>');
    expect(html).toContain('href="/receipts/app/method#donor-blocs"');
    expect(html).not.toContain('Donors not named in filings');
  });

  test('shows no bar for an ordinary committee', () => {
    expect(donorBlocs(funder(3))).toBe('');
    expect(renderProfile(screen())).not.toContain('pf-tag');
  });
});
