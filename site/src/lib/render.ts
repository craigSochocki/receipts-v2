import { PARTY_BADGES } from './badges';
import { PILLS } from './pills';

// DOM builders shared by the page scripts that render
// candidates in the browser: the party badge, the pills, and
// the marks a candidate's money earns. The server-rendered
// equivalents are the PartyBadge, Pill, and Marks components.
export interface MoneyFields {
  aipac_cents: number;
  udp_for_cents: number;
  udp_against_cents: number;
  corporate_pac_cents: number;
  contributions_cents: number;
  ie_for_cents: number;
  ie_against_cents: number;
}

export function badgeSpan(
  party: string,
  partyNames: Record<string, string>,
): HTMLSpanElement | null {
  const badge = PARTY_BADGES[party];
  if (!badge) return null;
  const span = document.createElement('span');
  span.className = 'party-badge ' + badge[1];
  span.textContent = badge[0];
  span.title = partyNames[party] || '';
  span.setAttribute('aria-hidden', 'true');
  return span;
}

export function pillSpan(kind: string): HTMLSpanElement {
  const [className, text] = PILLS[kind];
  const span = document.createElement('span');
  span.className = 'pill ' + className;
  span.textContent = text;
  return span;
}

export function appendMarks(cell: HTMLTableCellElement, item: MoneyFields): void {
  if (item.aipac_cents > 0 || item.udp_for_cents > 0) {
    cell.append(pillSpan('aipac'));
  }
  if (item.udp_against_cents > 0) cell.append(pillSpan('target'));
  if (item.corporate_pac_cents > 0) cell.append(pillSpan('corp'));
  const tookMoney = item.aipac_cents > 0 || item.udp_for_cents > 0
    || item.corporate_pac_cents > 0;
  const hasActivity = item.contributions_cents + item.ie_for_cents
    + item.ie_against_cents > 0;
  if (!tookMoney && hasActivity) cell.append(pillSpan('clean'));
  if (!cell.hasChildNodes()) cell.textContent = '—';
}
