// Weigh a reform's scene: a balance, with a case on each side once a reform is picked.
import { esc, type PicFn } from '../pictures';
import { REFORMS, START, type ReformState } from './reform';

export const REFORM_PICTURES: Record<number, PicFn> = {
  703: ({ toys }) => {
    const s = (toys.reform as ReformState | undefined) ?? START, picked = REFORMS.find((r) => r.id === s.reform);
    return {
      svg: `<line x1="180" y1="40" x2="180" y2="170" stroke="var(--mid)" stroke-width="2"/><rect x="60" y="${picked ? 70 : 90}" width="240" height="8" rx="3" fill="var(--ink)"/><text x="100" y="140" text-anchor="middle" font-size="12" fill="var(--ink)">For</text><text x="260" y="140" text-anchor="middle" font-size="12" fill="var(--ink)">Against</text>` +
        (picked ? `<rect x="70" y="40" width="60" height="28" rx="5" fill="var(--soft)"/><rect x="230" y="40" width="60" height="28" rx="5" fill="var(--soft)"/>` : ''),
      caption: picked ? esc(picked.name) : 'Evidence on both sides',
    };
  },
  705: () => ({ svg: `<text x="180" y="100" text-anchor="middle" font-size="40" fill="var(--soft)">?</text>`, caption: 'Predict, then reveal' }),
};
