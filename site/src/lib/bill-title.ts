// The title a card shows for its bill. A bill's own short title wins. A Congressional Review Act resolution has none, and its
// official title is a formula ("Providing for congressional disapproval under chapter 8 of title 5, United States Code, of
// the rule submitted by the Bureau of Land Management relating to "..."."), so it is rewritten from its own words: the
// agency and the rule's name, nothing added. Any other title is left as the bill has it.

import type { SwipeCard } from './screens.generated';

const DISAPPROVAL = /^(?:A joint resolution )?providing for congressional disapproval under chapter 8 of title 5, United States Code, of the rule submitted by (.+?) relating to (?:"(.+)"|(.+?))\.?$/i;

export function plainTitle(title: string): string {
  const found = DISAPPROVAL.exec(title.trim());
  if (found === null) return title;
  const agency = found[1].replace(/^the /i, '');
  return `Overturn the ${agency}'s rule: ${found[2] ?? found[3]}`;
}

export function cardTitle(card: SwipeCard): string {
  const name = card.short_title ?? plainTitle(card.title);
  return card.card_kind === 'amendment' ? `Amendment to ${name}` : name;
}
