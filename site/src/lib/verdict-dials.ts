// The "Make it yours" panel (VERDICT.md, "The dials"): the money dial and five issue dials, all importance weights. The
// settings stay in this browser. The stops and defaults come from the generated verdict spec.

import { escapeHtml } from './member-receipt';
import { moneyWeight, type Issue, type IssueDials, type MoneyStop } from './verdict-score';
import spec from './verdict-spec.generated.json';

export const DIALS_KEY = 'receipts.dials.v1';

export interface Dials {
  money: MoneyStop;
  issues: IssueDials;
}

export const MONEY_LABELS: Record<MoneyStop, string> = {
  not_at_all: 'Not at all', a_little: 'A little', a_lot: 'A lot', decisive: "It's decisive",
};

export const ISSUE_LABELS: Record<Issue, string> = {
  health: 'Health', guns: 'Guns', immigration: 'Immigration', economy: 'Taxes & the economy', democracy: 'Democracy & government',
};

const ISSUES = Object.keys(ISSUE_LABELS) as Issue[];
const STOPS = Object.keys(MONEY_LABELS) as MoneyStop[];
const issueInput = spec.inputs.find((input) => input.name === 'issues') as { default: number; stops: { range: number[] } };
const [LOWEST, HIGHEST] = issueInput.stops.range;

export function defaultDials(): Dials {
  const money = spec.inputs.find((input) => input.name === 'money')?.default as MoneyStop;
  return { money, issues: Object.fromEntries(ISSUES.map((issue) => [issue, issueInput.default])) as IssueDials };
}

export function asIssue(value: string | null | undefined): Issue | null {
  return ISSUES.find((issue) => issue === value) ?? null;
}

// What was stored, with the house default wherever it does not read as a dial setting.
export function readDials(text: string | null): Dials {
  const dials = defaultDials();
  let saved: { money?: unknown; issues?: Record<string, unknown> } | null = null;
  try {
    saved = text === null ? null : JSON.parse(text);
  } catch {
    return dials;
  }
  if (typeof saved !== 'object' || saved === null) return dials;
  const money = STOPS.find((stop) => stop === saved.money);
  if (money !== undefined) dials.money = money;
  for (const issue of ISSUES) {
    const value = saved.issues?.[issue];
    if (typeof value === 'number' && Number.isInteger(value) && value >= LOWEST && value <= HIGHEST) dials.issues[issue] = value;
  }
  return dials;
}

// rated: how many of the visitor's rated bills each issue dial covers. A dial that covers none cannot move the score.
export function renderDials(dials: Dials, rated: Record<Issue, number>): string {
  const stops = STOPS.map((stop) =>
    `<label class="stop"><input type="radio" name="money-dial" value="${stop}"${stop === dials.money ? ' checked' : ''}>` +
    `<span>${escapeHtml(MONEY_LABELS[stop])}<br><b>${Math.round(moneyWeight(stop) * 100)}%</b></span></label>`).join('');
  const issues = ISSUES.map((issue) =>
    `<label class="dial" for="dial-${issue}"><span>${escapeHtml(ISSUE_LABELS[issue])} <span class="xs mut">${rated[issue]} rated</span></span>` +
    `<output id="dial-${issue}-out" for="dial-${issue}">${dials.issues[issue]}</output></label>` +
    `<input type="range" id="dial-${issue}" data-issue="${issue}" min="${LOWEST}" max="${HIGHEST}" step="1" value="${dials.issues[issue]}">`).join('');
  return '<details class="record" id="dials"><summary>Make it yours</summary>' +
    '<fieldset class="dials"><legend>How much should their money count?</legend>' +
    `<div class="stops">${stops}</div></fieldset>` +
    '<fieldset class="dials"><legend>Which issues matter most to you?</legend>' +
    `<p class="xs mut">${LOWEST} counts a bill like any other. ${HIGHEST} makes it count ${1 + HIGHEST} times as much.</p>${issues}</fieldset>` +
    '<p class="sm"><button type="button" class="lnk" id="dials-reset">Use the house settings</button></p>' +
    '<p class="xs mut">Your settings stay in this browser. The house settings are our choice, not a neutral one: ' +
    '<a class="lnk" href="/receipts/app/method#verdict-score">how the score works ›</a></p></details>';
}
