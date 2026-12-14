// Read the floor's scene: the chamber from above, the speaker's spot lit.
import type { PicFn } from '../pictures';
import { LINES, START, type FloorState, type Speaker } from './floor';

function floor(who: Speaker | null): string {
  const on = (k: Speaker) => (who === k ? 'var(--hou)' : 'var(--mid)');
  return `<path d='M60 170 A120 120 0 0 1 300 170' fill='none' stroke='var(--soft)' stroke-width='10' stroke-dasharray='3 5'/><path d='M90 170 A90 90 0 0 1 270 170' fill='none' stroke='var(--soft)' stroke-width='10' stroke-dasharray='3 5'/>` +
    `<rect x='160' y='150' width='40' height='18' rx='3' fill='${on('chair')}'/><rect x='122' y='132' width='16' height='12' rx='2' fill='${on('mgr')}'/><rect x='222' y='132' width='16' height='12' rx='2' fill='${on('opp')}'/>` +
    `<circle cx='104' cy='86' r='6' fill='${who === 'mem' ? 'var(--hou)' : 'var(--soft)'}'/>`;
}

export const FLOOR_PICTURES: Record<number, PicFn> = {
  161: ({ toys }) => {
    const s = (toys.floor as FloorState | undefined) ?? START;
    const line = s.at ? LINES[s.at - 1] : null;
    return { svg: floor(line ? line[0] : null), caption: line ? `${line[1]} is speaking` : 'Debate is about to start' };
  },
  162: () => ({ svg: floor('mem'), caption: 'Predict, then reveal' }),
};
