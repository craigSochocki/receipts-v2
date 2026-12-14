// Be the member's scene: three pulls as bars; a pull the vote went against goes hollow.
import { pulls, type PicFn } from '../pictures';
import { PULLS, START, hurt, type MemberState } from './member';

export const MEMBER_PICTURES: Record<number, PicFn> = {
  20: ({ toys }) => {
    const s = (toys.member as MemberState | undefined) ?? START;
    return { svg: pulls(PULLS.map((p) => p.name), hurt(s.vote)), caption: s.vote === null ? 'Three pulls, one vote' : 'Hollow bar = a pull you went against' };
  },
  22: () => ({ svg: `<text x="180" y="100" text-anchor="middle" font-size="40" fill="var(--soft)">?</text>`, caption: 'Predict, then reveal' }),
};
