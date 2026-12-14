// Level 4's scenes: the Senate room for cloture, two bills for suspension, your party, two pulls.
import { pulls, room9, yesFill, type PicFn } from '../pictures';
import { START, clotureYes, type Level4State } from './level4';

const stateOf = (toys: Record<string, unknown>) => (toys.level4 as Level4State | undefined) ?? START;

export const LEVEL4_PICTURES: Record<number, PicFn> = {
  1041: ({ toys }) => {
    const y = clotureYes(stateOf(toys));
    return { svg: room9(180, 150, 0.8, yesFill(y, 'var(--sen)'), 'Senate room', `${y} of 9, need 6`), caption: 'Ending debate takes 6 of 9' };
  },
  1042: () => ({ svg: room9(95, 150, 0.42, yesFill(5, 'var(--hou)'), 'Highway repairs', '5 of 9') + room9(265, 150, 0.42, yesFill(9, 'var(--hou)'), 'Post office name', '9 of 9'), caption: 'Fast track needs 6 of 9' }),
  1043: ({ toys }) => {
    const pick = stateOf(toys).table, n = pick === 'tab' ? 7 : 4;
    return { svg: room9(180, 150, 0.8, yesFill(n, 'var(--hou)'), 'Your party', pick ? `${n} of 9 with you` : 'Tap a choice'), caption: pick === 'tab' ? 'Tabled' : 'A hostile change' };
  },
  1044: ({ toys }) => {
    const v = stateOf(toys).recommit;
    return { svg: pulls(['District', 'Party'], v === '1' ? [1] : v === '0' ? [0] : [], 80, 200), caption: v ? 'Hollow bar = a pull you went against' : 'Two pulls, one vote' };
  },
  1046: () => ({ svg: `<text x="180" y="100" text-anchor="middle" font-size="40" fill="var(--soft)">?</text>`, caption: 'Predict, then reveal' }),
};
