// Plain-language definitions for terms the pages use (the prototype's GLOSS and T()). A term in a caption or a line of text
// becomes a button that opens its definition in the sheet. Definitions are written by hand, never by a model, and live in
// one data file (src/data/glossary.json, the Learn design plan's single glossary source). This module keeps the older
// screens' selection of terms and their button markup; the term matcher (term-matcher.ts) serves the Learn marking.

import { entryById, patternFor } from './term-matcher';

export interface Term {
  title: string;
  text: string;
  pattern: RegExp; // what in a line of escaped text stands for the term; the first match is linked
}

// The terms the story and method screens link today, keyed as those screens have always keyed them.
export const LEGACY_IDS: Record<string, string> = {
  pac: 'pac',
  udp: 'udp',
  dark: 'dark-money',
  roll: 'roll-call',
  fec: 'fec-filing',
  lobby: 'lobbying-disclosure',
  bloc: 'money-bloc',
};

export const TERMS: Record<string, Term> = Object.fromEntries(
  Object.entries(LEGACY_IDS).flatMap(([key, id]) => {
    const entry = entryById(id);
    return entry === null ? [] : [[key, { title: entry.term, text: entry.plain, pattern: patternFor(entry) }]];
  }),
);

function button(key: string, shown: string): string {
  return `<button type="button" class="term" data-term="${key}">${shown}</button>`;
}

// Links the first match of each term in text that is already escaped. A term already inside a link is left alone.
export function withTerms(escaped: string, keys: string[] = Object.keys(TERMS)): string {
  let out = escaped;
  for (const key of keys) {
    const term = TERMS[key];
    if (term === undefined) continue;
    out = out.replace(term.pattern, (shown) => button(key, shown));
  }
  return out;
}

export function definition(key: string): { title: string; html: string } | null {
  const term = TERMS[key];
  return term === undefined ? null : { title: term.title, html: `<p>${term.text}</p>` };
}

// Every term with its plain-language meaning, for the Methodology page's "Words we use".
export function glossaryRows(): string {
  return Object.values(TERMS)
    .map((term) => `<div class="lr"><div class="b">${term.title}</div><div class="sm">${term.text}</div></div>`)
    .join('');
}
