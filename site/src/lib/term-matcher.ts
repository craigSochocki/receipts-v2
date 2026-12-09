// The term matcher for the glossary data file (docs/plans/2026-12-09-learn-design.md, section 6):
// finds each term's first use in a piece of text — term or alias, whole words, case-insensitive —
// so a screen can mark exactly that use. Pure text in, matches out; rendering is the caller's job.

import data from '../data/glossary.json';

export interface GlossaryEntry {
  id: string;
  term: string;
  aliases: string[];
  plain: string;
  level?: string;
  chamber?: string;
}

export const glossaryEntries: GlossaryEntry[] = (data as { terms: GlossaryEntry[] }).terms;

export interface TermMatch {
  entry: GlossaryEntry;
  index: number;
  length: number;
  shown: string;
}

function escapeRegExp(text: string): string {
  return text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

// One pattern per entry: any alias, longest first so "motion to table" beats a shorter alias,
// bounded by non-word characters so PAC never matches inside AIPAC.
export function patternFor(entry: GlossaryEntry): RegExp {
  const alternatives = [...entry.aliases].sort((a, b) => b.length - a.length).map(escapeRegExp);
  return new RegExp(`(?<![A-Za-z0-9])(?:${alternatives.join('|')})(?![A-Za-z0-9])`, 'i');
}

// The first use of each term in the text, in text order, never overlapping.
export function findFirstUses(text: string, entries: GlossaryEntry[] = glossaryEntries): TermMatch[] {
  const found: TermMatch[] = [];
  for (const entry of entries) {
    const match = patternFor(entry).exec(text);
    if (match !== null) found.push({ entry, index: match.index, length: match[0].length, shown: match[0] });
  }
  found.sort((a, b) => a.index - b.index);
  const kept: TermMatch[] = [];
  let free = 0;
  for (const match of found) {
    if (match.index < free) continue;
    kept.push(match);
    free = match.index + match.length;
  }
  return kept;
}

export interface TextSegment {
  text: string;
  entry?: GlossaryEntry;
}

// The text split into plain and marked segments at each term's first use.
export function markFirstUses(text: string, entries: GlossaryEntry[] = glossaryEntries): TextSegment[] {
  const segments: TextSegment[] = [];
  let at = 0;
  for (const match of findFirstUses(text, entries)) {
    if (match.index > at) segments.push({ text: text.slice(at, match.index) });
    segments.push({ text: match.shown, entry: match.entry });
    at = match.index + match.length;
  }
  if (at < text.length) segments.push({ text: text.slice(at) });
  return segments;
}

export function entryById(id: string, entries: GlossaryEntry[] = glossaryEntries): GlossaryEntry | null {
  return entries.find((entry) => entry.id === id) ?? null;
}
