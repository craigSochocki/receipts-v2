// The votes section of the member profile (app-profile.ts): do they vote with their
// party? Extracted from app-profile.ts (hygiene finding D1) with its rendering unchanged.

import { escapeHtml, shortDate } from './member-receipt';
import type { ProfileExtras, VotesView } from './app-profile';
import type { CountedRollCall, ProfileScreen } from './screens.generated';

const POSITIONS: Record<string, string> = { yes: 'Voted yes', no: 'Voted no', present: 'Voted present', not_voting: 'Did not vote' };
const PARTY_PLURAL: Record<string, string> = { D: 'Democrats', R: 'Republicans', I: 'independents' };
const PARTY_LETTER: Record<string, string> = { DEM: 'D', REP: 'R', IND: 'I' };
const YES_MEANS: Record<string, string> = {
  passage: 'pass the bill',
  amendment: 'add the amendment',
  concur: 'accept the other chamber\'s version',
  conference_report: 'accept the final version',
  veto_override: 'override the veto',
};

function partyClass(code: string | null): string {
  return code === 'DEM' ? 'pc-d' : code === 'REP' ? 'pc-r' : 'pc-i';
}

function pct(value: number): string {
  return `${value.toFixed(1)}%`;
}

// Only https links leave the page; anything else shows as text.
function link(url: string | null, label: string): string {
  return url !== null && url.startsWith('https://')
    ? `<a href="${escapeHtml(url)}" rel="noopener">${escapeHtml(label)}</a>`
    : escapeHtml(label);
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
export function voteSection(screen: ProfileScreen, extras: ProfileExtras, shown: number, requested: VotesView | undefined): string {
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
