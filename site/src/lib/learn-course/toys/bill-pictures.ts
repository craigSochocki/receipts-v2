// Push a bill's scenes: the three ideas, the committee of 3 and the room of 9 (tap a dot to ask it).
import { BG, BILL, BILL_CHIP, COMMITTEE_SEATS, INK, MINI, SOFT, committeeFrame, esc, type Dot, type PicFn } from '../pictures';
import { IDEAS, MEMBERS, NEED, START, voteOf, type BillState, type Room } from './bill';

const billOf = (toys: Record<string, unknown>) => (toys.bill as BillState | undefined) ?? START;

// A member's fill: grey until asked, then filled for yes and hollow for no.
const fill = (s: BillState, k: Room, i: number) => (s.asked[k].includes(i) ? (voteOf(s, k, i) ? INK : BG) : SOFT);

const tally = (s: BillState, k: Room) => {
  const yes = s.asked[k].filter((i) => voteOf(s, k, i)).length;
  return `${s.asked[k].length} of ${MEMBERS[k].length} asked, ${yes} yes so far. Need ${NEED[k]}.`;
};

const tappable = (k: Room, i: number, label: string) => ({ [`data-m`]: `${k}${i}`, role: 'button', tabindex: '0', 'aria-label': label });

export const BILL_PICTURES: Record<number, PicFn> = {
  1: ({ toys }) => {
    const s = billOf(toys);
    return {
      svg: IDEAS.map((idea, i) => ((s.id ? s.id === idea.id : i === 1) ? BILL(45 + i * 105, 40, 60, 78, s.id ? 3 : 1.5) : `<rect x="${45 + i * 105}" y="40" width="60" height="78" rx="4" fill="var(--card)" stroke="var(--mid)"/>`)).join('') +
        IDEAS.map((idea, i) => `<text x="${75 + i * 105}" y="140" text-anchor="middle" font-size="11" fill="var(--ink)">${esc(idea.name.split(' ').slice(0, 2).join(' '))}</text>`).join(''),
      caption: s.name ?? 'Three ideas. Pick one.',
    };
  },
  3: ({ toys }) => {
    const s = billOf(toys);
    return {
      svg: committeeFrame(1) + BILL_CHIP(62, 32),
      caption: tally(s, 'c'),
      cast: (i): Dot => (i < 3
        ? { ...COMMITTEE_SEATS[i], r: 14, f: fill(s, 'c', i), o: 1, sw: 2.5, at: tappable('c', i, `Committee member ${i + 1}`) }
        : { ...MINI[i], r: 9, f: SOFT, o: 0.15, sw: 1 }),
    };
  },
  4: ({ toys }) => {
    const s = billOf(toys);
    return {
      svg: BILL_CHIP(168, 34),
      caption: tally(s, 'r'),
      cast: (i): Dot => ({ ...MINI[i], r: 13, f: fill(s, 'r', i), o: 1, sw: 2.5, at: tappable('r', i, `Member ${i + 1}`) }),
    };
  },
  9: () => ({ svg: `<text x="180" y="100" text-anchor="middle" font-size="40" fill="var(--soft)">?</text>`, caption: 'Predict, then reveal' }),
};
