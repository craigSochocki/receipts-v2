// The hand-picked real moments in the Learn course, keyed by step number (Craig's picks, Dec 14, 2026;
// candidates and reasons in the "Learn: real bill and moment candidates" doc). Every figure was read
// from an official record linked in `sources`: Clerk roll calls, the Senate's own records, the
// Congressional Record, or GPO bill status. `still` names the part that is not wired to the record yet;
// it keeps its PLACEHOLDER label. Lines are trusted constant markup: only <p> and <b>.

export interface Source {
  label: string;
  url: string;
}

export interface RealMoment {
  lines: string[];
  sources: Source[];
  still?: string;
}

const congressGov = (congress: number, kind: 'house-bill' | 'senate-bill', n: number) =>
  `https://www.congress.gov/bill/${congress}th-congress/${kind}/${n}`;

export const REAL_MOMENTS: Record<number, RealMoment> = {
  // Push a bill, level 1: a bill that died in committee.
  7: {
    lines: [
      '<p><b>House, 2023.</b> H.R. 1279, the Sunshine Protection Act of 2023, would have made daylight saving time permanent. Rep. Vern Buchanan (R-FL) introduced it on March 1, 2023, and 38 members signed on as cosponsors.</p>',
      '<p>It went to the Energy and Commerce Committee and never got a committee vote. A petition to force it out of committee, filed November 14, 2024, never got a vote either. The bill died when that Congress ended.</p>',
    ],
    sources: [
      { label: 'Congress.gov', url: congressGov(118, 'house-bill', 1279) },
      { label: 'Bill status (GPO)', url: 'https://www.govinfo.gov/bulkdata/BILLSTATUS/118/hr/BILLSTATUS-118hr1279.xml' },
    ],
  },
  // Push a bill, level 2: the other room changes the bill, then both rooms vote on one version.
  1021: {
    lines: [
      '<p><b>H.R. 3935, the FAA reauthorization.</b> The House passed its version 351 to 69 on July 20, 2023. The Senate swapped in its own text and passed that 88 to 4 on May 9, 2024.</p>',
      "<p>The House then agreed to the Senate's version 387 to 26 on May 15, 2024, and it became law the next day. Members of both parties voted no on each House vote.</p>",
    ],
    sources: [
      { label: 'House vote, July 2023', url: 'https://clerk.house.gov/evs/2023/roll364' },
      { label: 'Senate vote (Congressional Record)', url: 'https://www.govinfo.gov/content/pkg/CREC-2024-05-09/pdf/CREC-2024-05-09-dailydigest.pdf' },
      { label: 'House vote, May 2024', url: 'https://clerk.house.gov/evs/2024/roll200' },
      { label: 'Bill status (GPO)', url: 'https://www.govinfo.gov/bulkdata/BILLSTATUS/118/hr/BILLSTATUS-118hr3935.xml' },
    ],
    still: "your rep's vote on the final version.",
  },
  // Level 4, Push a bill: cloture.
  1041: {
    lines: [
      '<p><b>Senate, May 8, 2025.</b> A cloture vote to take up S. 1582, the GENIUS Act, a bill setting rules for stablecoins, failed 48 to 49, short of the 60 it needed. Majority Leader Thune switched his own vote to no, which let him bring the vote back later.</p>',
      '<p>On May 19, 2025, a second cloture vote passed 66 to 32, with 16 Democrats and independents voting yes.</p>',
    ],
    sources: [
      { label: 'First vote (Congressional Record)', url: 'https://www.govinfo.gov/link/crec/171/s/2823' },
      { label: 'Second vote (Senate Press Gallery)', url: 'https://www.dailypress.senate.gov/monday-may-19-2025/' },
    ],
  },
  // Be the Speaker, level 1: bills with wide support that never got a House vote, one per party.
  13: {
    lines: [
      '<p><b>Speaker Nancy Pelosi (D), 2022.</b> S. 623, the Sunshine Protection Act of 2021, would have made daylight saving time permanent. The Senate passed it by unanimous consent on March 15, 2022. The House received it the next day and never voted on it.</p>',
      '<p><b>Speaker Mike Johnson (R), 2024.</b> The Senate passed the Kids Online Safety and Privacy Act 91 to 3 on July 30, 2024, and sent it to the House, which never voted on it.</p>',
    ],
    sources: [
      { label: 'S. 623 bill status (GPO)', url: 'https://www.govinfo.gov/bulkdata/BILLSTATUS/117/s/BILLSTATUS-117s623.xml' },
      { label: 'Senate vote, filed under S. 2073 (GPO)', url: 'https://www.govinfo.gov/bulkdata/BILLSTATUS/118/s/BILLSTATUS-118s2073.xml' },
      { label: 'Speaker in 2022', url: 'https://history.house.gov/Congressional-Overview/Profiles/117th/' },
      { label: 'Speaker in 2024', url: 'https://clerk.house.gov/evs/2023/roll527' },
    ],
  },
  // Be the Speaker, level 2: a discharge petition.
  1022: {
    lines: [
      '<p><b>House, December 2025.</b> H.R. 2550, the Protect America\'s Workforce Act, would cancel an executive order that took some federal workers out of union bargaining. Its sponsor, Rep. Jared Golden (D-ME), filed a petition to force a vote, and 218 members signed it, 5 of them Republicans.</p>',
      '<p>The motion to bring it to the floor passed 222 to 200 on December 10, with 13 Republicans voting yes. The bill passed 231 to 195 the next day, with 20 Republicans voting yes.</p>',
    ],
    sources: [
      { label: 'Petition signers (Congressional Record)', url: 'https://www.govinfo.gov/link/crec/171/h/5521' },
      { label: 'Discharge vote', url: 'https://clerk.house.gov/evs/2025/roll321' },
      { label: 'Passage vote', url: 'https://clerk.house.gov/evs/2025/roll332' },
    ],
    still: 'whether your rep signed the petition.',
  },
  // Level 4, Be the Speaker: suspension of the rules.
  1042: {
    lines: [
      '<p><b>House, September 30, 2023.</b> H.R. 5860, a stopgap bill to keep the government funded, came up under suspension, which takes two-thirds and allows no changes. It passed 335 to 91.</p>',
      '<p>209 Democrats and 126 Republicans voted yes; 90 Republicans and 1 Democrat voted no.</p>',
    ],
    sources: [{ label: 'The vote', url: 'https://clerk.house.gov/evs/2023/roll513' }],
  },
  // Whip the votes, level 1: a close vote where a few broke ranks.
  17: {
    lines: [
      '<p><b>House, May 4, 2017.</b> H.R. 1628, the American Health Care Act, passed 217 to 213. Every yes vote came from a Republican.</p>',
      '<p>20 Republicans voted no along with all 193 Democrats.</p>',
    ],
    sources: [{ label: 'The vote', url: 'https://clerk.house.gov/evs/2017/roll256' }],
  },
  // Whip the votes, level 2: members switched while the vote was open.
  1023: {
    lines: [
      '<p><b>House, July 3, 2025.</b> The rule for H.R. 1, the One Big Beautiful Bill Act, needed a majority before the bill itself could come up. The vote stayed open for hours overnight.</p>',
      '<p>The Washington Examiner reported that four Republicans, Thomas Massie, Victoria Spartz, Andrew Clyde and Keith Self, moved to yes around 3:20 AM. The rule passed 219 to 213 at 3:23 AM, with Brian Fitzpatrick the only Republican no.</p>',
    ],
    sources: [
      { label: 'The vote', url: 'https://clerk.house.gov/evs/2025/roll189' },
      { label: 'Who switched (news report)', url: 'https://www.washingtonexaminer.com/?p=3461887' },
    ],
    still: 'whether your rep switched. Official roll calls record only the final vote.',
  },
  // Level 4, Whip the votes: motion to table.
  1043: {
    lines: [
      '<p><b>House, May 8, 2024.</b> A member moved to remove Speaker Mike Johnson. The House voted 359 to 43 to table the motion, setting it aside without a vote on removing him.</p>',
      '<p>196 Republicans and 163 Democrats voted to table. 11 Republicans and 32 Democrats voted no, and 7 Democrats voted present.</p>',
    ],
    sources: [{ label: 'The vote', url: 'https://clerk.house.gov/evs/2024/roll188' }],
  },
  // Be the member, level 1: members split in a pattern on a party vote.
  21: {
    lines: [
      '<p><b>House, December 19, 2017.</b> The final version of H.R. 1, the Tax Cuts and Jobs Act, passed 227 to 203. Every Democrat who voted voted no, and 12 Republicans voted no.</p>',
      '<p>11 of those 12 Republicans came from three states: New York (5), New Jersey (4) and California (2). The twelfth was from North Carolina.</p>',
    ],
    sources: [
      { label: 'The vote', url: 'https://clerk.house.gov/evs/2017/roll692' },
      { label: 'Members by state', url: 'https://clerk.house.gov/Votes/2017692' },
    ],
    still: 'how your rep voted on it.',
  },
  // Level 4, Be the member: motion to recommit.
  1044: {
    lines: [
      '<p><b>House, February 27, 2019.</b> Before the final vote on H.R. 8, the Bipartisan Background Checks Act, a motion to recommit with instructions, which carried a change to the bill, passed 220 to 209.</p>',
      '<p>194 Republicans and 26 Democrats voted yes; 208 Democrats and 1 Republican voted no.</p>',
    ],
    sources: [{ label: 'The vote', url: 'https://clerk.house.gov/evs/2019/roll098' }],
  },
};
