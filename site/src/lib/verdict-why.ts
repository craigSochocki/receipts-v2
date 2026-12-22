// The "why the stamp" sentence under the verdict stamp (Craig's redesign, Dec 14, 2026). Each claim in the sentence is a
// chip; tapping it unfolds the claim's figures in place, right under it. A claim with no data behind it is left out.

import { money } from './format';
import { escapeHtml } from './member-receipt';
import type { MemberFundingScore } from './screens.generated';
import type { Verdict } from './verdict-stamp';

export interface WhyInput {
  verdict: Verdict;
  final: Tally;
  procedural: Tally;
  funding: MemberFundingScore | null;
}

// How many of the votes that count went the visitor's way.
export interface Tally {
  matches: number;
  counted: number;
}

interface Claim {
  key: string;
  label: string;
  figures: string;
}

const LEADS: Record<Verdict, string> = {
  earned: 'Earned it',
  notice: 'On notice',
  not_for_you: 'Not for you',
  none: 'No score yet',
};

function tallyLine(label: string, tally: Tally): string {
  return `<div class="ln"><span>${label}</span><span>${tally.counted === 0 ? 'none' : `${tally.matches} of ${tally.counted} your way`}</span></div>`;
}

function votesClaim({ final, procedural }: WhyInput): Claim | null {
  const counted = final.counted + procedural.counted;
  if (counted === 0) return null;
  return {
    key: 'votes',
    label: `voted your way ${final.matches + procedural.matches} of ${counted} ${counted === 1 ? 'time' : 'times'}`,
    figures: `<p>On the bills you rated.</p>${tallyLine('Final votes', final)}${tallyLine('Procedural votes', procedural)}`,
  };
}

function trackedCents(funding: MemberFundingScore): number {
  return funding.corporate_pac_cents + funding.aipac_cents + funding.udp_for_cents;
}

// The funding score's own figures, each from the published marks record.
export function moneyFigures(funding: MemberFundingScore): string {
  const row = (label: string, cents: number) => `<div class="ln"><span>${label}</span><span>${money(cents)}</span></div>`;
  return row('Corporate PACs, kept', funding.corporate_pac_cents) + row("AIPAC's PAC, kept", funding.aipac_cents) +
    row("Spent for them by AIPAC's super PAC", funding.udp_for_cents) + row('Total raised', funding.total_raised_cents) +
    `<div class="xs mut">Campaign money, ${escapeHtml(funding.years)}, from FEC filings.</div>`;
}

function moneyClaim({ funding }: WhyInput): Claim | null {
  if (funding === null) return null;
  const tracked = trackedCents(funding);
  return {
    key: 'money',
    label: tracked === 0 ? 'had no corporate PAC or AIPAC money' : `had ${money(tracked)} in corporate PAC and AIPAC money`,
    figures: moneyFigures(funding),
  };
}

function chip(claim: Claim, idPrefix: string): string {
  const panel = `${idPrefix}-${claim.key}`;
  return `<button type="button" class="claim" data-claim aria-expanded="false" aria-controls="${panel}">` +
    `${escapeHtml(claim.label)}<span class="arr" aria-hidden="true">›</span></button>` +
    `<div class="figs" id="${panel}" hidden>${claim.figures}</div>`;
}

function joined(parts: string[]): string {
  if (parts.length < 2) return parts.join('');
  return `${parts.slice(0, -1).join(', ')}${parts.length > 2 ? ',' : ''} and ${parts[parts.length - 1]}`;
}

// The sentence with every chip closed. The id prefix keeps two copies on one page (result and share card) apart.
export function renderWhy(input: WhyInput, idPrefix: string): string {
  const claims = [votesClaim(input), moneyClaim(input)].filter((claim): claim is Claim => claim !== null);
  if (claims.length === 0) return '';
  return `<div class="why"><b>${LEADS[input.verdict]}:</b> ${joined(claims.map((claim) => chip(claim, idPrefix)))}</div>`;
}

type Chip = Pick<Element, 'getAttribute' | 'setAttribute'>;

export function toggleClaim(button: Chip, panel: Pick<HTMLElement, 'hidden'>): void {
  const open = button.getAttribute('aria-expanded') !== 'true';
  button.setAttribute('aria-expanded', String(open));
  panel.hidden = !open;
}

// One listener for every chip on the page, including chips in the share sheet that opens later.
export function wireClaims(root: Document | HTMLElement): void {
  root.addEventListener('click', (event) => {
    const button = (event.target as HTMLElement).closest<HTMLElement>('[data-claim]');
    const panel = button === null ? null : document.getElementById(button.getAttribute('aria-controls') ?? '');
    if (button !== null && panel !== null) toggleClaim(button, panel);
  });
}
