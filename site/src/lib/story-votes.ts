// Step 9 of the funding story: swipe through the ranked bills and watch each money group split into yes and no.
// Pure builders; the page holds the position. Counts come from verdict.json's per-card `blocs`.

import { GROUP_LABELS, GROUPS, type Group } from './story';
import { escapeHtml } from './member-receipt';
import type { SwipeBloc, SwipeCard } from './screens.generated';

export const CARDS_SHOWN = 8;

function title(card: SwipeCard): string {
  return card.card_kind === 'amendment' ? `Amendment to ${card.short_title ?? card.title}` : card.short_title ?? card.title;
}

function width(count: number, total: number): string {
  return total === 0 ? '0' : `${Math.round((count / total) * 100)}%`;
}

function pile(bloc: SwipeBloc): string {
  const total = bloc.yes + bloc.no + bloc.other;
  const label = GROUP_LABELS[bloc.group as Group] ?? bloc.group;
  return `<div class="pile"><span class="pl">${escapeHtml(label)}</span>` +
    `<span class="bar" aria-hidden="true"><i class="y" style="width:${width(bloc.yes, total)}"></i>` +
    `<i class="n" style="width:${width(bloc.no, total)}"></i></span>` +
    `<span class="pc">${bloc.yes} yes · ${bloc.no} no</span></div>`;
}

// Groups in the story's order, whatever order the file lists them.
export function piles(card: SwipeCard): string {
  const ordered = GROUPS.flatMap((group) => card.blocs.filter((bloc) => bloc.group === group));
  return ordered.map(pile).join('');
}

export function renderCarousel(cards: SwipeCard[], position: number): string {
  const shown = cards.slice(0, CARDS_SHOWN);
  if (shown.length === 0) return '';
  const index = Math.min(Math.max(position, 0), shown.length - 1);
  const card = shown[index];
  return `<div class="vcard"><div class="xs mut">Bill ${index + 1} of ${shown.length}</div>` +
    `<div class="vt">${escapeHtml(title(card))}</div>${piles(card)}</div>` +
    `<div class="vnav"><button type="button" id="story-prev"${index === 0 ? ' disabled' : ''}>‹ Back</button>` +
    `<button type="button" id="story-next"${index === shown.length - 1 ? ' disabled' : ''}>Next bill ›</button></div>`;
}

export function clampPosition(cards: SwipeCard[], position: number): number {
  return Math.min(Math.max(position, 0), Math.min(cards.length, CARDS_SHOWN) - 1);
}
