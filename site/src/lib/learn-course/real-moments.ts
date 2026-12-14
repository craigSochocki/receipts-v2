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
};
