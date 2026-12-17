// The member profile (docs/superpowers/specs/2026-12-15-member-profile-design.md). It lands on the member alone: an
// overview of key numbers, then one section each for funders and votes. A toggle opens the slice 1 comparison, funder
// by funder beside the challenger. Behavior with evidence only: no line says why a member voted. A number or section
// shows only when real data backs it. Pure builders, so tests read the markup.

import { filingLink } from './filing-link';
import { money } from './format';
import { escapeHtml, shortDate } from './member-receipt';
import { partyDot } from './party-dot';
import type {
  CountedRollCall, MemberScreen, MemberVotesScreen, ProfileAllCycles, ProfileBill, ProfileCampaign, ProfileCareerFunder,
  ProfileCareerGift, ProfileRace, ProfileClaim, ProfileFunder, ProfileGift, ProfileLeftRight,
  ProfilePacMoney, ProfileProIsrael, ProfileScreen, ProfileSentence, ProfileSummary, ProfileVote, RollCallsScreen,
} from './screens.generated';

export const FUNDERS_SHOWN = 10;
export const VOTES_SHOWN = 10;

export type ProfileView = 'profile' | 'compare';
// The money switch (Craig, Dec 16, 2026: "Switch plus race bars"): this campaign, or every race on record.
export type MoneyView = 'campaign' | 'all';

// The files beside profiles/<id>.json the overview reads. Each is null when it did not load.
export interface ProfileExtras {
  member: MemberScreen | null;
  votes: MemberVotesScreen | null;
  rolls: RollCallsScreen | null;
}

export interface ProfileOptions {
  view: ProfileView;
  funders: number;
  votes: number;
  money: MoneyView;
  extras: ProfileExtras;
}

const NO_EXTRAS: ProfileExtras = { member: null, votes: null, rolls: null };

const DASH = '—';
const PARTIES: Record<string, string> = { DEM: 'Democrat', REP: 'Republican', IND: 'Independent' };
const POSITIONS: Record<string, string> = { yes: 'Voted yes', no: 'Voted no', present: 'Voted present', not_voting: 'Did not vote' };

function plural(count: number, one: string, many = `${one}s`): string {
  return `${count} ${count === 1 ? one : many}`;
}

// Only https links leave the page; anything else shows as text.
function link(url: string | null, label: string): string {
  return url !== null && url.startsWith('https://')
    ? `<a href="${escapeHtml(url)}" rel="noopener">${escapeHtml(label)}</a>`
    : escapeHtml(label);
}

function seat(screen: ProfileScreen): string {
  if (screen.candidate_id.startsWith('S')) return `${screen.state} Senate`;
  return screen.district === '00' ? `${screen.state} at large` : `${screen.state}-${screen.district ?? '??'}`;
}

function party(code: string | null): string {
  return code === null ? 'Party not filed' : PARTIES[code] ?? code;
}

function memberHead(screen: ProfileScreen): string {
  return `<div><p class="pf-name">${partyDot(screen.party)}${escapeHtml(screen.display_name ?? 'Name not filed')}</p>` +
    `<p class="xs mut">${escapeHtml(party(screen.party))} · ${escapeHtml(seat(screen))}${screen.is_incumbent ? ' · incumbent' : ''}</p></div>`;
}

function challengerHead(screen: ProfileScreen): string {
  const challenger = screen.challenger;
  if (challenger === null) return '';
  const others = screen.other_challengers > 0 ? ` · ${plural(screen.other_challengers, 'other has', 'others have')} filed` : '';
  return `<div><p class="pf-name">${partyDot(challenger.party)}${escapeHtml(challenger.display_name ?? 'Name not filed')}</p>` +
    `<p class="xs mut">${escapeHtml(party(challenger.party))} · challenger · raised ${escapeHtml(challenger.raised_cents === null ? DASH : money(challenger.raised_cents))}${escapeHtml(others)}</p></div>`;
}

function header(screen: ProfileScreen, view: ProfileView): string {
  if (screen.challenger === null) {
    return memberHead(screen) + '<p class="sm mut">No challenger has filed for this seat\'s next election yet.</p>';
  }
  return view === 'compare'
    ? `<div class="pf-row pf-head">${memberHead(screen)}${challengerHead(screen)}</div>`
    : memberHead(screen);
}

// Two tabs, shown only once a challenger has filed: a compare tab with no one to compare leads nowhere.
function toggle(screen: ProfileScreen, view: ProfileView): string {
  if (screen.challenger === null) return '';
  const tab = (value: ProfileView, label: string): string =>
    `<button type="button" role="tab" data-view="${value}" aria-selected="${view === value}">${label}</button>`;
  return `<div class="tabs" role="tablist" aria-label="Profile view">${tab('profile', 'Profile')}${tab('compare', 'Compare with challenger')}</div>`;
}

// Itemized gifts from people plus committee gifts, as Explore counts a seat's money. Null when neither is filed.
export function raisedCents(member: MemberScreen | null): number | null {
  if (member === null) return null;
  const parts = member.figures.filter((figure) =>
    (figure.key === 'individual_itemized_cents' || figure.key === 'committee_contributions_cents') && figure.value !== null);
  return parts.length === 0 ? null : parts.reduce((sum, figure) => sum + (figure.value ?? 0), 0);
}

function tile(value: string, label: string): string {
  return `<div class="pf-num"><b>${escapeHtml(value)}</b><span class="xs mut">${escapeHtml(label)}</span></div>`;
}

// A claim's records: a page on this site, a section of this profile, or nothing.
function claimLink(url: string | null): string {
  if (url === null || !(url.startsWith('/receipts/') || url.startsWith('#pf-'))) return '';
  return ` <a class="lnk" href="${escapeHtml(url)}">${url.startsWith('#') ? 'See below' : 'The filings'} ›</a>`;
}

const CLAIM = /\[([^\]]+)\]\(([a-z_]+)\)/g;

// A sentence is written with its claims as [chip text](fact_id); each claim becomes a chip that unfolds its record.
function sentence(line: ProfileSentence, index: number): string {
  const claims: ProfileClaim[] = [...line.claims];
  const panels: string[] = [];
  let place = 0;
  let html = '';
  let last = 0;
  for (const match of line.text.matchAll(CLAIM)) {
    const claim = claims[place];
    const panel = `pf-claim-${index}-${place}`;
    html += escapeHtml(line.text.slice(last, match.index));
    html += `<button type="button" class="claim" data-claim aria-expanded="false" aria-controls="${panel}">` +
      `${escapeHtml(match[1])}<span class="arr" aria-hidden="true">›</span></button>`;
    panels.push(`<div class="figs" id="${panel}" hidden><p>${escapeHtml(claim?.detail ?? '')}${claimLink(claim?.link ?? null)}</p></div>`);
    last = (match.index ?? 0) + match[0].length;
    place += 1;
  }
  return `<p class="pf-line">${html}${escapeHtml(line.text.slice(last))}</p>${panels.join('')}`;
}

// The written summary: only sentences whose every claim matched tonight's facts reach the file.
function summaryBlock(summary: ProfileSummary | null): string {
  if (summary === null || summary.sentences.length === 0) return '';
  return '<p class="kick">Who they are, from the record</p>' +
    `<p class="xs mut">AI-written, ${escapeHtml(summary.basis)} · written ${escapeHtml(shortDate(summary.written_on))}. ` +
    'Tap a claim for its record.</p>' +
    `<div class="why pf-sum">${summary.sentences.map(sentence).join('')}</div>`;
}

// Where their roll call votes place them (summaries v2, part 2; Craig picked "Two axes", Dec 16, 2026). Left to right
// is Voteview's DW-NOMINATE score, -1 to +1. Up and down is the democracy test (part 3), dashed and empty until it ships,
// so the dot sits on the middle line and claims nothing about that axis.
const BOX = { x: 10, y: 8, width: 320, height: 96 };

function leftRightBlock(leftRight: ProfileLeftRight | null): string {
  if (leftRight === null) return '';
  const score = Math.max(-1, Math.min(1, leftRight.score));
  const middleX = BOX.x + BOX.width / 2;
  const middleY = BOX.y + BOX.height / 2;
  const dotX = (middleX + score * (BOX.width / 2)).toFixed(1);
  const shown = leftRight.score.toFixed(2);
  const where = `the ${ordinal(leftRight.congress)} Congress ${leftRight.chamber}`;
  const label = `Voteview places their votes in ${where} at ${shown}, on a scale from -1, the left of Congress, to +1, the right.`;
  return '<p class="kick">Where their votes place them</p>' +
    `<svg class="pf-axes" viewBox="0 0 340 130" width="100%" role="img" aria-label="${escapeHtml(label)}">` +
    `<rect x="${BOX.x}" y="${BOX.y}" width="${BOX.width}" height="${BOX.height}" fill="none" class="pf-ax-box"/>` +
    `<line x1="${middleX}" y1="${BOX.y}" x2="${middleX}" y2="${BOX.y + BOX.height}" class="pf-ax-mid"/>` +
    `<line x1="${BOX.x}" y1="${middleY}" x2="${BOX.x + BOX.width}" y2="${middleY}" class="pf-ax-mid"/>` +
    `<circle cx="${dotX}" cy="${middleY}" r="6" class="pf-ax-dot"/>` +
    `<text x="${BOX.x}" y="122" class="pf-ax-txt">Left</text>` +
    `<text x="${BOX.x + BOX.width}" y="122" text-anchor="end" class="pf-ax-txt">Right</text>` +
    `<text x="${BOX.x + 4}" y="${BOX.y + 14}" class="pf-ax-txt">Democratic</text>` +
    `<text x="${BOX.x + 4}" y="${BOX.y + BOX.height - 6}" class="pf-ax-txt">Authoritarian</text>` +
    '</svg>' +
    `<p class="xs mut">${escapeHtml(label)} Up and down, democratic to authoritarian, stays dashed until our democracy test ships. ` +
    'Scores: <a class="lnk" href="https://voteview.com/">Voteview</a>, UCLA.</p>';
}

function ordinal(n: number): string {
  const tens = n % 100;
  const suffix = tens >= 11 && tens <= 13 ? 'th' : ({ 1: 'st', 2: 'nd', 3: 'rd' } as Record<number, string>)[n % 10] ?? 'th';
  return `${n}${suffix}`;
}

// Key numbers with real data behind them. Promises kept and breaks with party wait for their data (docs/decisions.md).
function overview(extras: ProfileExtras): string {
  const tiles: string[] = [];
  const raised = raisedCents(extras.member);
  if (raised !== null) tiles.push(tile(money(raised), 'Raised from people and committees'));
  const votes = extras.votes?.votes ?? [];
  if (votes.length > 0) {
    const cast = votes.filter((vote) => vote.position !== 'not_voting').length;
    tiles.push(tile(`${cast} of ${votes.length}`, 'Key votes cast'));
  }
  if (tiles.length === 0) return '';
  return `<p class="kick">Overview</p><div class="pf-nums">${tiles.join('')}</div>`;
}

// Pro-Israel PACs (Craig, Dec 16, 2026): each PAC that calls itself pro-Israel and gave or spent in the window the
// Clean mark reads, one row each and never added together, with AIPAC's PAC always shown, even at $0.
function pacRow(pac: ProfilePacMoney): string {
  const helped = pac.helped_cents > 0
    ? `<span class="xs mut">${escapeHtml(money(pac.helped_cents))} spent to help them win</span>`
    : '';
  return `<div class="pf-pac"><span class="sm">${link(pac.source_url, pac.name)}</span>` +
    `<span class="pf-pac-money"><b>${escapeHtml(money(pac.kept_cents))}</b>${helped}</span></div>`;
}

function proIsraelBlock(proIsrael: ProfileProIsrael | null): string {
  if (proIsrael === null || proIsrael.pacs.length === 0) return '';
  return `<p class="kick">Pro-Israel PACs, ${escapeHtml(proIsrael.years)}</p>` +
    `<div class="pf-pacs">${proIsrael.pacs.map(pacRow).join('')}</div>` +
    '<p class="xs mut">Money each PAC gave that the member kept, earmarks included. ' +
    'A PAC is listed when its own words call it pro-Israel; tap a name to read them. Each PAC counts on its own.</p>';
}

// A donor's gift the committee passed on, as the member's committee filed it.
function earmarkNote(gift: { earmarked: boolean }): string {
  return gift.earmarked ? 'passed on from a donor · ' : '';
}

function giftLine(gift: ProfileGift): string {
  const image = gift.image_number === null
    ? 'image not filed'
    : link(filingLink(gift.image_number), `image ${gift.image_number}`);
  return `<div class="fid">${escapeHtml(shortDate(gift.contribution_date))} · ${escapeHtml(money(gift.amount_cents))} · ` +
    `${earmarkNote(gift)}FEC row ${escapeHtml(gift.source_id)} · ${image}</div>`;
}

function voteLine(vote: ProfileVote): string {
  const [, , chamber, number] = vote.roll.split('-');
  const roll = `${chamber === 'H' ? 'House' : 'Senate'} roll call ${number}`;
  return `<div class="xs pf-vote ${escapeHtml(vote.position)}"><strong>${escapeHtml(POSITIONS[vote.position] ?? vote.position)}</strong>` +
    ` · ${escapeHtml(shortDate(vote.vote_date))} · ${link(vote.source_url, roll)}</div>`;
}

function billBlock(bill: ProfileBill): string {
  const filings = bill.filings.map((url, i) => link(url, `filing ${i + 1}`)).join(', ');
  return `<div class="pf-bill"><div class="sm">${link(bill.congressgov_url, bill.title)}</div>` +
    bill.votes.map(voteLine).join('') +
    `<div class="fid">Lobbied on in ${plural(bill.filings.length, 'filing')}: ${filings}</div></div>`;
}

function votes(funder: ProfileFunder): string {
  if (funder.bills.length === 0) {
    const lobbied = funder.lobbied_bill_count > 0 ? ` Lobbied on ${plural(funder.lobbied_bill_count, 'bill')}.` : '';
    return `<p class="xs mut pf-votes">No matching votes yet.${escapeHtml(lobbied)}</p>`;
  }
  const count = `Voted on ${funder.bills.length} of the ${plural(funder.lobbied_bill_count, 'bill')} it lobbied on`;
  return `<div class="pf-votes"><p class="xs">${escapeHtml(count)}</p>${funder.bills.map(billBlock).join('')}</div>`;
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
  return `<div class="pf-blocs"><p class="xs">Passes on gifts${escapeHtml(donors)}. Who they also give to:</p>` +
    `<div class="pf-blocbar" role="img" aria-label="${escapeHtml(blocs.map((b) => `${b.name} ${blocShare(b.amount_cents, total)}`).join(', '))}">${bar}</div>` +
    `<ul class="pf-legend">${legend}</ul>` +
    '<p class="xs"><a class="lnk" href="/receipts/app/method#donor-blocs">How donor blocs are found</a></p></div>';
}

function memberCell(funder: ProfileFunder): string {
  return `<div class="pf-cell"><div class="pf-money">${escapeHtml(money(funder.amount_cents))}</div>${donorBlocs(funder)}` +
    `<details class="pf-gifts"><summary class="xs mut">${plural(funder.gift_count, 'filed gift')}</summary>${funder.gifts.map(giftLine).join('')}</details>` +
    `${votes(funder)}</div>`;
}

function challengerCell(funder: ProfileFunder): string {
  const amount = funder.challenger_amount_cents === null ? DASH : money(funder.challenger_amount_cents);
  return `<div class="pf-cell"><div class="pf-money">${escapeHtml(amount)}</div><p class="xs mut">No votes yet.</p></div>`;
}

function funderRow(funder: ProfileFunder, place: number, withChallenger: boolean): string {
  const cells = withChallenger
    ? `<div class="pf-row">${memberCell(funder)}${challengerCell(funder)}</div>`
    : memberCell(funder);
  const conduit = funder.donor_count === null ? '' : ' <span class="pf-tag">conduit</span>';
  return `<section class="pf-fund"><p class="kick">Funder ${place}: ${escapeHtml(funder.name)}${conduit}</p>${cells}</section>`;
}

function funderRows(screen: ProfileScreen, shown: number, withChallenger: boolean): string {
  if (screen.funders.length === 0) {
    return '<p class="stamp grey">No receipts yet</p><p class="sm mut">No committee has a filed gift to this member yet.</p>';
  }
  const rows = screen.funders.slice(0, shown).map((funder, i) => funderRow(funder, i + 1, withChallenger));
  const more = screen.funders.length > shown
    ? `<button type="button" class="rate" id="funders-all">Show all ${screen.funders.length} funders</button>`
    : '';
  return rows.join('') + more;
}

function rollLabel(roll: CountedRollCall): string {
  if (roll.swipe_kind === 'amendment') return `Amendment: ${roll.amendment_purpose ?? roll.title ?? roll.question}`;
  return roll.title ?? roll.document ?? roll.question;
}

function countedVoteLine(position: string, roll: CountedRollCall): string {
  const chamber = roll.chamber === 'H' ? 'House' : 'Senate';
  const document = roll.document === null ? '' : `${roll.document} · `;
  return `<div class="pf-cast ${escapeHtml(position)}"><div class="sm">${escapeHtml(rollLabel(roll))}</div>` +
    `<div class="xs"><strong>${escapeHtml(POSITIONS[position] ?? position)}</strong> · ${escapeHtml(shortDate(roll.vote_date))}</div>` +
    `<div class="fid">${escapeHtml(document)}${escapeHtml(roll.question)} · ${link(roll.source_url, `${chamber} roll call ${roll.roll_number}`)}</div></div>`;
}

// The member's positions on the counted roll calls (passage, amendments, conference reports, veto overrides), newest
// first. Left out when either file is missing or the member has no counted vote.
function voteSection(extras: ProfileExtras, shown: number): string {
  if (extras.votes === null || extras.rolls === null) return '';
  const rolls = new Map(extras.rolls.roll_calls.map((roll) => [roll.roll, roll]));
  const lines = extras.votes.votes.flatMap((vote) => {
    const roll = rolls.get(vote.roll);
    return roll === undefined ? [] : [countedVoteLine(vote.position, roll)];
  });
  if (lines.length === 0) return '';
  const more = lines.length > shown
    ? `<button type="button" class="rate" id="votes-all">Show all ${lines.length} votes</button>`
    : '';
  return '<p class="kick" id="pf-votes">How they voted, newest first</p>' +
    '<p class="xs mut">Votes to pass bills, change them by amendment, accept conference reports or override vetoes, ' +
    'in this Congress and the last.</p>' + lines.slice(0, shown).join('') + more;
}

// The switch shows only on the profile view and only when the member has money on file from some race.
function moneySwitch(allCycles: ProfileAllCycles | null, money: MoneyView): string {
  if (allCycles === null) return '';
  const tab = (value: MoneyView, label: string): string =>
    `<button type="button" role="tab" data-money="${value}" aria-selected="${money === value}">${label}</button>`;
  return `<div class="tabs pf-switch" role="tablist" aria-label="Money shown">${tab('campaign', 'This campaign')}${tab('all', 'All cycles')}</div>`;
}

// FEC's two-year cycle, named by both years: 2024 reads 2023–24.
function cycleName(cycle: number): string {
  return `${cycle - 1}–${String(cycle).slice(2)}`;
}

function fecCandidateLink(campaign: ProfileCampaign, cycle: number): string {
  return link(`https://www.fec.gov/data/candidate/${encodeURIComponent(campaign.fec_id)}/?cycle=${cycle}`,
    `${campaign.office ?? 'Office not filed'} · ${campaign.fec_id}`);
}

function campaignLines(campaign: ProfileCampaign, cycle: number): string {
  const parts = [
    `From people ${money(campaign.individual_cents)}`,
    `from committees ${money(campaign.committee_cents)}`,
    `from parties ${money(campaign.party_cents)}`,
  ].join(' · ');
  // Their own money gets its own line and stays out of the total (Craig, Dec 17, 2026: "Add it as its own line").
  const own = campaign.own_cents === 0
    ? ''
    : `<div class="xs">Their own money ${escapeHtml(money(campaign.own_cents))}, not counted in the total</div>`;
  const total = campaign.total_receipts_cents === null
    ? ''
    : `<div class="fid">All receipts ${escapeHtml(money(campaign.total_receipts_cents))}, loans, transfers and their own money included</div>`;
  const through = campaign.coverage_end_date === null ? 'Report date not filed' : `Reported through ${shortDate(campaign.coverage_end_date)}`;
  return `<div class="pf-camp"><div class="sm">${fecCandidateLink(campaign, cycle)} · <b>${escapeHtml(money(campaign.contributions_cents))}</b></div>` +
    `<div class="xs">${escapeHtml(parts)}</div>${own}${total}<div class="fid">${escapeHtml(through)}</div></div>`;
}

// One bar per cycle, newest on top, each as wide as its share of the biggest; a tap opens that cycle's campaigns.
function raceBar(race: ProfileRace, biggest: number): string {
  const width = biggest > 0 ? Math.max(1, Math.round((race.contributions_cents / biggest) * 100)) : 0;
  return `<details class="pf-race"><summary><span class="pf-race-yr">${escapeHtml(cycleName(race.cycle))}</span>` +
    `<span class="pf-race-bar"><i style="width:${width}%"></i></span>` +
    `<span class="pf-race-amt">${escapeHtml(money(race.contributions_cents))}</span></summary>` +
    `${race.campaigns.map((campaign) => campaignLines(campaign, race.cycle)).join('')}</details>`;
}

function allCyclesOverview(allCycles: ProfileAllCycles): string {
  const tiles: string[] = [];
  if (allCycles.contributions_cents !== null) {
    tiles.push(tile(money(allCycles.contributions_cents), 'Raised from people, committees and parties, every race'));
  }
  if (allCycles.races.length > 0 && allCycles.first_cycle !== null && allCycles.last_cycle !== null) {
    tiles.push(tile(String(allCycles.races.length),
      `${allCycles.races.length === 1 ? 'Cycle' : 'Cycles'} with a campaign, ${allCycles.first_cycle - 1}–${allCycles.last_cycle}`));
  }
  if (tiles.length === 0) return '';
  const biggest = Math.max(0, ...allCycles.races.map((race) => race.contributions_cents));
  const bars = [...allCycles.races].reverse().map((race) => raceBar(race, biggest)).join('');
  return `<p class="kick">Overview, every race</p><div class="pf-nums">${tiles.join('')}</div>` +
    (bars === '' ? '' : `<div class="pf-races">${bars}</div>`) +
    '<p class="xs mut">As each campaign reported it to the FEC, House, Senate and President alike. ' +
    'This campaign\'s figure counts itemized gifts from people, so the two measure differently.</p>';
}

function careerGiftLine(gift: ProfileCareerGift): string {
  const image = gift.image_number === null
    ? 'image not filed'
    : link(filingLink(gift.image_number), `image ${gift.image_number}`);
  return `<div class="fid">${escapeHtml(shortDate(gift.contribution_date))} · ${escapeHtml(money(gift.amount_cents))} · ` +
    `${escapeHtml(cycleName(gift.cycle))} · ${earmarkNote(gift)}FEC row ${escapeHtml(gift.source_id)} · ${image}</div>`;
}

function careerFunderRow(funder: ProfileCareerFunder, place: number): string {
  const years = funder.first_cycle === funder.last_cycle
    ? cycleName(funder.first_cycle)
    : `${funder.first_cycle - 1}–${funder.last_cycle}`;
  return `<section class="pf-fund"><p class="kick">Funder ${place}: ${escapeHtml(funder.name)}</p>` +
    `<div class="pf-cell"><div class="pf-money">${escapeHtml(money(funder.amount_cents))}</div>` +
    `<details class="pf-gifts"><summary class="xs mut">${plural(funder.gift_count, 'filed gift')}, ${escapeHtml(years)}</summary>` +
    `${funder.gifts.map(careerGiftLine).join('')}</details></div></section>`;
}

function careerFunderSection(allCycles: ProfileAllCycles, shown: number): string {
  const head = '<p class="kick" id="pf-funders">Who funded them across every race, biggest first</p>' +
    '<p class="xs mut">Committees that gave in any race, donors\' gifts they passed on included, refunds netted. Lobbying and votes beside each funder are on This campaign.</p>';
  if (allCycles.funders.length === 0) {
    return head + '<p class="stamp grey">No receipts yet</p><p class="sm mut">No committee has a filed gift to this member in any race.</p>';
  }
  const rows = allCycles.funders.slice(0, shown).map((funder, i) => careerFunderRow(funder, i + 1));
  const more = allCycles.funders.length > shown
    ? `<button type="button" class="rate" id="funders-all">Show all ${allCycles.funders.length} funders</button>`
    : '';
  const cut = allCycles.funder_count > allCycles.funders.length && allCycles.funders.length <= shown
    ? `<p class="xs mut">The ${allCycles.funders.length} biggest of ${allCycles.funder_count} committees that gave.</p>`
    : '';
  return head + rows.join('') + more + cut;
}

function funderSection(screen: ProfileScreen, shown: number, withChallenger: boolean): string {
  return '<p class="kick" id="pf-funders">Who funds them, biggest first</p>' +
    '<p class="xs mut">Committees that gave, donors\' gifts they passed on included, refunds netted. Under each: the member\'s votes on the bills it lobbied on. ' +
    'A lobbying filing says a funder lobbied on a bill, not which side it took.</p>' +
    funderRows(screen, shown, withChallenger);
}

export function renderProfile(screen: ProfileScreen, options: Partial<ProfileOptions> = {}): string {
  const view = screen.challenger === null ? 'profile' : options.view ?? 'profile';
  const extras = options.extras ?? NO_EXTRAS;
  const funders = options.funders ?? FUNDERS_SHOWN;
  const retrieved = screen.lobbying_retrieved_on === null ? '' : `, retrieved ${shortDate(screen.lobbying_retrieved_on)}`;
  const allCycles = screen.all_cycles ?? null;
  const moneyView = allCycles === null ? 'campaign' : options.money ?? 'campaign';
  const moneyBlocks = moneyView === 'all' && allCycles !== null
    ? [allCyclesOverview(allCycles), careerFunderSection(allCycles, funders)]
    : [overview(extras), proIsraelBlock(screen.pro_israel ?? null), funderSection(screen, funders, false)];
  const body = view === 'compare'
    ? [funderSection(screen, funders, true)]
    : [summaryBlock(screen.summary ?? null), leftRightBlock(screen.left_right ?? null), moneySwitch(allCycles, moneyView), ...moneyBlocks, voteSection(extras, options.votes ?? VOTES_SHOWN)];
  return [
    '<p class="kick">Profile</p>',
    header(screen, view),
    toggle(screen, view),
    ...body,
    `<p class="sm"><a class="lnk" href="/receipts/app/member?id=${escapeHtml(screen.candidate_id)}">Every gift, people included ›</a></p>`,
    `<p class="xs mut">Filed thru ${escapeHtml(shortDate(screen.filed_thru))} · Lobbying filings from lda.gov${escapeHtml(retrieved)}</p>`,
  ].join('');
}
