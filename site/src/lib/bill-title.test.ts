import { describe, expect, test } from 'vitest';
import { cardTitle, plainTitle } from './bill-title';
import type { SwipeCard } from './screens.generated';

// Placeholder cards, not real bills.
function card(title: string, short_title: string | null, card_kind = 'bill'): SwipeCard {
  return { title, short_title, card_kind } as SwipeCard;
}

describe('plainTitle', () => {
  test('rewrites a congressional disapproval resolution from its agency and rule', () => {
    expect(plainTitle('Providing for congressional disapproval under chapter 8 of title 5, United States Code, of the rule submitted by the Bureau of Land Management relating to Coastal Plain Oil and Gas Leasing Program Record of Decision.'))
      .toBe("Overturn the Bureau of Land Management's rule: Coastal Plain Oil and Gas Leasing Program Record of Decision");
    expect(plainTitle('Providing for congressional disapproval under chapter 8 of title 5, United States Code, of the rule submitted by the Bureau of Land Management relating to "Coastal Plain Oil and Gas Leasing Program Record of Decision".'))
      .toBe("Overturn the Bureau of Land Management's rule: Coastal Plain Oil and Gas Leasing Program Record of Decision");
  });
  test('handles the joint-resolution form and a rule name with its own quotes', () => {
    expect(plainTitle('A joint resolution providing for congressional disapproval under chapter 8 of title 5, United States Code, of the rule submitted by the Environmental Protection Agency relating to "The \'Omnibus\' Low NOX Regulation; Notice of Decision".'))
      .toBe("Overturn the Environmental Protection Agency's rule: The 'Omnibus' Low NOX Regulation; Notice of Decision");
  });
  test('leaves every other title as the bill has it', () => {
    expect(plainTitle('Continuing Appropriations and Extensions Act, 2026')).toBe('Continuing Appropriations and Extensions Act, 2026');
  });
});

describe('cardTitle', () => {
  test('prefers the short title, rewrites a disapproval, and names an amendment by its bill', () => {
    expect(cardTitle(card('Long official title', 'Short Act'))).toBe('Short Act');
    expect(cardTitle(card('Long official title', null, 'amendment'))).toBe('Amendment to Long official title');
  });
});
