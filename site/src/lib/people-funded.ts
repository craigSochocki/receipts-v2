// People-funded (Craig's picks, Dec 7): at least 90% of a member's money this cycle came from individuals,
// small gifts included, with AIPAC's earmarks counted as bloc money rather than individual gifts.

import type { ExploreSeat } from './screens.generated';

export const PEOPLE_FUNDED_SHARE = 0.9;

export function individualShare(seat: ExploreSeat): number | null {
  const itemized = seat.individual_itemized_cents ?? 0;
  const small = seat.individual_unitemized_cents ?? 0;
  const total = itemized + small + (seat.committee_contributions_cents ?? 0);
  if (total <= 0) return null;
  return (itemized + small - (seat.aipac_earmark_cents ?? 0)) / total;
}

export function isPeopleFunded(seat: ExploreSeat | null): boolean {
  const share = seat === null ? null : individualShare(seat);
  return share !== null && share >= PEOPLE_FUNDED_SHARE;
}

export function peopleFundedLine(seat: ExploreSeat | null): string {
  if (seat === null || !isPeopleFunded(seat)) return '';
  const percent = Math.floor((individualShare(seat) ?? 0) * 100);
  return '<p class="stamp people">People-funded</p>' +
    `<p class="sm">${percent}% of this cycle's money came from individuals, small gifts included and AIPAC's earmarks left out.</p>`;
}
