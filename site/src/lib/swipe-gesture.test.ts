import { describe, expect, it } from 'vitest';
import { choiceOf, stampOpacity } from './swipe-gesture';

describe('choiceOf', () => {
  it('needs a pull past the threshold', () => {
    expect(choiceOf(40, 10)).toBe(null);
    expect(choiceOf(120, 10)).toBe('support');
    expect(choiceOf(-120, 10)).toBe('oppose');
  });
  it('reads a mostly downward pull as skip', () => {
    expect(choiceOf(30, 130)).toBe('skip');
    expect(choiceOf(130, 100)).toBe('support');
  });
});

describe('stampOpacity', () => {
  it('shows only the stamp the card is heading toward', () => {
    expect(stampOpacity(45, 0)).toEqual({ support: 0.5, oppose: 0, skip: 0 });
    expect(stampOpacity(-200, 0)).toEqual({ support: 0, oppose: 1, skip: 0 });
    expect(stampOpacity(5, 45)).toEqual({ support: 0, oppose: 0, skip: 0.5 });
  });
});
