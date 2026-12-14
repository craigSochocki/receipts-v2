// Run for the seat (chapter 2, steps 203, 205): pick a district and a way to run, then win the primary
// and the general, 5 of 9 each. Made-up numbers.
export type District = 'safe' | 'swing';
export type Strategy = 'base' | 'mid';

// [primary votes, general votes] out of 9.
const OUTCOMES: Record<District, Record<Strategy, [number, number]>> = {
  safe: { base: [6, 6], mid: [3, 7] },
  swing: { base: [6, 4], mid: [3, 6] },
};

export interface RunState {
  district: District | null;
  strategy: Strategy | null;
  guess: number | null;
}

export const START: RunState = { district: null, strategy: null, guess: null };

export function outcome(s: RunState): { primary: number; general: number } | null {
  if (!s.district || !s.strategy) return null;
  const [primary, general] = OUTCOMES[s.district][s.strategy];
  return { primary, general };
}

export function outcomeLine(s: RunState): string {
  const r = outcome(s);
  if (!r) return '';
  const { primary: p, general: g } = r;
  if (p < 5) return `You lose the primary, ${p} to ${9 - p}.${g >= 5 ? ' You would have won the general.' : ''}`;
  if (g < 5) return `You win the primary, ${p} to ${9 - p}, then lose the general, ${g} to ${9 - g}.`;
  return `You win both: the primary ${p} to ${9 - p}, and the general ${g} to ${9 - g}.`;
}

export const CHECK_OPTIONS = ['The primary', 'The general election'];
export const CHECK_ANSWER = 0;
