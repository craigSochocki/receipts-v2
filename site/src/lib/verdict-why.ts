// The "why the stamp" sentence under the verdict stamp (Craig's redesign, Dec 14, 2026). Each claim in the sentence is a
// chip; tapping it unfolds the claim's figures in place, right under it. A claim whose data has not landed yet is
// labeled PLACEHOLDER and shows dashes, never a figure.

import { money } from './format';
import { escapeHtml } from './member-receipt';
import type { Verdict } from './verdict-stamp';

export interface WhyInput {
  verdict: Verdict;
  mark: string | null;
  aipac_cents: number | null;
}

interface Claim {
  key: string;
  label: string;
  placeholder: boolean;
  figures: string;
}

const LEADS: Record<Verdict, string> = {
  earned: 'Earned it',
  notice: 'On notice',
  not_for_you: 'Not for you',
  none: 'No score yet',
};

const PLACEHOLDER = '<span class="ph">PLACEHOLDER</span>';

const promises: Claim = {
  key: 'promises',
  label: 'kept – of – promises',
  placeholder: true,
  figures: `<p>${PLACEHOLDER} Promises are not in the data yet. Each one will be listed here as ` +
    '<span class="pm kept">KEPT</span>, <span class="pm void">VOID</span> or <span class="pm pend">PENDING</span>, ' +
    'with the statement and the vote that settles it.</p>',
};

const voters: Claim = {
  key: 'voters',
  label: 'sided with voters – of – times when funders disagreed',
  placeholder: true,
  figures: `<p>${PLACEHOLDER} This count needs polls and each funder's position, which are not fetched yet.</p>` +
    '<div class="ln"><span>Sided with funders</span><span>–</span></div>' +
    '<div class="ln"><span>Sided with voters</span><span>–</span></div>',
};

const MONEY_LABELS: Record<string, string> = {
  clean: 'took no corporate PAC or AIPAC money this term',
  not_clean: 'kept corporate PAC or AIPAC money this term',
};

const MARK_LINES: Record<string, string> = {
  clean: 'Clean this term: no corporate PAC or AIPAC money kept',
  not_clean: 'Not Clean this term: kept corporate PAC or AIPAC money',
};

// The money claim reads the published Clean mark; the ladder's rungs wait on SPEC question 8.
function moneyClaim(input: WhyInput): Claim | null {
  const label = MONEY_LABELS[input.mark ?? ''];
  if (label === undefined) return null;
  const aipac = input.aipac_cents !== null && input.aipac_cents > 0
    ? `<div class="ln"><span>AIPAC's PAC this cycle</span><span>${money(input.aipac_cents)}</span></div>` : '';
  return {
    key: 'money',
    label,
    placeholder: false,
    figures: `<p>${escapeHtml(MARK_LINES[input.mark as string])}</p>${aipac}` +
      `<div class="ln"><span>Money ladder rung</span><span>${PLACEHOLDER}</span></div>`,
  };
}

function chip(claim: Claim, idPrefix: string): string {
  const panel = `${idPrefix}-${claim.key}`;
  return `<button type="button" class="claim" data-claim aria-expanded="false" aria-controls="${panel}">` +
    `${escapeHtml(claim.label)}${claim.placeholder ? ` ${PLACEHOLDER}` : ''}<span class="arr" aria-hidden="true">›</span></button>` +
    `<div class="figs" id="${panel}" hidden>${claim.figures}</div>`;
}

function joined(parts: string[]): string {
  if (parts.length < 2) return parts.join('');
  return `${parts.slice(0, -1).join(', ')}${parts.length > 2 ? ',' : ''} and ${parts[parts.length - 1]}`;
}

// The sentence with every chip closed. The id prefix keeps two copies on one page (result and share card) apart.
export function renderWhy(input: WhyInput, idPrefix: string): string {
  const claims = [promises, voters, moneyClaim(input)].filter((claim): claim is Claim => claim !== null);
  return `<div class="why"><b>${LEADS[input.verdict]}:</b> ${joined(claims.map((claim) => chip(claim, idPrefix)))}.</div>`;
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
