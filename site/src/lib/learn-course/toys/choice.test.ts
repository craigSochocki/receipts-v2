import { describe, expect, it } from 'vitest';
import { STEPS } from '../steps';
import { TOY_PICTURES } from '../toys';
import { CHOICES, LEVEL_CHECKS } from './choice';

describe('the level 2-7 choices', () => {
  const choiceSteps = STEPS.filter((step) => step.toy === 'choice').map((step) => step.n);

  it('gives every choice step a choice or a check, and a picture', () => {
    for (const n of choiceSteps) {
      expect(CHOICES[n] ?? LEVEL_CHECKS[n], `step ${n}`).toBeDefined();
      expect(TOY_PICTURES[n], `step ${n}`).toBeDefined();
    }
  });

  it('leaves no choice without a step', () => {
    for (const n of [...Object.keys(CHOICES), ...Object.keys(LEVEL_CHECKS)]) expect(choiceSteps).toContain(Number(n));
  });
});
