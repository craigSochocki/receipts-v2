// The home page's live parts (SPEC.md, Site map): the total the chamber's seats raised, and what Door 2 says to a visitor
// who has already rated bills. Pure; the page does the loading and the count-up.

import { FIRST_ROUND, readRatings } from './app-swipe';
import type { Figure } from './screens.generated';

// Individual and committee gifts to every seat's holder or winner, House and Senate, as explore.json sums them.
// Null when no chamber figure is filed, so the page shows nothing rather than $0.
export function totalRaised(figures: Figure[]): number | null {
  const gifts = figures.filter((figure) => /:(individual|committee)_cents$/.test(figure.key) && figure.value !== null);
  return gifts.length === 0 ? null : gifts.reduce((sum, figure) => sum + (figure.value ?? 0), 0);
}

export function doorTwoText(storedRatings: string | null): string {
  const rated = Object.keys(readRatings(storedRatings)).length;
  if (rated === 0) return `Rate ${FIRST_ROUND} real bills, then see how your member voted.`;
  return `You have rated ${rated} ${rated === 1 ? 'bill' : 'bills'}. Your answers are saved in this browser. Tap to pick up where you left off.`;
}
