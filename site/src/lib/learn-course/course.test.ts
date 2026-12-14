import { describe, expect, it } from 'vitest';
import { emptyState, openUntil, parseSaved } from './store';
import { JUMPS, LEVELS, ORDER, STEPS, levelBase } from './steps';
import { READING_PICTURES } from './pictures';
import { REAL_MOMENTS } from './real-moments';

describe('the course steps', () => {
  it('numbers every step once', () => {
    expect(new Set(ORDER).size).toBe(ORDER.length);
  });

  it('keeps the seven levels: level 1 in chapter one, then six passes of five toys and a check', () => {
    expect(LEVELS).toHaveLength(6);
    LEVELS.forEach((_, q) => {
      for (let j = 0; j <= 6; j++) expect(ORDER).toContain(levelBase(q) + j);
    });
  });

  it('points every jump link at a step', () => {
    JUMPS.filter((jump) => jump.to !== 'last').forEach((jump) => expect(ORDER).toContain(jump.to));
  });

  it('keeps Read the floor after the dollar check', () => {
    expect(ORDER.indexOf(160)).toBe(ORDER.indexOf(25) + 1);
  });

  it('gives every reading step a picture', () => {
    STEPS.filter((step) => !step.toy).forEach((step) => expect(READING_PICTURES[step.n], `step ${step.n}`).toBeDefined());
  });

  it('labels each real-world stand-in', () => {
    expect(STEPS.find((step) => step.n === 7)?.placeholder).toMatch(/real bill/);
  });
});

describe('gating', () => {
  const order = [1, 2, 3, 4, 5];
  const gates = new Set([2, 4]);

  it('stops at the first play step not yet won', () => {
    expect(openUntil(order, gates, emptyState(1))).toBe(2);
    expect(openUntil(order, gates, { ...emptyState(1), passed: [2] })).toBe(4);
  });

  it('opens everything once every gate is passed', () => {
    expect(openUntil(order, gates, { ...emptyState(1), passed: [2, 4] })).toBe(5);
  });

  it('lets a jump open past a gate, and keeps the next one after it', () => {
    expect(openUntil(order, gates, { ...emptyState(1), jumpedTo: 5 })).toBe(5);
    expect(openUntil(order, gates, { ...emptyState(1), jumpedTo: 3 })).toBe(4);
  });
});

describe('saved progress', () => {
  it('reads what it wrote', () => {
    const saved = JSON.stringify({ passed: [1, 3], jumpedTo: 160, toys: { bill: { id: 'pot' } } });
    expect(parseSaved(saved, 99)).toEqual({ active: 99, passed: [1, 3], jumpedTo: 160, toys: { bill: { id: 'pot' } } });
  });

  it('starts over on a broken save', () => {
    expect(parseSaved('{nope', 99)).toEqual(emptyState(99));
  });
});

describe('the real moments', () => {
  it('sit on steps that exist and cite an https source for each', () => {
    Object.entries(REAL_MOMENTS).forEach(([n, moment]) => {
      expect(ORDER, `step ${n}`).toContain(Number(n));
      expect(moment.sources.length, `step ${n}`).toBeGreaterThan(0);
      moment.sources.forEach((source) => expect(source.url).toMatch(/^https:\/\//));
    });
  });

  it('replace the push-a-bill, Speaker, whip and member stand-ins', () => {
    [7, 1021, 1041, 13, 1022, 1042, 17, 1023, 1043, 21, 1044].forEach((n) => expect(REAL_MOMENTS[n], `step ${n}`).toBeDefined());
  });
});
