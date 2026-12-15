// A money bloc opened in the sheet: who took from it, most first, each linking to the member page. Built from the seats'
// bloc lines in explore.json, so every figure is the filing-derived amount the member page shows. Pure.

import { money } from './format';
import { blocName, escapeHtml } from './member-receipt';
import { partyDot } from './party-dot';
import type { Dot } from './story';

export const SHEET_BLOCS = ['aipac', 'corporate_pac'];
export const BLOC_SHEET_SHOWN = 10;

const ABOUT: Record<string, string> = {
  aipac: 'Gifts from the AIPAC PAC, matched by the rule shown on each member page.',
  corporate_pac: 'Gifts from PACs run by companies, matched by the rule shown on each member page.',
};

interface Taker {
  dot: Dot;
  cents: number;
  count: number;
}

export function takers(dots: Dot[], bloc: string): Taker[] {
  return dots
    .flatMap((dot) => {
      const line = dot.money?.blocs.find((l) => l.bloc === bloc);
      return line === undefined ? [] : [{ dot, cents: line.amount_cents, count: line.contribution_count }];
    })
    .sort((a, b) => b.cents - a.cents || (a.dot.seat.name ?? '').localeCompare(b.dot.seat.name ?? ''));
}

function row(taker: Taker): string {
  const { dot } = taker;
  const name = dot.seat.name ?? 'Not decided yet';
  const where = `${dot.chamber === 'H' ? 'House' : 'Senate'} · ${dot.seat.seat}`;
  const inner = `<div class="ln"><span>${partyDot(dot.seat.party)}${escapeHtml(name)}${dot.seat.candidate_id ? ' ›' : ''}</span>` +
    `<span>${escapeHtml(money(taker.cents))}</span></div><div class="xs mut">${escapeHtml(where)} · ${taker.count} ` +
    `${taker.count === 1 ? 'gift' : 'gifts'}</div>`;
  return dot.seat.candidate_id
    ? `<a class="lr" href="/receipts/app/profile?id=${encodeURIComponent(dot.seat.candidate_id)}">${inner}</a>`
    : `<div class="lr">${inner}</div>`;
}

export function blocSheet(dots: Dot[], bloc: string): { title: string; html: string } {
  const list = takers(dots, bloc);
  const about = `<p>${escapeHtml(ABOUT[bloc] ?? '')}</p>`;
  if (list.length === 0) return { title: blocName(bloc), html: `${about}<p class="sm mut">No member in this file took from it.</p>` };
  const more = list.length > BLOC_SHEET_SHOWN ? `<p class="xs mut">Top ${BLOC_SHEET_SHOWN} of ${list.length}. Filter the Members tab to see the rest.</p>` : '';
  return {
    title: blocName(bloc),
    html: `${about}<p class="sm">${list.length} ${list.length === 1 ? 'member' : 'members'} took from it, 2025–26 cycle.</p>` +
      `<div class="ledger">${list.slice(0, BLOC_SHEET_SHOWN).map(row).join('')}</div>${more}`,
  };
}

export function renderBlocButtons(): string {
  return '<p class="sm">Who took from: ' +
    SHEET_BLOCS.map((bloc) => `<button type="button" class="lnk" data-bloc="${bloc}">${escapeHtml(blocName(bloc))} ›</button>`).join(' · ') + '</p>';
}
