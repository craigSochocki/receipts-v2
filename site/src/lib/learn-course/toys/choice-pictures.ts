// Scenes for the level 2-7 choices: a room of 9, both rooms, a row of boxes, pulls, or the full House.
import { chambers, pulls, room9, row, yesFill, type PicFn } from '../pictures';
import { CHOICES, LEVEL_CHECKS, type ChoiceState, type ChoiceToy } from './choice';

function scene(toy: ChoiceToy, shown: ChoiceToy['options'][number][2] | null): string {
  const p = toy.picture;
  if (p.kind === 'two') {
    const [a, b] = (shown ?? p.start) as [number, number];
    return room9(95, 150, 0.42, yesFill(a, 'var(--hou)'), 'House', `${a} of 9`) + room9(265, 150, 0.42, yesFill(b, 'var(--sen)'), 'Senate', `${b} of 9`);
  }
  if (p.kind === 'row') return row(p.labels, (shown ?? -1) as number);
  if (p.kind === 'pulls') return pulls(p.labels, (shown ?? []) as number[]);
  if (p.kind === 'big') return chambers('h', { repIdx: null, st: null });
  const n = (shown ?? p.start) as number;
  return room9(180, 150, 0.8, yesFill(n, p.colour === 'sen' ? 'var(--sen)' : 'var(--hou)'), p.label ?? 'The room', `${n} of 9`);
}

export const CHOICE_PICTURES: Record<number, PicFn> = {};

for (const [n, toy] of Object.entries(CHOICES)) {
  CHOICE_PICTURES[Number(n)] = ({ toys }) => {
    const picked = ((toys.choice as ChoiceState | undefined) ?? {})[n];
    return { svg: scene(toy, picked === undefined ? null : toy.options[picked][2]), caption: picked === undefined ? 'Pick one' : 'Your choice' };
  };
}

for (const n of Object.keys(LEVEL_CHECKS)) {
  CHOICE_PICTURES[Number(n)] = () => ({ svg: `<text x="180" y="100" text-anchor="middle" font-size="40" fill="var(--soft)">?</text>`, caption: 'Predict, then reveal' });
}

