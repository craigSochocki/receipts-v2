// Plain-language definitions for terms the pages use (the prototype's GLOSS and T()). A term in a caption or a line of text
// becomes a button that opens its definition in the sheet. Definitions are written here, by hand, never by a model.

export interface Term {
  title: string;
  text: string;
  pattern: RegExp; // what in a line of escaped text stands for the term; the first match is linked
}

export const TERMS: Record<string, Term> = {
  pac: {
    title: 'PAC',
    text: 'A political action committee: a group that pools money from many people or a company\'s employees and gives it to candidates.',
    pattern: /\bPACs?\b/,
  },
  udp: {
    title: 'UDP',
    text: 'United Democracy Project, a super PAC tied to AIPAC. Its spending helps candidates without giving to them directly.',
    pattern: /\bUDP\b/,
  },
  dark: {
    title: 'Dark money',
    text: 'Political spending by groups that don\'t have to say who their donors are.',
    pattern: /\bdark money\b/i,
  },
  roll: {
    title: 'Roll call',
    text: 'The official record of how each member voted on a bill, name by name.',
    pattern: /\broll calls?\b/i,
  },
  fec: {
    title: 'FEC filing',
    text: 'A report candidates and committees must file with the Federal Election Commission, listing money in and out.',
    pattern: /\bFEC filings?\b/,
  },
  lobby: {
    title: 'Lobbying disclosure',
    text: 'A public report that says which bills a group paid lobbyists to push for or against. It shows who lobbied on a bill, not which side they took.',
    pattern: /\blobbying (?:disclosures?|filings?)\b/i,
  },
  bloc: {
    title: 'Money bloc',
    text: 'A group of members funded by the same kind of donor. Blocs cut across parties.',
    pattern: /\bmoney blocs?\b/i,
  },
};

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
