// The evidence behind one result reason (SPEC.md, Door 2, "Each reason"): the bill, what the visitor chose, how the
// member voted on each counted roll call with its source, and who lobbied on the bill with a link to each filing.
// A filing shows who lobbied, not which side they took. Pure builders.

import { RATING_LABELS, type Rating } from './app-swipe';
import { escapeHtml, shortDate } from './member-receipt';
import type { CountedRollCall, MemberVotesScreen, RollCallsScreen, SwipeCard } from './screens.generated';

const POSITIONS: Record<string, string> = { yes: 'Voted yes', no: 'Voted no', present: 'Voted present', not_voting: 'Did not vote' };
const SHOWN_FILINGS = 5;

export function evidenceLink(card: SwipeCard, candidateId: string): string {
  return `/receipts/app/evidence?card=${encodeURIComponent(card.card_key)}&member=${encodeURIComponent(candidateId)}`;
}

function httpsLink(url: string, label: string): string {
  return url.startsWith('https://') ? `<a class="lnk" href="${escapeHtml(url)}" rel="noopener">${escapeHtml(label)}</a>` : escapeHtml(label);
}

function title(card: SwipeCard): string {
  return card.card_kind === 'amendment' ? `Amendment to ${card.short_title ?? card.title}` : card.short_title ?? card.title;
}

function chamberName(chamber: string): string {
  return chamber === 'H' ? 'House' : 'Senate';
}

function rollRow(card: SwipeCard, roll: CountedRollCall | undefined, memberVotes: MemberVotesScreen, memberChamber: string, rollKey: string): string {
  const swipeRoll = card.rolls.find((item) => item.roll === rollKey);
  const chamber = chamberName(swipeRoll?.chamber ?? roll?.chamber ?? '');
  const position = memberVotes.votes.find((line) => line.roll === rollKey)?.position;
  const theirs = swipeRoll?.chamber !== memberChamber
    ? `Not their chamber: the ${chamber} voted on it.`
    : position === undefined ? 'No vote from them on file.' : POSITIONS[position] ?? position;
  const tally = swipeRoll === undefined ? '' : `${swipeRoll.yea}–${swipeRoll.nay} · `;
  const source = roll === undefined ? '' : ` · ${httpsLink(roll.source_url, `${chamberName(roll.chamber)} roll call ${roll.roll_number}`)}`;
  const when = roll === undefined ? '' : `${escapeHtml(shortDate(roll.vote_date))} · `;
  return `<div class="lr"><div class="ln"><span>${escapeHtml(chamber)}: ${escapeHtml(roll?.question ?? swipeRoll?.kind ?? '')}</span>` +
    `<span>${escapeHtml(theirs)}</span></div><div class="xs mut">${when}${tally}${source.replace(/^ · /, '')}</div></div>`;
}

function funders(card: SwipeCard, retrievedOn: string | null): string {
  if (card.funders.length === 0) return '';
  const rows = card.funders.map((funder) => {
    const links = funder.filings.slice(0, SHOWN_FILINGS).map((url, i) => httpsLink(url, `Filing ${i + 1}`)).join(' · ');
    const more = funder.filings.length > SHOWN_FILINGS ? ` · and ${funder.filings.length - SHOWN_FILINGS} more` : '';
    return `<div class="lr"><div class="ln"><span>${escapeHtml(funder.client_name)}</span>` +
      `<span>${funder.filing_count} ${funder.filing_count === 1 ? 'filing' : 'filings'}</span></div><div class="xs mut">${links}${more}</div></div>`;
  }).join('');
  const fetched = retrievedOn === null ? '' : ` Filings fetched ${escapeHtml(shortDate(retrievedOn))}.`;
  return `<p class="kick">Who lobbied on it</p>${rows}` +
    `<p class="xs mut">A filing shows who lobbied and what bill it names, not which side they took.${fetched}</p>`;
}

export interface Evidence {
  card: SwipeCard;
  memberName: string;
  memberChamber: string;
  rating: Rating | null;
  votes: MemberVotesScreen;
  rolls: RollCallsScreen;
  retrievedOn: string | null;
}

export function renderEvidence(input: Evidence): string {
  const { card } = input;
  const byKey = new Map(input.rolls.roll_calls.map((roll) => [roll.roll, roll]));
  const rows = card.rolls.map((roll) => rollRow(card, byKey.get(roll.roll), input.votes, input.memberChamber, roll.roll)).join('');
  const chose = input.rating === null ? '' : `<p class="sm">You chose: ${RATING_LABELS[input.rating]}.</p>`;
  const what = card.card_kind === 'amendment' && card.amendment_purpose !== null
    ? escapeHtml(card.amendment_purpose)
    : card.summary_first_sentence === null ? '' : `${escapeHtml(card.summary_first_sentence)} <span class="xs mut">Summary by the Congressional Research Service.</span>`;
  return `<div class="kick">The evidence · ${escapeHtml(input.memberName)}</div><h2>${escapeHtml(title(card))}</h2>` +
    `${what === '' ? '' : `<p>${what}</p>`}${chose}<p class="kick">The votes</p>${rows}${funders(card, input.retrievedOn)}` +
    `<p class="sm">${httpsLink(card.congressgov_url, 'Read the bill on Congress.gov ›')}</p>`;
}
