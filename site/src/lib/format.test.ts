import { describe, expect, it } from 'vitest';
import { longDate, money, moneyShort, number } from './format';

describe('number', () => {
  it('groups thousands', () => {
    expect(number(4466)).toBe('4,466');
    expect(number(252775)).toBe('252,775');
  });

  it('leaves small counts plain', () => {
    expect(number(662)).toBe('662');
    expect(number(0)).toBe('0');
  });
});

describe('money', () => {
  it('prints whole dollars with no cents', () => {
    expect(money(0)).toBe('$0');
    expect(money(100)).toBe('$1');
    expect(money(7856387600)).toBe('$78,563,876');
    expect(money(98700224600)).toBe('$987,002,246');
  });

  it('prints fractional dollars with two decimals', () => {
    expect(money(150)).toBe('$1.50');
    expect(money(99)).toBe('$0.99');
    expect(money(5)).toBe('$0.05');
    expect(money(123456789)).toBe('$1,234,567.89');
  });

  it('puts the minus sign before the dollar sign', () => {
    expect(money(-100)).toBe('-$1');
    expect(money(-250)).toBe('-$2.50');
  });

  it('never abbreviates, however large', () => {
    expect(money(100000000000)).toBe('$1,000,000,000');
  });
});

describe('longDate', () => {
  it('prints the full month name', () => {
    expect(longDate('2026-11-21')).toBe('November 21, 2026');
    expect(longDate('2026-12-04T08:12:55+00:00')).toBe('December 4, 2026');
  });
});

describe('moneyShort', () => {
  it('abbreviates millions and billions to one decimal', () => {
    expect(moneyShort(7856387600)).toBe('$78.6M');
    expect(moneyShort(123456789012)).toBe('$1.2B');
    expect(moneyShort(-250000000)).toBe('-$2.5M');
  });

  it('falls back to the full form below a million', () => {
    expect(moneyShort(99999999)).toBe('$999,999.99');
    expect(moneyShort(150)).toBe('$1.50');
  });
});
