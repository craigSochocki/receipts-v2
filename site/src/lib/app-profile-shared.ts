import { escapeHtml } from './member-receipt';
import type { ProfileScreen } from './screens.generated';

const PARTIES: Record<string, string> = { DEM: 'Democrat', REP: 'Republican', IND: 'Independent' };
export const PARTY_PLURAL: Record<string, string> = { D: 'Democrats', R: 'Republicans', I: 'independents' };
export const PARTY_LETTER: Record<string, string> = { DEM: 'D', REP: 'R', IND: 'I' };
export const POSITIONS: Record<string, string> = { yes: 'Voted yes', no: 'Voted no', present: 'Voted present', not_voting: 'Did not vote' };

export function plural(count: number, one: string, many = `${one}s`): string {
  return `${count} ${count === 1 ? one : many}`;
}

// Only https links leave the page; anything else shows as text.
export function link(url: string | null, label: string): string {
  return url !== null && url.startsWith('https://')
    ? `<a href="${escapeHtml(url)}" rel="noopener">${escapeHtml(label)}</a>`
    : escapeHtml(label);
}

export function isSenate(screen: ProfileScreen): boolean {
  return screen.candidate_id.startsWith('S');
}

export function seat(screen: ProfileScreen): string {
  if (isSenate(screen)) return `${screen.state} Senate`;
  return screen.district === '00' ? `${screen.state} at large` : `${screen.state}-${screen.district ?? '??'}`;
}

export function party(code: string | null): string {
  return code === null ? 'Party not filed' : PARTIES[code] ?? code;
}

export function partyClass(code: string | null): string {
  return code === 'DEM' ? 'pc-d' : code === 'REP' ? 'pc-r' : 'pc-i';
}

// A few words behind a ⓘ, opened by the same listener as the summary's claims (wireClaims).
export function info(id: string, text: string, label = 'What this means'): { button: string; panel: string } {
  return {
    button: `<button type="button" class="pf-i" data-claim aria-expanded="false" aria-controls="${id}" aria-label="${escapeHtml(label)}">ⓘ</button>`,
    panel: `<p class="figs" id="${id}" hidden>${escapeHtml(text)}</p>`,
  };
}

export function pct(value: number): string {
  return `${value.toFixed(1)}%`;
}

// FEC's two-year cycle, named by both years: 2024 reads 2023–24.
export function cycleName(cycle: number): string {
  return `${cycle - 1}–${String(cycle).slice(2)}`;
}
