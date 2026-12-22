import { describe, expect, test } from 'vitest';
import { billLabel, cardTitle, headlineOf, mechanismKick, plainTitle } from './bill-title';
import type { ExplainersScreen, SwipeCard } from './screens.generated';

type Entry = ExplainersScreen['entries'][string];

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
      .toBe("Overturn the Environmental Protection Agency's rule: The 'Omnibus' Low NOX Regulation");
  });
  test('catches the form with no "for", the disapproving form, and cuts a rule name at its first semicolon', () => {
    // H.J.Res. 89's form, missed by the first rewriter: "Providing congressional disapproval".
    expect(plainTitle('Providing congressional disapproval under chapter 8 of title 5, United States Code, of the rule submitted by the Environmental Protection Agency relating to "California State Motor Vehicle and Engine and Nonroad Engine Pollution Control Standards; The \'Omnibus\' Low NOX Regulation; Waiver of Preemption; Notice of Decision".'))
      .toBe("Overturn the Environmental Protection Agency's rule: California State Motor Vehicle and Engine and Nonroad Engine Pollution Control Standards");
    expect(plainTitle('A joint resolution disapproving the rule submitted by the Bureau of Consumer Financial Protection relating to Overdraft Lending: Very Large Financial Institutions.'))
      .toBe("Overturn the Bureau of Consumer Financial Protection's rule: Overdraft Lending: Very Large Financial Institutions");
    expect(plainTitle('Disapproving the action of the District of Columbia Council in approving the D.C. Income and Franchise Tax Clarification Act.'))
      .toBe("Overturn the District of Columbia Council's action: D.C. Income and Franchise Tax Clarification Act");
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

const CRA_TITLE = 'Providing for congressional disapproval under chapter 8 of title 5, United States Code, of the rule submitted by the Bureau of Land Management relating to "Montana Land Rule".';

function craCard(card_kind = 'bill'): SwipeCard {
  return {
    title: CRA_TITLE, short_title: null, card_kind, bill_key: '119-hjres-104', card_key: '119-hjres-104',
  } as SwipeCard;
}

const withHeadline = {
  status: 'published', plain_english: 'p', if_it_passes: 'i', short_line: 's',
  headline: 'Allow coal leasing in eastern Montana', source: 'CRS summary', source_hash: 'a'.repeat(64),
} as Entry;

describe('consequence headlines', () => {
  test('a published headline beats the rewrite, and only a published entry has one', () => {
    expect(cardTitle(craCard(), withHeadline)).toBe('Allow coal leasing in eastern Montana');
    expect(headlineOf(craCard(), { status: 'held', source_hash: 'b'.repeat(64) } as Entry)).toBeNull();
    expect(headlineOf(craCard(), undefined)).toBeNull();
    expect(headlineOf(craCard('amendment'), withHeadline)).toBeNull();
    // Without the entry, the same card falls back to the deterministic rewrite.
    expect(cardTitle(craCard())).toBe("Overturn the Bureau of Land Management's rule: Montana Land Rule");
  });
  test('the kick names the mechanism, and the label names the bill', () => {
    expect(billLabel(craCard())).toBe('H.J.Res. 104');
    expect(mechanismKick(craCard())).toBe('H.J.Res. 104 · Overturns a Bureau of Land Management rule');
    const emergency = { ...craCard(), bill_key: '119-sjres-49', card_key: '119-sjres-49', title: 'A joint resolution terminating the national emergency declared to impose global tariffs.' } as SwipeCard;
    expect(mechanismKick(emergency)).toBe('S.J.Res. 49 · Ends a national emergency');
    expect(mechanismKick(card('Continuing Appropriations and Extensions Act, 2026', null))).toBeNull();
  });
});
