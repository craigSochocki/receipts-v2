// The verdict stamp on a result (SPEC.md, Door 2). The cut-offs are Craig's, Dec 9, 2026: over 85% earns it, under 50%
// is not for you, and the range between puts the member on notice. A match percent is whole numbers, so "over 85" is 86.

export type Verdict = 'earned' | 'notice' | 'not_for_you' | 'none';

export const EARNED_OVER = 85;
export const NOT_FOR_YOU_UNDER = 50;

export function verdictOf(percent: number | null): Verdict {
  if (percent === null) return 'none';
  if (percent > EARNED_OVER) return 'earned';
  return percent < NOT_FOR_YOU_UNDER ? 'not_for_you' : 'notice';
}

const FACES: Record<Verdict, string> = {
  earned: '<div class="seal" role="img" aria-label="Earned it"><span class="ck">✓</span>EARNED<br>IT</div>',
  notice: '<div class="notice" role="img" aria-label="On notice"><b>NOTICE</b><span>On notice</span></div>',
  not_for_you: '<div class="stamp nfy" role="img" aria-label="Not for you">NOT FOR YOU</div>',
  none: '<div class="stamp grey">NO SCORE</div>',
};

export function renderStamp(percent: number | null, counted: number): string {
  const under = percent === null
    ? 'No bill you rated has a yes or no vote from this member, so there is no match score.'
    : `on ${counted} ${counted === 1 ? 'bill' : 'bills'} you rated`;
  return `<div class="vstamp">${FACES[verdictOf(percent)]}` +
    `<div class="pct">${percent === null ? 'NO MATCH SCORE' : `Matches you: ${percent}%`}</div>` +
    `<div class="xs mut" style="text-align: center">${under}</div></div>`;
}
