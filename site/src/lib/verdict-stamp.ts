// The verdict stamp on a result (VERDICT.md, "The blend"). The cut-offs are Craig's, Dec 9, 2026, read from the generated
// verdict spec: over 85 earns it, under 50 is not for you, and the range between puts the member on notice. Which stamp a
// result gets is decided in verdict-score.ts; this only draws it.

import spec from './verdict-spec.generated.json';

export type Verdict = 'earned' | 'notice' | 'not_for_you' | 'none';

const LABELS: Record<string, Verdict> = { 'EARNED IT': 'earned', 'ON NOTICE': 'notice', 'NOT FOR YOU': 'not_for_you' };

export function verdictOf(stamp: string | null): Verdict {
  if (stamp === null) return 'none';
  const found = LABELS[stamp];
  if (found === undefined) throw new Error(`no stamp drawn for ${stamp}`);
  return found;
}

export const EARNED_OVER = spec.stamps.find((stamp) => stamp.above !== undefined)?.above as number;
export const NOT_FOR_YOU_UNDER = spec.stamps.find((stamp) => stamp.below !== undefined)?.below as number;

const FACES: Record<Verdict, string> = {
  earned: '<div class="seal" role="img" aria-label="Earned it"><span class="ck">✓</span>EARNED<br>IT</div>',
  notice: '<div class="notice" role="img" aria-label="On notice"><b>NOTICE</b><span>On notice</span></div>',
  not_for_you: '<div class="stamp nfy" role="img" aria-label="Not for you">NOT FOR YOU</div>',
  none: '<div class="stamp grey">NO SCORE</div>',
};

export function renderStamp(score: number | null, stamp: string | null): string {
  const under = score === null
    ? '<div class="xs mut" style="text-align: center">No bill you rated has a vote that counts from this member, so there is no score yet.</div>' : '';
  return `<div class="vstamp">${FACES[verdictOf(stamp)]}` +
    `<div class="pct">${score === null ? 'NO VERDICT SCORE' : `Verdict score: ${score} of 100`}</div>${under}</div>`;
}
