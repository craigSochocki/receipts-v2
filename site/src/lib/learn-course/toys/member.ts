// Be the member (steps 20, 22): your district wants yes; your party and your donors want no.
export const PULLS = [{ name: 'District', wants: 1 }, { name: 'Party', wants: 0 }, { name: 'Donors', wants: 0 }];

export interface MemberState {
  vote: 0 | 1 | null;
  guess: number | null;
}

export const START: MemberState = { vote: null, guess: null };

// The pulls a vote went against, by index.
export const hurt = (vote: 0 | 1 | null) => (vote === null ? [] : PULLS.flatMap((p, i) => (p.wants !== vote ? [i] : [])));

export const CHECK_OPTIONS = ['The district', 'The party', 'It is about even'];
export const CHECK_ANSWER = 1;
