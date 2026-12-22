import { describe, expect, test } from 'vitest';
import { billSquares, donorBlocs, perDollar, type ProfileExtras, raisedCents, renderProfile } from './app-profile';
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


const LR = { score: -0.2, congress: 119, chamber: 'Senate' as const, party: 'DEM' as const, party_middle: -0.4, party_low: -0.6, party_high: -0.2 };

describe('the receipt card', () => {
  test('shows the portrait by Bioguide ID, the name and a plain meta line', () => {
    const html = renderProfile(screen());
    expect(html).toContain('src="https://unitedstates.github.io/images/congress/225x275/P000001.jpg"');
    expect(html).toContain('450x550/P000001.jpg 2x');
    expect(html).toContain('alt="Portrait of Alex Placeholder"');
    expect(html).toContain('<p class="pf-meta">Michigan Democrat · MI-01 · Representative since 2021</p>');
    expect(html).toContain('<a class="pf-back" href="/receipts/app/explore">‹ House</a>');
  });

  test('a snapshot that omits the fields reads the same as one that files them null', () => {
    const omitted = screen({ bioguide_id: undefined as unknown as null, chamber_since: undefined as unknown as null });
    const html = renderProfile(omitted);
    expect(html).toContain('<p class="pf-meta">Michigan Democrat · MI-01 · Representative</p>');
    expect(html).not.toContain('undefined');
    expect(html).not.toContain('<img');
  });

  test('a senator reads as one, and a missing portrait leaves an empty frame', () => {
    const html = renderProfile(screen({ candidate_id: 'S6GA00001', state: 'GA', district: null, bioguide_id: null, chamber_since: null }));
    expect(html).toContain('<p class="pf-meta">Georgia Democrat · Senator</p>');
    expect(html).toContain('<span class="pf-pic" aria-hidden="true"></span>');
    expect(html).not.toContain('<img');
    expect(html).toContain('‹ Senate');
  });

  test('the ruler puts the party band, its middle and the member on one line, and says which side', () => {
    const html = renderProfile(screen({ left_right: LR }));
    expect(html).toContain('<span class="pf-band pc-d" style="left:20.0%;width:20.0%"></span>');
    expect(html).toContain('<span class="pf-tick pc-d" style="left:30.0%"></span>');
    expect(html).toContain('<i class="pf-dot" style="left:40.0%"></i>');
    expect(html).toContain('Right of party middle ›');
    expect(html).toContain('right of the middle of Senate Democrats, -0.40');
    expect(html).toContain('href="https://voteview.com/"');
  });

  test('the same rule for every party: left of a Republican middle reads Left', () => {
    const html = renderProfile(screen({ party: 'REP', left_right: { ...LR, party: 'REP', score: 0.3, party_middle: 0.5, party_low: 0.3, party_high: 0.7 } }));
    expect(html).toContain('pf-band pc-r');
    expect(html).toContain('Left of party middle ›');
  });

  test('without party figures the dot stands alone, and a score past the edge stays on the line', () => {
    const html = renderProfile(screen({ left_right: { ...LR, score: 1.2, party_middle: null, party_low: null, party_high: null } }));
    expect(html).not.toContain('pf-band');
    expect(html).toContain('<i class="pf-dot" style="left:100.0%"></i>');
    expect(html).toContain('Where their votes sit ›');
  });

  test('is left out when Voteview has no score for the member', () => {
    expect(renderProfile(screen())).not.toContain('pf-rl');
  });
});

describe('the written summary', () => {
  test('sits in the card, labeled AI-written, each claim a solid underline over its record', () => {
    const html = renderProfile(screen({ summary: SUMMARY }));
    expect(html.indexOf('pf-sum')).toBeLessThan(html.indexOf('Who funds them?'));
    expect(html).toContain('AI-written · ');
    expect(html).toContain('AI-written, two AI reads agreed.');
    expect(html).toContain('Alex Placeholder has <button type="button" class="pf-us" data-claim aria-expanded="false" aria-controls="pf-claim-0-0">raised $2.1 million</button>');
    expect(html).toContain('<div class="figs" id="pf-claim-0-0" hidden><p>$1,300,000 from people (itemized) <a class="lnk" href="/receipts/app/member?id=H6XX01001">');
    expect(html).toContain(' &#60;b&#62;so far&#60;/b&#62;.');
  });

  test('is left out when no sentence holds tonight', () => {
    expect(renderProfile(screen())).not.toContain('AI-written');
    expect(renderProfile(screen({ summary: { ...SUMMARY, sentences: [] } }))).not.toContain('AI-written');
  });

  test('links a claim only to this site', () => {
    const outside = { ...SUMMARY.sentences[0], claims: [{ ...SUMMARY.sentences[0].claims[0], link: 'https://example.com' }] };
    expect(renderProfile(screen({ summary: { ...SUMMARY, sentences: [outside] } }))).not.toContain('example.com');
  });
});

describe('the challenger toggle', () => {
  test('shows no compare link until a challenger files', () => {
    expect(renderProfile(screen())).not.toContain('data-view');
    expect(renderProfile(screen(), { view: 'compare' })).not.toContain('Frankie');
  });

  test('says no challenger has filed when none has, and drops the line once one does', () => {
    expect(renderProfile(screen())).toContain('No challenger has filed for this seat\'s next election yet.');
    expect(renderProfile(screen({ challenger: CHALLENGER }))).not.toContain('No challenger has filed');
  });

  test('lands on the member alone once a challenger files, with a link to compare', () => {
    const html = renderProfile(screen({ challenger: CHALLENGER }));
    expect(html).not.toContain('Frankie Placeholder');
    expect(html).toContain('data-view="compare">Compare with challenger ›</button>');
  });

  test('the compare view puts the challenger beside the member, with a dash where the funder gave them nothing', () => {
    const html = renderProfile(screen({ challenger: CHALLENGER, other_challengers: 2 }), { view: 'compare' });
    expect(html).toContain('data-view="profile">‹ Back to profile</button>');
    expect(html).toContain('Frankie Placeholder');
    expect(html).toContain('raised $12,000 · 2 others have filed');
    expect(html).toContain('<div class="pf-money">—</div><p class="xs mut">No votes yet.</p>');
  });

  test('never links a non-https source and escapes names', () => {
    const html = renderProfile(screen({ funders: [funder(3, { name: '<b>PAC</b>' })], challenger: { ...CHALLENGER, display_name: null } }), { view: 'compare' });
    expect(html).toContain('&#60;b&#62;PAC&#60;/b&#62;');
    expect(html).toContain('Name not filed');
    const unsafe = { ...LOBBIED.bills[0], congressgov_url: 'javascript:alert(1)' };
    expect(renderProfile(screen({ funders: [{ ...LOBBIED, bills: [unsafe] }] }))).not.toContain('javascript:');
  });
});

describe('funder rows', () => {
  test('a row holds the name, the money and one square per bill it lobbied on, opening to its gifts and votes', () => {
    const html = renderProfile(screen());
    expect(html).toContain('<span class="pf-fr-n">PLACEHOLDER PAC 1</span><b>$4,999.99</b>');
    expect(html).toContain('aria-label="Voted on 1 of the 3 bills it lobbied on"><i class="on"></i><i class="nv"></i><i class="nv"></i>');
    expect(html).toContain('1 of 3 ›');
    expect(html).toContain('<span class="pf-fid-s">FEC row 410001 ·</span>');
    expect(html).toContain('<span class="pf-fid-s">image 202604159000000102</span>');
    expect(html).toContain('<strong>Voted no</strong>');
    expect(html).toContain('<a href="https://clerk.house.gov/evs/2026/roll002.xml" rel="noopener">House roll call 2</a>');
    expect(html).toContain('<a href="https://lda.gov/filings/public/filing/abc/print/" rel="noopener">filing 1</a>');
    expect(html).toContain('not voted · Bills, not sides');
    expect(html).toContain('not which side it took');
  });

  test('a bill where they missed every vote is a hollow square, and long rows cap with a count', () => {
    const missed = { ...LOBBIED.bills[0], votes: [{ ...LOBBIED.bills[0].votes[0], position: 'not_voting' }] };
    expect(billSquares({ ...LOBBIED, bills: [missed] })).toContain('<i class="ms"></i>');
    expect(billSquares({ ...LOBBIED, bills: [missed] })).toContain('0 of 3 ›');
    expect(billSquares({ ...LOBBIED, lobbied_bill_count: 30 })).toContain('<span class="pf-sq-more">+12</span>');
    expect(billSquares(funder(4))).toContain('No lobbying found ›');
  });

  test('shows five funders, then a button for the rest', () => {
    const funders = Array.from({ length: 7 }, (_, i) => funder(i + 1));
    const html = renderProfile(screen({ funders }));
    expect(html).toContain('PLACEHOLDER PAC 5<');
    expect(html).not.toContain('PLACEHOLDER PAC 6<');
    expect(html).toContain('id="funders-all">All 7 funders ›</button>');
    expect(renderProfile(screen({ funders }), { funders: 7 })).toContain('PLACEHOLDER PAC 7<');
  });

  test('a funder with more gifts than a screenful shows the first ten, with the rest behind a toggle', () => {
    const gifts = Array.from({ length: 25 }, (_, i) => ({
      source_id: `4100${String(i).padStart(2, '0')}`, contribution_date: '2026-03-21', amount_cents: 100, image_number: '202604159000000102', earmarked: false,
    }));
    const html = renderProfile(screen({ funders: [funder(1, { gift_count: 25, gifts })] }));
    expect(html).toContain('data-gifts aria-expanded="false" aria-controls="pf-gifts-C00000001"');
    expect(html).toContain('>Show all 25 gifts</button>');
    expect(html).toContain('<div id="pf-gifts-C00000001" hidden>');
    expect(html.indexOf('FEC row 410009')).toBeLessThan(html.indexOf('id="pf-gifts-C00000001"'));
    expect(html.indexOf('FEC row 410010')).toBeGreaterThan(html.indexOf('id="pf-gifts-C00000001"'));
    expect(renderProfile(screen({ funders: [funder(1)] }))).not.toContain('data-gifts');
  });

  test('a member no committee gave to shows no receipts yet, not $0', () => {
    const html = renderProfile(screen({ funders: [] }));
    expect(html).toContain('No receipts yet');
    expect(html).not.toContain('$0');
  });
});

describe('a conduit funder', () => {
  const CONDUIT = funder(2, {
    name: 'PLACEHOLDER CONDUIT PAC', donor_count: 41, lobbied_bill_count: 5,
    donor_blocs: [
      { name: 'No PACs', amount_cents: 3637500, donors: 21 },
      { name: 'Democratic party establishment', amount_cents: 3260000, donors: 9 },
      { name: 'Democratic grassroots groups', amount_cents: 1604500, donors: 10 },
      { name: 'Other PACs', amount_cents: 700000, donors: 1 },
      { name: 'Donors not named in filings', amount_cents: 0, donors: 0 },
    ],
  });

  test('keeps its tag and donor-bloc bar in view, with no squares', () => {
    const html = renderProfile(screen({ funders: [CONDUIT] }));
    expect(html).toContain('<span class="pf-tag">Conduit</span>');
    expect(html).toContain('Passes on gifts from 41 donors. Who they also give to:');
    expect(html).toContain('<span>No PACs</span><b>40%</b>');
    expect(html).toContain('<span>Democratic party establishment</span><b>35%</b>');
    expect(html).toContain('href="/receipts/app/method#donor-blocs"');
    expect(html).not.toContain('Donors not named in filings');
    expect(html).not.toContain('pf-sq');
    expect(html).not.toContain('Bills, not sides');
  });

  test('shows no bar for an ordinary committee', () => {
    expect(donorBlocs(funder(3))).toBe('');
    expect(renderProfile(screen())).not.toContain('pf-tag');
  });
});

describe('the funding bars', () => {
  const ALL = {
    contributions_cents: 300000000, first_cycle: 2016, last_cycle: 2026, funder_count: 40,
    races: [
      { cycle: 2016, contributions_cents: 50000000, campaigns: [{ fec_id: 'H6XX01001', office: 'House', contributions_cents: 50000000, individual_cents: 40000000, committee_cents: 9000000, party_cents: 1000000, own_cents: 0, total_receipts_cents: 60000000, coverage_end_date: '2016-12-31' }] },
      { cycle: 2026, contributions_cents: 1250000, campaigns: [
        { fec_id: 'H6XX01001', office: 'House', contributions_cents: 1250000, individual_cents: 1000000, committee_cents: 250000, party_cents: 140000, own_cents: 250000, total_receipts_cents: null, coverage_end_date: null },
      ] },
    ],
    funders: [{
      committee_id: 'C00000009', name: 'PLACEHOLDER <PAC>', amount_cents: 1500000, gift_count: 2, first_cycle: 2016, last_cycle: 2020,
      gifts: [{ source_id: '4100', cycle: 2016, contribution_date: '2016-03-01', amount_cents: 500000, image_number: '201603019000000001', earmarked: false }],
    }],
  };
  const OUTSIDE = { campaign_for_cents: 400000, campaign_against_cents: 700000, all_for_cents: 0, all_against_cents: 0 };

  test('figures each kind of money per $1 from people, with a dash when people gave nothing', () => {
    expect(perDollar(250000, 1000000)).toBe('25¢');
    expect(perDollar(1100000, 1000000)).toBe('$1.10');
    expect(perDollar(10, 1000000)).toBe('<1¢');
    expect(perDollar(0, 1000000)).toBe('0¢');
    expect(perDollar(500, 0)).toBe('—');
  });

  test('this term reads the current race, with outside money split for them and against their rival', () => {
    const html = renderProfile(screen({ all_cycles: ALL, outside: OUTSIDE }));
    expect(html).toContain('data-money="campaign" aria-selected="true">This term</button>');
    expect(html).toContain('data-money="all" aria-selected="false">Lifetime</button>');
    expect(html).toContain('aria-label="People: $10,000, $1.00 per $1 from people"');
    expect(html).toContain('aria-label="PACs: $2,500, 25¢ per $1 from people"');
    expect(html).toContain('<i class="pc-d" style="width:12.7%"></i>');
    expect(html).toContain('<i class="k" style="width:36.4%"></i><i class="h" style="width:63.6%"></i>');
    expect(html).toContain('$1.10');
    expect(html).toContain('this money was never given to the member');
    expect(html).toContain('Lighter: spent against their rival');
    expect(html).toContain('Their own money, $2,500, is left out.');
    expect(html).toContain('href="https://www.fec.gov/data/candidate/H6XX01001/?cycle=2026"');
  });

  test('lifetime adds every race and lists lifetime funders with each gift and its cycle', () => {
    const html = renderProfile(screen({ all_cycles: ALL }), { money: 'all' });
    expect(html).toContain('aria-label="People: $410,000, $1.00 per $1 from people"');
    expect(html).not.toContain('Outside groups');
    expect(html).toContain('PLACEHOLDER &#60;PAC&#62;');
    expect(html).toContain('2 gifts, 2015–20 ›');
    expect(html).toContain('2015–16 · </span>');
    expect(html).toContain('<span class="pf-fid-s">FEC row 4100');
    expect(html).toContain('The 1 biggest of 40 committees that gave.');
  });

  test('is left out, switch and all, when the member has no race on file', () => {
    const html = renderProfile(screen());
    expect(html).not.toContain('data-money');
    expect(html).not.toContain('pf-mb');
  });

  test('the compare view stays on this campaign', () => {
    const html = renderProfile(screen({ all_cycles: ALL, challenger: CHALLENGER }), { view: 'compare', money: 'all' });
    expect(html).not.toContain('data-money');
  });
});

describe('the pro-Israel PACs box', () => {
  const PACS = {
    years: '2025-26',
    pacs: [
      { key: 'jstreetpac', name: 'JStreetPAC', source_url: 'https://jstreetpac.org/criteria', kept_cents: 1996900, helped_cents: 0, against_cents: 0 },
      { key: 'aipac_pac', name: 'AIPAC PAC', source_url: 'https://aipac.org/politics', kept_cents: 0, helped_cents: 0, against_cents: 3325000 },
      { key: 'udp', name: 'United Democracy Project', source_url: 'https://aipac.org/politics', kept_cents: 0, helped_cents: 50000000, against_cents: 0 },
    ],
  };

  test('gives each PAC a row with For and Against, a dash for none', () => {
    const html = renderProfile(screen({ pro_israel: PACS }));
    expect(html).toContain('Do pro-Israel PACs back them?');
    expect(html).toContain('JStreetPAC</a></span><b class="pf-a">$19,969</b><b class="pf-z">');
    expect(html).toContain('AIPAC PAC</a></span><b class="pf-z"><span aria-hidden="true">—</span><span class="sr-only">none</span></b><b class="pf-a">$33,250</b>');
    expect(html).toContain('United Democracy Project</a></span><b class="pf-a">$500,000</b>');
    expect(html).toContain('2025-26');
    expect(html).toContain('Against can read low');
    expect(html.indexOf('Who funds them?')).toBeLessThan(html.indexOf('Do pro-Israel PACs'));
  });

  test('is left out when the member has no money on file', () => {
    expect(renderProfile(screen())).not.toContain('pro-Israel');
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
      schema: 'member-votes/1', candidate_id: 'H6XX01001', bioguide_id: 'P000000', filed_thru: '2026-03-05', procedural: [], funding: null,
      votes: positions.map((position, i) => ({ roll: `119-2-H-${i + 1}`, position })),
    },
    rolls: { schema: 'roll-calls/1', filed_thru: '2026-03-05', roll_calls: rolls },
  };
}


describe('the votes', () => {
  const split = (yea: number, nay: number) => [{ party: 'D', yea, nay, present: 0, not_voting: 0 }, { party: 'R', yea: nay, nay: yea, present: 0, not_voting: 0 }];

  test('raised adds itemized gifts from people and committee gifts, and is null when neither is filed', () => {
    expect(raisedCents(member(1000000, 250000))).toBe(1250000);
    expect(raisedCents(member(null, null))).toBeNull();
    expect(raisedCents(null)).toBeNull();
  });

  test('marks each vote against most of their party, and opens on those', () => {
    const rolls = [roll(1, { by_party: split(40, 5) }), roll(2, { by_party: split(2, 45) }), roll(3, { by_party: split(30, 10), swipe_kind: 'amendment', amendment_purpose: 'To cut placeholder funding' })];
    const html = renderProfile(screen(), { extras: extras(['no', 'yes', 'yes'], rolls) });
    expect(html).toContain('Do they vote with their party?');
    expect(html).toContain('aria-label="2 of 3 votes against most Democrats"');
    expect(html).toContain('<i></i><i class="on"></i><i class="on"></i>');
    expect(html).toContain('data-votes="against" aria-selected="true">Against party 2</button>');
    expect(html).toContain('data-votes="all" aria-selected="false">All 3</button>');
    expect(html).toContain('Placeholder Act 1');
    expect(html).not.toContain('Amendment: To cut');
    expect(html).toContain('<b class="pf-vc no">No</b>');
    expect(html).toContain('aria-label="40 Democrats yes, 5 no"');
    expect(html).toContain('<em style="left:94.4%"></em>');
    expect(html).toContain('Yes = pass the bill');
  });

  test('all votes shows every one, three then a button for the rest', () => {
    const positions = ['yes', 'no', 'yes', 'not_voting', 'yes'];
    const rolls = positions.map((_, i) => roll(i + 1, { by_party: split(40, 5) }));
    const html = renderProfile(screen(), { extras: extras(positions, rolls), voteView: 'all' });
    expect(html).toContain('data-votes="all" aria-selected="true"');
    expect(html).toContain('Placeholder Act 3');
    expect(html).not.toContain('Placeholder Act 4');
    expect(html).toContain('id="votes-all">2 more ›</button>');
    expect(renderProfile(screen(), { extras: extras(positions, rolls), voteView: 'all', votes: 5 })).toContain('<b class="pf-vc not_voting">Missed</b>');
  });

  test('without party tallies it lists every vote with its source and no strip', () => {
    const html = renderProfile(screen(), { extras: extras(['no', 'yes']) });
    expect(html).not.toContain('pf-ticks');
    expect(html).not.toContain('data-votes');
    expect(html).toContain('Placeholder Act 1');
    expect(html).toContain('H R 9999 · On Passage · <a href="https://clerk.house.gov/evs/2026/roll1.xml" rel="noopener">House roll call 1</a>');
  });

  test('is left out when its files did not load', () => {
    expect(renderProfile(screen(), { extras: { member: null, votes: null, rolls: null } })).not.toContain('Do they vote');
  });
});
