// Follow a dollar's scene: four stops on a line; tap the next one to move the dollar.
import { INK, SOFT, type PicFn } from '../pictures';
import { LAST, START, STOPS, type DollarState } from './dollar';

export const DOLLAR_PICTURES: Record<number, PicFn> = {
  23: ({ toys }) => {
    const s = (toys.dollar as DollarState | undefined) ?? START;
    return {
      svg: STOPS.map((t, i) => `<g data-dstop="${i}" class="dot" tabindex="0" role="button" aria-label="${t}"><circle cx="${45 + i * 90}" cy="80" r="22" fill="${i <= s.at ? INK : SOFT}"/><text x="${45 + i * 90}" y="130" text-anchor="middle" font-size="12" fill="var(--ink)">${t}</text></g>`).join('') +
        STOPS.slice(1).map((_, i) => `<line x1="${67 + i * 90}" y1="80" x2="${113 + i * 90}" y2="80" stroke="var(--mid)" stroke-width="2"/>`).join('') +
        `<text x="${45 + s.at * 90}" y="85" text-anchor="middle" font-size="16" font-weight="700" fill="var(--card)" pointer-events="none">$</text>`,
      caption: s.at >= LAST ? 'Match, not proof' : `Stop ${s.at + 1} of 4`,
    };
  },
  25: () => ({ svg: `<text x="180" y="100" text-anchor="middle" font-size="40" fill="var(--soft)">?</text>`, caption: 'Predict, then reveal' }),
};
