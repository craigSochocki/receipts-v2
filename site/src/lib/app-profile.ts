// The member profile, layout E19 (docs/decisions.md, "Member profile E19"). A receipt card holds who they are: photo,
// name, where their votes sit in their party, and the written summary. Three questions follow: who funds them, whether
// pro-Israel PACs back them, and whether they vote with their party. A toggle opens the challenger comparison. Behavior
// with evidence only: no line says why a member voted. A figure shows only when real data backs it. Pure builders, so
// tests read the markup.

import { filingLink } from './filing-link';
import { money } from './format';
import { escapeHtml, shortDate } from './member-receipt';
import { partyDot } from './party-dot';
import type {
  CountedRollCall, MemberScreen, MemberVotesScreen, ProfileAllCycles, ProfileBill, ProfileCampaign, ProfileCareerFunder,
  ProfileCareerGift, ProfileClaim, ProfileFunder, ProfileGift, ProfileLeftRight, ProfileOutside, ProfilePacMoney,
  ProfileProIsrael, ProfileRace, ProfileScreen, ProfileSentence, ProfileSummary, ProfileVote, RollCallsScreen,
} from './screens.generated';

export const FUNDERS_SHOWN = 5;
export const VOTES_SHOWN = 3;
export const GIFTS_SHOWN = 10;

export type ProfileView = 'profile' | 'compare';
// The money switch: this term, or every race on record.
export type MoneyView = 'campaign' | 'all';
// The vote switch: only votes against most of their party, or every counted vote.
export type VotesView = 'against' | 'all';

// The files beside profiles/<id>.json the profile reads. Each is null when it did not load.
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
  voteView: VotesView;
  extras: ProfileExtras;
}

const NO_EXTRAS: ProfileExtras = { member: null, votes: null, rolls: null };

const DASH = '—';
const PARTIES: Record<string, string> = { DEM: 'Democrat', REP: 'Republican', IND: 'Independent' };
const PARTY_PLURAL: Record<string, string> = { D: 'Democrats', R: 'Republicans', I: 'independents' };
const PARTY_LETTER: Record<string, string> = { DEM: 'D', REP: 'R', IND: 'I' };
const POSITIONS: Record<string, string> = { yes: 'Voted yes', no: 'Voted no', present: 'Voted present', not_voting: 'Did not vote' };
const STATES: Record<string, string> = {
  AL: 'Alabama', AK: 'Alaska', AZ: 'Arizona', AR: 'Arkansas', CA: 'California', CO: 'Colorado', CT: 'Connecticut',
  DE: 'Delaware', FL: 'Florida', GA: 'Georgia', HI: 'Hawaii', ID: 'Idaho', IL: 'Illinois', IN: 'Indiana', IA: 'Iowa',
  KS: 'Kansas', KY: 'Kentucky', LA: 'Louisiana', ME: 'Maine', MD: 'Maryland', MA: 'Massachusetts', MI: 'Michigan',
  MN: 'Minnesota', MS: 'Mississippi', MO: 'Missouri', MT: 'Montana', NE: 'Nebraska', NV: 'Nevada', NH: 'New Hampshire',
  NJ: 'New Jersey', NM: 'New Mexico', NY: 'New York', NC: 'North Carolina', ND: 'North Dakota', OH: 'Ohio',
  OK: 'Oklahoma', OR: 'Oregon', PA: 'Pennsylvania', RI: 'Rhode Island', SC: 'South Carolina', SD: 'South Dakota',
  TN: 'Tennessee', TX: 'Texas', UT: 'Utah', VT: 'Vermont', VA: 'Virginia', WA: 'Washington', WV: 'West Virginia',
  WI: 'Wisconsin', WY: 'Wyoming', DC: 'District of Columbia', PR: 'Puerto Rico', GU: 'Guam', VI: 'Virgin Islands',
  AS: 'American Samoa', MP: 'Northern Mariana Islands',
};
// What a yes did, by the kind of roll call, until a reviewed plain-language line exists for each vote.
const YES_MEANS: Record<string, string> = {
  passage: 'pass the bill',
  amendment: 'add the amendment',
  concur: 'accept the other chamber\'s version',
  conference_report: 'accept the final version',
  veto_override: 'override the veto',
};
// Public-domain portraits by Bioguide ID (github.com/unitedstates/images).
const PHOTO = 'https://unitedstates.github.io/images/congress';
const SQUARES_SHOWN = 18;

function plural(count: number, one: string, many = `${one}s`): string {
  return `${count} ${count === 1 ? one : many}`;
}

// Only https links leave the page; anything else shows as text.
function link(url: string | null, label: string): string {
  return url !== null && url.startsWith('https://')
    ? `<a href="${escapeHtml(url)}" rel="noopener">${escapeHtml(label)}</a>`
    : escapeHtml(label);
}

function isSenate(screen: ProfileScreen): boolean {
  return screen.candidate_id.startsWith('S');
}

function seat(screen: ProfileScreen): string {
  if (isSenate(screen)) return `${screen.state} Senate`;
  return screen.district === '00' ? `${screen.state} at large` : `${screen.state}-${screen.district ?? '??'}`;
}

function party(code: string | null): string {
  return code === null ? 'Party not filed' : PARTIES[code] ?? code;
}

function partyClass(code: string | null): string {
  return code === 'DEM' ? 'pc-d' : code === 'REP' ? 'pc-r' : 'pc-i';
}

// A few words behind a ⓘ, opened by the same listener as the summary's claims (wireClaims).
function info(id: string, text: string, label = 'What this means'): { button: string; panel: string } {
  return {
    button: `<button type="button" class="pf-i" data-claim aria-expanded="false" aria-controls="${id}" aria-label="${escapeHtml(label)}">ⓘ</button>`,
    panel: `<p class="figs" id="${id}" hidden>${escapeHtml(text)}</p>`,
  };
}

// ---- The receipt card: who they are ----

// A missing portrait leaves the empty frame: profile.astro hides an image that fails to load. A published
// snapshot can omit a field entirely, so every check here treats a missing field the same as a null one.
function photo(screen: ProfileScreen): string {
  if (screen.bioguide_id == null) return '<span class="pf-pic" aria-hidden="true"></span>';
  const id = encodeURIComponent(screen.bioguide_id);
  return `<span class="pf-pic"><img src="${PHOTO}/225x275/${id}.jpg" srcset="${PHOTO}/450x550/${id}.jpg 2x" ` +
    `width="64" height="78" alt="Portrait of ${escapeHtml(screen.display_name ?? 'the member')}" decoding="async"></span>`;
}

function metaLine(screen: ProfileScreen): string {
  const where = STATES[screen.state] ?? screen.state;
  const who = screen.party === null ? `${where}, party not filed` : `${where} ${party(screen.party)}`;
  const role = isSenate(screen) ? 'Senator' : 'Representative';
  const since = screen.chamber_since == null ? role : `${role} since ${screen.chamber_since}`;
  const district = isSenate(screen) ? '' : ` · ${seat(screen)}`;
  return `${who}${district} · ${since}`;
}

function cardHead(screen: ProfileScreen): string {
  return `<div class="pf-hd">${photo(screen)}<div><h1 class="pf-nm">${partyDot(screen.party)}` +
    `${escapeHtml(screen.display_name ?? 'Name not filed')}</h1><p class="pf-meta">${escapeHtml(metaLine(screen))}</p></div></div>`;
}

function ordinal(n: number): string {
  const tens = n % 100;
  const suffix = tens >= 11 && tens <= 13 ? 'th' : ({ 1: 'st', 2: 'nd', 3: 'rd' } as Record<number, string>)[n % 10] ?? 'th';
  return `${n}${suffix}`;
}

// -1..+1 on Voteview's scale to a percent across the ruler.
function across(score: number): number {
  return ((Math.max(-1, Math.min(1, score)) + 1) / 2) * 100;
}

function pct(value: number): string {
  return `${value.toFixed(1)}%`;
}

// Where their votes sit (Craig, Dec 17, 2026: "Band and party middle"). The band spans the middle 80% of their party in
// their chamber, the tick marks the party's middle, the dot is the member. Same wording rule for every party.
function ruler(leftRight: ProfileLeftRight | null): string {
  if (leftRight === null) return '';
  const letter = PARTY_LETTER[leftRight.party];
  const group = `${leftRight.chamber} ${PARTY_PLURAL[letter ?? ''] ?? 'members of their party'}`;
  const middle = leftRight.party === 'OTHER' ? null : leftRight.party_middle ?? null;
  const band = middle !== null && leftRight.party_low !== null && leftRight.party_high !== null
    ? `<span class="pf-band ${partyClass(leftRight.party)}" style="left:${pct(across(leftRight.party_low))};` +
      `width:${pct(across(leftRight.party_high) - across(leftRight.party_low))}"></span>`
    : '';
  const tick = middle === null ? '' : `<span class="pf-tick ${partyClass(leftRight.party)}" style="left:${pct(across(middle))}"></span>`;
  const score = leftRight.score.toFixed(2);
  const side = middle === null ? null : leftRight.score > middle ? 'Right' : leftRight.score < middle ? 'Left' : 'At';
  const where = `the ${ordinal(leftRight.congress)} Congress ${leftRight.chamber}`;
  const spoken = side === null
    ? `Voteview places their votes in ${where} at ${score}, from -1, the left of Congress, to +1, the right.`
    : `Voteview places their votes in ${where} at ${score}, ${side === 'At' ? 'at' : `${side.toLowerCase()} of`} the middle of ${group}, ${middle?.toFixed(2)}.`;
  const detail = `Voteview scores every member's roll call votes in ${escapeHtml(where)} from -1, the left of Congress, to +1, ` +
    `the right. This member: ${escapeHtml(score)}.` +
    (middle === null ? '' : ` The shaded band holds the middle 80% of ${escapeHtml(group)}; the tick marks their middle, ${escapeHtml(middle.toFixed(2))}.`) +
    ' Scores: <a class="lnk" href="https://voteview.com/">Voteview</a>, UCLA.';
  const say = side === null ? 'Where their votes sit' : side === 'At' ? 'At their party\'s middle' : `${side} of party middle`;
  return `<div class="pf-rl" role="img" aria-label="${escapeHtml(spoken)}"><span class="pf-tr"></span><span class="pf-mid"></span>` +
    `${band}${tick}<i class="pf-dot" style="left:${pct(across(leftRight.score))}"></i></div>` +
    '<div class="pf-rlab" aria-hidden="true"><span>Left</span><span>Right</span></div>' +
    `<button type="button" class="pf-say" data-claim aria-expanded="false" aria-controls="pf-rl-more">${say} ›</button>` +
    `<p class="figs" id="pf-rl-more" hidden>${detail}</p>`;
}

// A claim's records: a page on this site, a section of this profile, or nothing.
function claimLink(url: string | null): string {
  if (url === null || !(url.startsWith('/receipts/') || url.startsWith('#pf-'))) return '';
  return ` <a class="lnk" href="${escapeHtml(url)}">${url.startsWith('#') ? 'See below' : 'The filings'} ›</a>`;
}

const CLAIM = /\[([^\]]+)\]\(([a-z_]+)\)/g;

// A sentence is written with its claims as [text](fact_id); each claim is a solid mono underline that unfolds its
// record (a dotted line would mean forecast).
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
    html += `<button type="button" class="pf-us" data-claim aria-expanded="false" aria-controls="${panel}">${escapeHtml(match[1])}</button>`;
    panels.push(`<div class="figs" id="${panel}" hidden><p>${escapeHtml(claim?.detail ?? '')}${claimLink(claim?.link ?? null)}</p></div>`);
    last = (match.index ?? 0) + match[0].length;
    place += 1;
  }
  return `<p class="pf-s">${html}${escapeHtml(line.text.slice(last))}</p>${panels.join('')}`;
}

// The written summary: only sentences whose every claim matched tonight's facts reach the file.
function summaryBlock(summary: ProfileSummary | null): string {
  if (summary === null || summary.sentences.length === 0) return '';
  const note = info('pf-sum-i', `AI-written, ${summary.basis}. Tap an underlined figure for its record.`, 'How this was written');
  return `<p class="pf-cap"><span class="pf-stp">AI-written · ${escapeHtml(shortDate(summary.written_on))}</span>${note.button}</p>${note.panel}` +
    `<div class="pf-sum">${summary.sentences.map(sentence).join('')}</div>`;
}

function backLink(screen: ProfileScreen): string {
  return `<a class="pf-back" href="/receipts/app/explore">‹ ${isSenate(screen) ? 'Senate' : 'House'}</a>`;
}

function card(screen: ProfileScreen): string {
  const compare = screen.challenger == null
    ? '<p class="pf-cmp mut">No challenger has filed for this seat\'s next election yet.</p>'
    : '<p class="pf-cmp"><button type="button" class="lnk" data-view="compare">Compare with challenger ›</button></p>';
  return `<div class="slip pf-slip"><div class="rcpt pf-card"><p class="rh">MEMBER RECEIPT</p>${cardHead(screen)}` +
    `${ruler(screen.left_right ?? null)}${summaryBlock(screen.summary ?? null)}${compare}</div></div>`;
}

// ---- Who funds them? ----

// Itemized gifts from people plus committee gifts, as Explore counts a seat's money. Null when neither is filed.
export function raisedCents(member: MemberScreen | null): number | null {
  if (member === null) return null;
  const parts = member.figures.filter((figure) =>
    (figure.key === 'individual_itemized_cents' || figure.key === 'committee_contributions_cents') && figure.value !== null);
  return parts.length === 0 ? null : parts.reduce((sum, figure) => sum + (figure.value ?? 0), 0);
}

// The switch shows only when the member has money on file from some race.
function moneySwitch(allCycles: ProfileAllCycles | null, view: MoneyView): string {
  if (allCycles === null) return '';
  const tab = (value: MoneyView, label: string): string =>
    `<button type="button" role="tab" data-money="${value}" aria-selected="${view === value}">${label}</button>`;
  return `<div class="pf-pill" role="tablist" aria-label="Money shown">${tab('campaign', 'This term')}${tab('all', 'Lifetime')}</div>`;
}

// FEC's two-year cycle, named by both years: 2024 reads 2023–24.
function cycleName(cycle: number): string {
  return `${cycle - 1}–${String(cycle).slice(2)}`;
}

// This term's races: the last cycle for the House, the last three (six years) for the Senate.
function termRaces(screen: ProfileScreen, allCycles: ProfileAllCycles): ProfileRace[] {
  if (allCycles.last_cycle === null) return [];
  const first = allCycles.last_cycle - (isSenate(screen) ? 6 : 2);
  return allCycles.races.filter((race) => race.cycle > first);
}

function span(races: ProfileRace[]): string {
  const first = Math.min(...races.map((race) => race.cycle));
  const last = Math.max(...races.map((race) => race.cycle));
  return first === last ? cycleName(first) : `${first - 1}–${String(last).slice(2)}`;
}

// A figure per $1 from people: 25¢, $1.10. A dash when nothing came from people.
export function perDollar(cents: number, people: number): string {
  if (people <= 0) return DASH;
  const ratio = cents / people;
  if (ratio >= 0.995) return `$${ratio.toFixed(2)}`;
  if (cents > 0 && ratio < 0.005) return '<1¢';
  return `${Math.round(ratio * 100)}¢`;
}

function fecCandidateLink(campaign: ProfileCampaign, cycle: number): string {
  return link(`https://www.fec.gov/data/candidate/${encodeURIComponent(campaign.fec_id)}/?cycle=${cycle}`,
    `${campaign.office ?? 'Office not filed'} ${cycleName(cycle)}`);
}

interface Bar {
  label: string;
  parts: { cents: number; cls: string }[];
  detail: string;
}

function barTotal(bar: Bar): number {
  return bar.parts.reduce((sum, part) => sum + part.cents, 0);
}

function barRow(bar: Bar, people: number, biggest: number): string {
  const total = barTotal(bar);
  const figure = perDollar(total, people);
  const fills = bar.parts.filter((part) => part.cents > 0).map((part) =>
    `<i class="${part.cls}" style="width:${pct(biggest > 0 ? (part.cents / biggest) * 100 : 0)}"></i>`).join('');
  const spoken = `${bar.label}: ${money(total)}${people > 0 ? `, ${figure} per $1 from people` : ''}`;
  return `<details class="pf-mb"><summary aria-label="${escapeHtml(spoken)}"><span class="pf-mb-l">${escapeHtml(bar.label)}</span>` +
    `<span class="pf-bb">${fills}</span><span class="pf-mb-v">${escapeHtml(figure)}</span></summary>` +
    `<div class="figs">${bar.detail}</div></details>`;
}

// Four bars on one scale where money from people is the $1 baseline (Craig, Dec 17, 2026, F1). Outside money was never
// given to them, so it stays its own bar: solid for spending for them, lighter for spending against their strongest rival.
function fundingBars(screen: ProfileScreen, view: MoneyView): string {
  const allCycles = screen.all_cycles ?? null;
  if (allCycles === null) return '';
  const races = view === 'all' ? allCycles.races : termRaces(screen, allCycles);
  if (races.length === 0) return '';
  const campaigns = races.flatMap((race) => race.campaigns.map((campaign) => ({ campaign, cycle: race.cycle })));
  const sum = (pick: (campaign: ProfileCampaign) => number): number => campaigns.reduce((total, { campaign }) => total + pick(campaign), 0);
  const people = sum((c) => c.individual_cents);
  const outside: ProfileOutside | null = screen.outside ?? null;
  const years = span(races);
  const filings = `<p class="fid">FEC: ${campaigns.map(({ campaign, cycle }) => fecCandidateLink(campaign, cycle)).join(' · ')}</p>`;
  const given = (cents: number, what: string): string => `<p>${escapeHtml(money(cents))} ${escapeHtml(what)}, ${escapeHtml(years)}.</p>${filings}`;
  const pacs = sum((c) => c.committee_cents);
  const partyMoney = sum((c) => c.party_cents);
  const bars: Bar[] = [
    { label: 'People', parts: [{ cents: people, cls: 'k' }], detail: given(people, 'from people, as each campaign reported it') },
    { label: 'PACs', parts: [{ cents: pacs, cls: 'g' }], detail: given(pacs, 'from PACs and other committees') },
    { label: 'Party', parts: [{ cents: partyMoney, cls: partyClass(screen.party) }], detail: given(partyMoney, 'from party committees') },
  ];
  if (outside !== null) {
    const spentFor = view === 'all' ? outside.all_for_cents : outside.campaign_for_cents;
    const spentAgainst = view === 'all' ? outside.all_against_cents : outside.campaign_against_cents;
    bars.push({
      label: 'Outside groups',
      parts: [{ cents: spentFor, cls: 'k' }, { cents: spentAgainst, cls: 'h' }],
      detail: `<p>${escapeHtml(money(spentFor))} spent for them and ${escapeHtml(money(spentAgainst))} spent against their strongest rival, ` +
        `${escapeHtml(years)}. Outside groups spend on their own; this money was never given to the member.</p>`,
    });
  }
  const biggest = Math.max(...bars.map(barTotal));
  const key = info('pf-fund-i', 'Each bar is measured against money from people: PACs at 25¢ means a quarter as much as people gave.' +
    (outside === null ? '' : ' Outside groups is money others spent, not money given to the member. ' +
      'The lighter part was spent against their strongest rival.'));
  const own = sum((c) => c.own_cents);
  const ownLine = own === 0 ? '' : `<p class="pf-lg">Their own money, ${escapeHtml(money(own))}, is left out.</p>`;
  return `<div class="pf-bars">${bars.map((bar) => barRow(bar, people, biggest)).join('')}</div>` +
    `<p class="pf-lg">${people > 0 ? 'Per $1 from people.' : 'No money from people on file, so no per-dollar figures.'}` +
    `${outside === null ? '' : ' Lighter: spent against their rival'}${key.button}</p>${key.panel}${ownLine}`;
}

// A donor's gift the committee passed on, as the member's committee filed it.
function earmarkNote(gift: { earmarked: boolean }): string {
  return gift.earmarked ? 'passed on from a donor · ' : '';
}

// A gift line wraps only between its parts, never through the middle of an FEC row or image number:
// each part is a nowrap span (the .pf-fid-s rule in app.css), so the eye keeps every number whole.
function giftLine(gift: ProfileGift): string {
  const image = gift.image_number === null
    ? 'image not filed'
    : link(filingLink(gift.image_number), `image ${gift.image_number}`);
  return `<div class="fid"><span class="pf-fid-s">${escapeHtml(shortDate(gift.contribution_date))} · ${escapeHtml(money(gift.amount_cents))} · ${earmarkNote(gift)}</span> ` +
    `<span class="pf-fid-s">FEC row ${escapeHtml(gift.source_id)} ·</span> <span class="pf-fid-s">${image}</span></div>`;
}

// A funder's gifts past the first screenful wait behind a toggle that profile.astro flips in place,
// so opening it never redraws the page or closes the funder row the visitor is reading.
function giftLines(lines: string[], id: string): string {
  if (lines.length <= GIFTS_SHOWN) return lines.join('');
  const panel = `pf-gifts-${id.replace(/[^A-Za-z0-9-]/g, '-')}`;
  return lines.slice(0, GIFTS_SHOWN).join('') +
    `<div id="${panel}" hidden>${lines.slice(GIFTS_SHOWN).join('')}</div>` +
    `<button type="button" class="pf-t" data-gifts aria-expanded="false" aria-controls="${panel}" ` +
    `data-show="Show all ${lines.length} gifts" data-hide="Show the first ${GIFTS_SHOWN} gifts">Show all ${lines.length} gifts</button>`;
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

// One square per bill the funder lobbied on: filled when the member voted on it, hollow when they missed every vote on
// it, a dash when it never came to a vote they could cast. Lobbying shows a bill, not a side.
export function billSquares(funder: ProfileFunder): string {
  if (funder.lobbied_bill_count === 0) return '<span class="pf-sq"><span class="pf-sq-n">No lobbying found ›</span></span>';
  const voted = funder.bills.filter((bill) => bill.votes.some((vote) => vote.position !== 'not_voting')).length;
  const missed = funder.bills.length - voted;
  const never = Math.max(0, funder.lobbied_bill_count - funder.bills.length);
  const marks = [...Array<string>(voted).fill('on'), ...Array<string>(missed).fill('ms'), ...Array<string>(never).fill('nv')];
  const shown = marks.slice(0, SQUARES_SHOWN).map((mark) => `<i class="${mark}"></i>`).join('');
  const more = marks.length > SQUARES_SHOWN ? `<span class="pf-sq-more">+${marks.length - SQUARES_SHOWN}</span>` : '';
  const spoken = `Voted on ${voted} of the ${plural(funder.lobbied_bill_count, 'bill')} it lobbied on` +
    (missed > 0 ? `, missed every vote on ${missed}` : '');
  return `<span class="pf-sq" role="img" aria-label="${escapeHtml(spoken)}">${shown}${more}` +
    `<span class="pf-sq-n" aria-hidden="true">${voted} of ${funder.lobbied_bill_count} ›</span></span>`;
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

function funderTop(name: string, cents: number, tag = ''): string {
  return `<span class="pf-fr-top"><span class="pf-fr-n">${escapeHtml(name)}${tag}</span><b>${escapeHtml(money(cents))}</b></span>`;
}

function giftsList(gifts: string, count: number): string {
  return `<p class="xs mut">${plural(count, 'filed gift')}</p>${gifts}`;
}

// A conduit row keeps its donor-bloc bar in view and has no squares: it lobbies on nothing itself.
function funderRow(funder: ProfileFunder): string {
  if (funder.donor_count !== null) {
    return `<section class="pf-fr">${funderTop(funder.name, funder.amount_cents, '<span class="pf-tag">Conduit</span>')}` +
      `${donorBlocs(funder)}<details class="pf-more"><summary class="xs">${plural(funder.gift_count, 'filed gift')} ›</summary>` +
      `${giftLines(funder.gifts.map(giftLine), funder.committee_id)}</details></section>`;
  }
  return `<details class="pf-fr"><summary>${funderTop(funder.name, funder.amount_cents)}${billSquares(funder)}</summary>` +
    `<div class="pf-fr-in">${votes(funder)}${giftsList(giftLines(funder.gifts.map(giftLine), funder.committee_id), funder.gift_count)}</div></details>`;
}

function allButton(count: number, shown: number): string {
  return count > shown ? `<button type="button" class="pf-t" id="funders-all">All ${count} funders ›</button>` : '';
}

const NO_RECEIPTS = '<p class="stamp grey">No receipts yet</p><p class="sm mut">No committee has a filed gift to this member yet.</p>';

function funderList(screen: ProfileScreen, shown: number): string {
  if (screen.funders.length === 0) return NO_RECEIPTS;
  const rows = screen.funders.slice(0, shown);
  const key = info('pf-sq-i', 'A lobbying filing says a funder lobbied on a bill, not which side it took. ' +
    'Filled: they voted on it. Hollow: they missed every vote on it. Dash: it never came to a vote they could cast.',
  'What the squares mean');
  const keyLine = rows.some((funder) => funder.donor_count === null && funder.lobbied_bill_count > 0)
    ? '<p class="pf-lg"><span aria-hidden="true">■</span> voted · <span aria-hidden="true">□</span> missed · ' +
      `<span aria-hidden="true">▬</span> not voted · Bills, not sides${key.button}</p>${key.panel}`
    : '';
  return rows.map(funderRow).join('') + keyLine + allButton(screen.funders.length, shown);
}

function careerGiftLine(gift: ProfileCareerGift): string {
  const image = gift.image_number === null
    ? 'image not filed'
    : link(filingLink(gift.image_number), `image ${gift.image_number}`);
  return `<div class="fid"><span class="pf-fid-s">${escapeHtml(shortDate(gift.contribution_date))} · ${escapeHtml(money(gift.amount_cents))} · ${escapeHtml(cycleName(gift.cycle))} · ${earmarkNote(gift)}</span> ` +
    `<span class="pf-fid-s">FEC row ${escapeHtml(gift.source_id)} ·</span> <span class="pf-fid-s">${image}</span></div>`;
}

function careerFunderRow(funder: ProfileCareerFunder): string {
  const years = funder.first_cycle === funder.last_cycle
    ? cycleName(funder.first_cycle)
    : `${funder.first_cycle - 1}–${String(funder.last_cycle).slice(2)}`;
  return `<details class="pf-fr"><summary>${funderTop(funder.name, funder.amount_cents)}` +
    `<span class="pf-sq"><span class="pf-sq-n">${plural(funder.gift_count, 'gift')}, ${escapeHtml(years)} ›</span></span></summary>` +
    `<div class="pf-fr-in">${giftLines(funder.gifts.map(careerGiftLine), funder.committee_id)}</div></details>`;
}

function careerFunderList(allCycles: ProfileAllCycles, shown: number): string {
  if (allCycles.funders.length === 0) {
    return '<p class="stamp grey">No receipts yet</p><p class="sm mut">No committee has a filed gift to this member in any race.</p>';
  }
  const cut = allCycles.funder_count > allCycles.funders.length && allCycles.funders.length <= shown
    ? `<p class="pf-lg">The ${allCycles.funders.length} biggest of ${allCycles.funder_count} committees that gave.</p>`
    : '';
  return allCycles.funders.slice(0, shown).map(careerFunderRow).join('') +
    '<p class="pf-lg">Lobbying and votes beside each funder are on This term.</p>' +
    allButton(allCycles.funders.length, shown) + cut;
}

function fundSection(screen: ProfileScreen, view: MoneyView, shown: number): string {
  const allCycles = screen.all_cycles ?? null;
  const list = view === 'all' && allCycles !== null ? careerFunderList(allCycles, shown) : funderList(screen, shown);
  return `<h2 class="pf-q" id="pf-funders" tabindex="-1">Who funds them?</h2>${moneySwitch(allCycles, view)}${fundingBars(screen, view)}${list}`;
}

// ---- Do pro-Israel PACs back them? ----

function figureCell(cents: number): string {
  return cents > 0 ? `<b class="pf-a">${escapeHtml(money(cents))}</b>` : `<b class="pf-z"><span aria-hidden="true">${DASH}</span><span class="sr-only">none</span></b>`;
}

// One row per PAC that calls itself pro-Israel, For and Against, never added together (Craig, Dec 17, 2026: "Show
// against too"). AIPAC's PAC always shows, even with nothing on either side.
function pacRow(pac: ProfilePacMoney): string {
  return `<span class="pf-pi-n">${link(pac.source_url, pac.name)}</span>${figureCell(pac.kept_cents + pac.helped_cents)}${figureCell(pac.against_cents ?? 0)}`;
}

function proIsraelSection(proIsrael: ProfileProIsrael | null): string {
  if (proIsrael === null || proIsrael.pacs.length === 0) return '';
  const note = info('pf-pi-i', 'A PAC is listed when its own words call it pro-Israel; tap a name to read them. Each PAC counts on its own. ' +
    'For: money the member kept, donors\' gifts it passed on included, plus outside spending for them or against their strongest rival. ' +
    'Against: outside spending against them, plus gifts to their strongest rival. AIPAC\'s own issue ads mostly never reach FEC filings, so Against can read low.');
  return '<h2 class="pf-q">Do pro-Israel PACs back them?</h2>' +
    '<div class="pf-pi"><span></span><span class="pf-pi-h">For</span><span class="pf-pi-h">Against</span>' +
    `${proIsrael.pacs.map(pacRow).join('')}</div>` +
    '<p class="pf-lg">For: gifts, and spending for them or against their rival. Against: spending against them, and gifts to their rival. ' +
    `${escapeHtml(proIsrael.years)}${note.button}</p>${note.panel}`;
}

// ---- Do they vote with their party? ----

interface CastVote {
  position: string;
  roll: CountedRollCall;
  against: boolean;
}

function tallyFor(roll: CountedRollCall, letter: string | undefined) {
  return letter === undefined ? undefined : (roll.by_party ?? []).find((side) => side.party === letter);
}

// Against their party: they voted yes or no, and most of their party voted the other way.
function againstParty(position: string, roll: CountedRollCall, letter: string | undefined): boolean {
  const tally = tallyFor(roll, letter);
  if (tally === undefined || tally.yea === tally.nay || (position !== 'yes' && position !== 'no')) return false;
  return (tally.yea > tally.nay ? 'yes' : 'no') !== position;
}

function rollLabel(roll: CountedRollCall): string {
  if (roll.swipe_kind === 'amendment') return `Amendment: ${roll.amendment_purpose ?? roll.title ?? roll.question}`;
  return roll.title ?? roll.document ?? roll.question;
}

const CHIPS: Record<string, string> = { yes: 'Yes', no: 'No', present: 'Present', not_voting: 'Missed' };

// The member's party on this roll call: the yes share in party color, the no side grey, a tick where the member stood.
function splitBar(position: string, roll: CountedRollCall, letter: string | undefined, partyCode: string | null): string {
  const tally = tallyFor(roll, letter);
  if (tally === undefined || tally.yea + tally.nay === 0) return '';
  const yes = (tally.yea / (tally.yea + tally.nay)) * 100;
  const mark = position === 'yes' ? yes / 2 : position === 'no' ? yes + (100 - yes) / 2 : null;
  const tick = mark === null ? '' : `<em style="left:${pct(mark)}"></em>`;
  const who = PARTY_PLURAL[letter ?? ''] ?? 'their party';
  return `<span class="pf-srow"><span class="pf-split" role="img" aria-label="${tally.yea} ${escapeHtml(who)} yes, ${tally.nay} no">` +
    `<span class="${partyClass(partyCode)}" style="width:${pct(yes)}"></span><span class="n"></span>${tick}</span>` +
    `<b class="pf-dn" aria-hidden="true">${tally.yea}–${tally.nay}</b></span>`;
}

function voteRow(cast: CastVote, letter: string | undefined, partyCode: string | null): string {
  const { position, roll } = cast;
  const chamber = roll.chamber === 'H' ? 'House' : 'Senate';
  const document = roll.document === null ? '' : `${roll.document} · `;
  const means = YES_MEANS[roll.swipe_kind];
  return `<details class="pf-vr"><summary><span class="pf-vr-top"><span>${escapeHtml(rollLabel(roll))}</span>` +
    `<b class="pf-vc ${escapeHtml(position)}">${escapeHtml(CHIPS[position] ?? position)}</b></span>` +
    `${splitBar(position, roll, letter, partyCode)}${means === undefined ? '' : `<span class="pf-lg">Yes = ${escapeHtml(means)}</span>`}</summary>` +
    `<div class="fid">${escapeHtml(POSITIONS[position] ?? position)} · ${escapeHtml(shortDate(roll.vote_date))} · ` +
    `${escapeHtml(document)}${escapeHtml(roll.question)} · ${link(roll.source_url, `${chamber} roll call ${roll.roll_number}`)}</div></details>`;
}

// Passage, amendments, conference reports and veto overrides, in this Congress and the last, newest first. Left out
// when either file is missing or the member has no counted vote.
function voteSection(screen: ProfileScreen, extras: ProfileExtras, shown: number, requested: VotesView | undefined): string {
  if (extras.votes === null || extras.rolls === null) return '';
  const rolls = new Map(extras.rolls.roll_calls.map((roll) => [roll.roll, roll]));
  const letter = PARTY_LETTER[screen.party ?? ''];
  const cast: CastVote[] = extras.votes.votes.flatMap((vote) => {
    const roll = rolls.get(vote.roll);
    return roll === undefined ? [] : [{ position: vote.position, roll, against: againstParty(vote.position, roll, letter) }];
  });
  if (cast.length === 0) return '';
  const hasTallies = cast.some(({ roll }) => tallyFor(roll, letter) !== undefined);
  const against = cast.filter((vote) => vote.against);
  const who = PARTY_PLURAL[letter ?? ''] ?? 'their party';
  const view: VotesView = !hasTallies || against.length === 0 ? 'all' : requested ?? 'against';
  const strip = hasTallies
    ? `<div class="pf-ticks" role="img" aria-label="${against.length} of ${cast.length} votes against most ${escapeHtml(who)}">` +
      `${[...cast].reverse().map((vote) => `<i${vote.against ? ' class="on"' : ''}></i>`).join('')}</div>` +
      `<p class="pf-lg" aria-hidden="true">${against.length} of ${cast.length} votes against most ${escapeHtml(who)}, oldest first</p>`
    : '';
  const tab = (value: VotesView, label: string): string =>
    `<button type="button" role="tab" data-votes="${value}" aria-selected="${view === value}">${label}</button>`;
  const pill = hasTallies && against.length > 0
    ? `<div class="pf-pill" role="tablist" aria-label="Votes shown">${tab('against', `Against party ${against.length}`)}${tab('all', `All ${cast.length}`)}</div>`
    : '';
  const list = view === 'against' ? against : cast;
  const more = list.length > shown ? `<button type="button" class="pf-t" id="votes-all">${list.length - shown} more ›</button>` : '';
  return '<h2 class="pf-q" id="pf-votes" tabindex="-1">Do they vote with their party?</h2>' + strip + pill +
    list.slice(0, shown).map((vote) => voteRow(vote, letter, screen.party)).join('') + more;
}

// ---- The compare view (slice 1): funder by funder, member beside challenger ----

function memberHead(screen: ProfileScreen): string {
  return `<div><p class="pf-name">${partyDot(screen.party)}${escapeHtml(screen.display_name ?? 'Name not filed')}</p>` +
    `<p class="xs mut">${escapeHtml(party(screen.party))} · ${escapeHtml(seat(screen))}${screen.is_incumbent ? ' · incumbent' : ''}</p></div>`;
}

function challengerHead(screen: ProfileScreen): string {
  const challenger = screen.challenger;
  if (challenger == null) return '';
  const others = screen.other_challengers > 0 ? ` · ${plural(screen.other_challengers, 'other has', 'others have')} filed` : '';
  return `<div><p class="pf-name">${partyDot(challenger.party)}${escapeHtml(challenger.display_name ?? 'Name not filed')}</p>` +
    `<p class="xs mut">${escapeHtml(party(challenger.party))} · challenger · raised ${escapeHtml(challenger.raised_cents === null ? DASH : money(challenger.raised_cents))}${escapeHtml(others)}</p></div>`;
}

function memberCell(funder: ProfileFunder): string {
  return `<div class="pf-cell"><div class="pf-money">${escapeHtml(money(funder.amount_cents))}</div>${donorBlocs(funder)}` +
    `<details class="pf-gifts"><summary class="xs mut">${plural(funder.gift_count, 'filed gift')}</summary>${giftLines(funder.gifts.map(giftLine), funder.committee_id)}</details>` +
    `${votes(funder)}</div>`;
}

function challengerCell(funder: ProfileFunder): string {
  const amount = funder.challenger_amount_cents === null ? DASH : money(funder.challenger_amount_cents);
  return `<div class="pf-cell"><div class="pf-money">${escapeHtml(amount)}</div><p class="xs mut">No votes yet.</p></div>`;
}

function compareRow(funder: ProfileFunder, place: number): string {
  const conduit = funder.donor_count === null ? '' : ' <span class="pf-tag">Conduit</span>';
  return `<section class="pf-fund"><p class="kick">Funder ${place}: ${escapeHtml(funder.name)}${conduit}</p>` +
    `<div class="pf-row">${memberCell(funder)}${challengerCell(funder)}</div></section>`;
}

function compareView(screen: ProfileScreen, shown: number): string {
  const rows = screen.funders.length === 0
    ? NO_RECEIPTS
    : screen.funders.slice(0, shown).map((funder, i) => compareRow(funder, i + 1)).join('') + allButton(screen.funders.length, shown);
  return '<p><button type="button" class="lnk" data-view="profile">‹ Back to profile</button></p>' +
    `<div class="pf-row pf-head">${memberHead(screen)}${challengerHead(screen)}</div>` +
    '<h2 class="pf-q" id="pf-funders" tabindex="-1">Who funds each of them?</h2>' +
    '<p class="pf-lg">Committees that gave, donors\' gifts they passed on included, refunds netted. A lobbying filing says a funder lobbied on a bill, not which side it took.</p>' +
    rows;
}

export function renderProfile(screen: ProfileScreen, options: Partial<ProfileOptions> = {}): string {
  const view = screen.challenger == null ? 'profile' : options.view ?? 'profile';
  const extras = options.extras ?? NO_EXTRAS;
  const funders = options.funders ?? FUNDERS_SHOWN;
  const retrieved = screen.lobbying_retrieved_on === null ? '' : `, retrieved ${shortDate(screen.lobbying_retrieved_on)}`;
  const moneyView = (screen.all_cycles ?? null) === null ? 'campaign' : options.money ?? 'campaign';
  const body = view === 'compare'
    ? [compareView(screen, funders)]
    : [
      card(screen),
      fundSection(screen, moneyView, funders),
      proIsraelSection(screen.pro_israel ?? null),
      voteSection(screen, extras, options.votes ?? VOTES_SHOWN, options.voteView),
    ];
  return [
    backLink(screen),
    ...body,
    `<p class="sm pf-foot"><a class="lnk" href="/receipts/app/member?id=${escapeHtml(screen.candidate_id)}">Every gift, people included ›</a></p>`,
    `<p class="pf-lg">Filed thru ${escapeHtml(shortDate(screen.filed_thru))} · Lobbying filings from lda.gov${escapeHtml(retrieved)}</p>`,
  ].join('');
}
