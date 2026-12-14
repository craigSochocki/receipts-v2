// Whip the votes' scene: your 9 in three columns, sure, wavering and never. Tap one to hear them out.
import { BG, INK, SOFT, box, whipColumn, whipLabels, type Dot, type PicFn } from '../pictures';
import { PARTY, START, isYes, yesCount, type WhipState } from './whip';

export const WHIP_PICTURES: Record<number, PicFn> = {
  16: ({ toys }) => {
    const s = (toys.whip as WhipState | undefined) ?? START;
    return {
      svg: whipLabels(1),
      caption: `${yesCount(s)} of 9 yes. Need 6.`,
      cast: (i): Dot => {
        const fill = isYes(s, i) ? INK : PARTY[i].kind === 'no' && s.selected === i ? BG : SOFT;
        return { ...whipColumn(i), r: 13, f: fill, o: 1, sw: s.selected === i ? 4 : 2, at: { 'data-w': String(i), role: 'button', tabindex: '0', 'aria-label': `Party member ${i + 1}` } };
      },
    };
  },
  17: () => ({ svg: box('A real roll call', false), caption: 'A few broke ranks' }),
  19: () => ({ svg: `<text x="180" y="100" text-anchor="middle" font-size="40" fill="var(--soft)">?</text>`, caption: 'Predict, then reveal' }),
};
