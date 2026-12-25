// The title a card shows for its bill. A bill's own short title wins. A Congressional Review Act resolution has none, and its
// official title is a formula ("Providing for congressional disapproval under chapter 8 of title 5, United States Code, of
// the rule submitted by the Bureau of Land Management relating to "..."."), so it is rewritten from its own words: the
// agency and the rule's name, nothing added. Any other title is left as the bill has it.
//
// A published consequence headline (PLAIN_ENGLISH.md, Craig, Dec 21, 2026) beats every title: for an undo-style
// resolution with no short title, the card's headline states the bill's direct consequence for regular people
// ("Allow coal leasing in eastern Montana"). It exists only on a published rendering, so a held or absent
// rendering leaves the card with the rewritten title below.

import type { ExplainersScreen, SwipeCard } from './screens.generated';

type Entry = ExplainersScreen['entries'][string];

const DISAPPROVAL = /^(?:A joint resolution )?providing (?:for )?congressional disapproval under chapter 8 of title 5, United States Code, of the rule submitted by (.+?) relating to (?:"(.+)"|(.+?))\.?$/i;
const DISAPPROVING = /^(?:A joint resolution )?disapproving the rule submitted by (.+?) relating to (?:"(.+)"|(.+?))\.?$/i;
const DC_DISAPPROVAL = /^disapproving the action of the District of Columbia Council in approving (?:the )?(.+?)\.?$/i;
const EMERGENCY = /terminating the national emergency/i;

// The rule's name as far as a headline honestly needs it: up to its first
// semicolon (the rest is a list of sub-titles), with no trailing period.
function ruleName(name: string): string {
  return name.split(';')[0].replace(/\.\s*$/, '').trim();
}

export function plainTitle(title: string): string {
  const trimmed = title.trim();
  const cra = DISAPPROVAL.exec(trimmed) ?? DISAPPROVING.exec(trimmed);
  if (cra !== null) {
    const agency = cra[1].replace(/^the /i, '');
    return `Overturn the ${agency}'s rule: ${ruleName(cra[2] ?? cra[3])}`;
  }
  const dc = DC_DISAPPROVAL.exec(trimmed);
  if (dc !== null) return `Overturn the District of Columbia Council's action: ${ruleName(dc[1])}`;
  return title;
}

// Which undo formula a title is written in, and the agency a CRA title names:
// the same reads pipeline/explainers/headline.py makes at generation time.
export function undoKind(title: string): 'cra' | 'emergency' | null {
  if (DISAPPROVAL.test(title) || DISAPPROVING.test(title) || DC_DISAPPROVAL.test(title)) return 'cra';
  if (EMERGENCY.test(title)) return 'emergency';
  return null;
}

export function agencyOf(title: string): string | null {
  if (DC_DISAPPROVAL.test(title)) return 'District of Columbia Council';
  const cra = DISAPPROVAL.exec(title) ?? DISAPPROVING.exec(title);
  return cra === null ? null : cra[1].replace(/^the /i, '');
}

// The consequence headline a card carries, or null: only a published rendering
// has one, and an amendment card is named for its bill, never headlined.
export function headlineOf(card: SwipeCard, entry: Entry | undefined): string | null {
  if (card.card_kind === 'amendment' || entry === undefined || entry.status !== 'published') return null;
  return 'headline' in entry ? entry.headline : null;
}

// The bill as a yes-or-no question, with the note under it (PLAIN_ENGLISH.md, Craig, Dec 22, 2026), or null: a
// rendering made before the card asked one has neither, and an amendment card rates the amendment, not its bill.
export function questionOf(card: SwipeCard, entry: Entry | undefined): { question: string; note: string } | null {
  if (card.card_kind === 'amendment' || entry === undefined || entry.status !== 'published') return null;
  return entry.question && entry.note ? { question: entry.question, note: entry.note } : null;
}

const DISPLAY: Record<string, string> = {
  hr: 'H.R.', s: 'S.', hjres: 'H.J.Res.', sjres: 'S.J.Res.',
  hconres: 'H.Con.Res.', sconres: 'S.Con.Res.', hres: 'H.Res.', sres: 'S.Res.',
};

// The bill's name as a reader writes it: 119-hjres-104 is H.J.Res. 104.
export function billKeyLabel(key: string): string {
  const found = /^\d+-([a-z]+)-(\d+)$/.exec(key);
  if (found === null || DISPLAY[found[1]] === undefined) return key;
  return `${DISPLAY[found[1]]} ${found[2]}`;
}

export function billLabel(card: SwipeCard): string {
  return billKeyLabel(card.bill_key);
}

// The kick line for a headline card: the mechanism, so the headline above the
// consequence never hides what the bill formally does.
export function mechanismKick(card: SwipeCard): string | null {
  const kind = undoKind(card.title);
  if (kind === null) return null;
  if (kind === 'emergency') return `${billLabel(card)} · Ends a national emergency`;
  const agency = agencyOf(card.title);
  if (agency === null) return `${billLabel(card)} · Overturns a rule`;
  if (agency === 'District of Columbia Council') return `${billLabel(card)} · Overturns a District of Columbia Council action`;
  return `${billLabel(card)} · Overturns a ${agency} rule`;
}

// The line that names the bill beside its question: its number, with its short title or what it formally does.
export function billName(card: SwipeCard): string {
  if (card.short_title !== null) return `${billLabel(card)} · ${card.short_title}`;
  return mechanismKick(card) ?? billLabel(card);
}

export function cardTitle(card: SwipeCard, entry?: Entry): string {
  const asked = questionOf(card, entry);
  if (asked !== null) return asked.question;
  const headline = headlineOf(card, entry);
  if (headline !== null) return headline;
  const name = card.short_title ?? plainTitle(card.title);
  return card.card_kind === 'amendment' ? `Amendment to ${name}` : name;
}
