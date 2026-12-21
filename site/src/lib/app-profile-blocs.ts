// The donor-bloc bar of the member profile (app-profile.ts): a conduit funder's money split
// by the PAC blocs its donors give to. Extracted from app-profile.ts (hygiene finding D1)
// with its rendering unchanged.

import { escapeHtml } from './member-receipt';
import type { ProfileFunder } from './screens.generated';

function plural(count: number, one: string, many = `${one}s`): string {
  return `${count} ${count === 1 ? one : many}`;
}

// Each donor bloc keeps one color class; names come from rules/seeds/donor_bloc_anchors.csv plus the three fixed groups.
const BLOC_CLASS: Record<string, string> = {
  'AIPAC and business PACs': 'b-aipac',
  'Democratic grassroots groups': 'b-grass',
  'Democratic party establishment': 'b-estab',
  'Conservative movement groups': 'b-cons',
  'Trump-aligned PACs': 'b-trump',
  "Doctors' groups": 'b-docs',
  'Other PACs': 'b-other',
  'No PACs': 'b-none',
  'Donors not named in filings': 'b-unnamed',
};

function blocClass(name: string): string {
  return BLOC_CLASS[name] ?? 'b-other';
}

// Shares of the positive total, whole percents; a sliver under 1% shows as "<1%".
function blocShare(amount: number, total: number): string {
  const share = (100 * amount) / total;
  return share > 0 && share < 1 ? '<1%' : `${Math.round(share)}%`;
}

// A conduit (Democracy Engine) passes on its donors' gifts. The bar splits that money by the PAC bloc each donor gives to
// most, so readers see who the donors are without naming them.
export function donorBlocs(funder: ProfileFunder): string {
  const blocs = funder.donor_blocs.filter((bloc) => bloc.amount_cents > 0);
  const total = blocs.reduce((sum, bloc) => sum + bloc.amount_cents, 0);
  if (total <= 0) return '';
  const donors = funder.donor_count === null ? '' : ` from ${plural(funder.donor_count, 'donor')}`;
  const bar = blocs.map((bloc) =>
    `<span class="pf-bloc ${blocClass(bloc.name)}" style="flex-grow:${bloc.amount_cents}" title="${escapeHtml(bloc.name)}"></span>`).join('');
  const legend = blocs.map((bloc) =>
    `<li><span class="pf-swatch ${blocClass(bloc.name)}"></span><span>${escapeHtml(bloc.name)}</span>` +
    `<b>${escapeHtml(blocShare(bloc.amount_cents, total))}</b></li>`).join('');
  return `<div class="pf-blocs"><p class="pf-lg">Passes on gifts${escapeHtml(donors)}. Who they also give to:</p>` +
    `<div class="pf-blocbar" role="img" aria-label="${escapeHtml(blocs.map((b) => `${b.name} ${blocShare(b.amount_cents, total)}`).join(', '))}">${bar}</div>` +
    `<ul class="pf-legend">${legend}</ul>` +
    '<p class="xs"><a class="lnk" href="/receipts/app/method#donor-blocs">How donor blocs are found ›</a></p></div>';
}
