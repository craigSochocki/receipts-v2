// The ask box on the explore screen (live-layer plan, Tasks 11 and 12; Craig picked the app's explore
// screen, above the tabs). A visitor's question goes to /api/ask, which has the AI write one read-only
// query; the answer is the records that query returns, never AI prose (choice 9). Seats whose
// candidate_id is in the records light up in the chamber. Sample questions come from
// ask-samples.json, precomputed nightly, so they cost no AI and still work when the box is busy.
// A shared answer opens from ?ask=<hash> with what moved since (ARCHITECTURE.md, Versioning).

import '../styles/ask.css';
import { loadScreen } from './data';
import { money, number } from './format';
import { escapeHtml } from './member-receipt';
import type { AskSample, AskSamplesScreen } from './screens.generated';

const DASH = '—';
export const MAX_QUESTION = 300; // the API's limit (functions/api/ask.ts)
export const ROW_PAGE = 25;

export type Cell = string | number | null;
export type Row = Record<string, Cell>;

export type Answer =
  | { snapshot_id: string; query: string; columns: string[]; rows: Row[]; truncated: boolean }
  | { unanswerable: true; snapshot_id: string; reason: string; query?: string }
  | { busy: true }
  | { error: string };

export interface Records {
  question: string;
  query: string;
  snapshot_id: string;
  columns: string[];
  rows: Row[];
  truncated: boolean;
}

export interface Changes {
  changed: { row: Row; column: string; was: number; now: number }[];
  added: number;
  removed: number;
}

export type Reopened =
  | { shared: Records & { shared_at: string }; recheck: 'same snapshot' }
  | { shared: Records & { shared_at: string }; recheck: 'rerun'; today: { snapshot_id: string; rows: Row[] }; changes: Changes }
  | { shared: Records & { shared_at: string }; recheck: 'cannot'; reason: string };

export type Shares = { hash: string } | { stale: true; snapshot_id: string } | { error: string } | { busy: true };

// "individual_itemized_cents" reads "Individual itemized"; the cents suffix shows as dollars instead.
export function columnLabel(column: string): string {
  const words = column.replace(/_cents$/, '').replace(/_/g, ' ').trim();
  return words.charAt(0).toUpperCase() + words.slice(1);
}

export function cellText(column: string, value: Cell): string {
  if (value === null || value === '') return DASH;
  if (typeof value === 'number') return column.endsWith('_cents') ? money(value) : number(value);
  if (column === 'candidate_id') {
    return `<a href="/receipts/app/member?id=${encodeURIComponent(value)}">${escapeHtml(value)}</a>`;
  }
  return escapeHtml(value);
}

// The candidate IDs in the records: the seats the chamber lights up.
export function litCandidates(columns: string[], rows: Row[]): Set<string> {
  const ids = new Set<string>();
  if (!columns.includes('candidate_id')) return ids;
  for (const row of rows) {
    const id = row.candidate_id;
    if (typeof id === 'string' && id !== '') ids.add(id);
  }
  return ids;
}

// "2026-12-07.5" is the fifth run of December 7, 2026.
export function snapshotDate(snapshot: string): string {
  const day = snapshot.slice(0, 10);
  const [year, month, date] = day.split('-').map(Number);
  if (!year || !month || !date) return snapshot;
  return new Date(Date.UTC(year, month - 1, date)).toLocaleDateString('en-US', {
    month: 'long', day: 'numeric', year: 'numeric', timeZone: 'UTC',
  });
}

function table(columns: string[], rows: Row[]): string {
  const head = columns.map((column) => `<th scope="col">${escapeHtml(columnLabel(column))}</th>`).join('');
  const body = rows
    .map((row) => `<tr>${columns.map((column) => `<td>${cellText(column, row[column] ?? null)}</td>`).join('')}</tr>`)
    .join('');
  return `<div class="table-scroll"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
}

function howFound(query: string, snapshot: string): string {
  return `<details class="ask-how"><summary class="sm">How this was found</summary>` +
    `<p class="xs mut">The AI wrote this query. The records above are exactly what it returns from the ` +
    `records of ${escapeHtml(snapshotDate(snapshot))}.</p><pre class="xs"><code>${escapeHtml(query)}</code></pre></details>`;
}

export function countWords(rows: number, truncated: boolean, lit: number): string {
  const records = rows === 1 ? '1 record' : `${number(rows)} records`;
  const first = truncated ? `The first ${records}.` : `${records.charAt(0).toUpperCase()}${records.slice(1)}.`;
  if (lit === 0) return first;
  return `${first} ${lit === 1 ? '1 seat is' : `${number(lit)} seats are`} lit in the chamber.`;
}

export function renderRecords(records: Records, shown: number, lit: number, sharable = true): string {
  if (records.rows.length === 0) {
    return `<p class="sm">No records match that.</p>${howFound(records.query, records.snapshot_id)}`;
  }
  const more = records.rows.length > shown
    ? `<button type="button" class="lnk" id="ask-more">Show ${number(Math.min(ROW_PAGE, records.rows.length - shown))} more</button>`
    : '';
  const share = sharable ? `<button type="button" class="lnk" id="ask-share">Share this answer</button>` : '';
  return `<p class="sm" aria-live="polite">${countWords(records.rows.length, records.truncated, lit)}</p>` +
    table(records.columns, records.rows.slice(0, shown)) +
    `<div class="row-sp sm">${more}${share}</div>` +
    howFound(records.query, records.snapshot_id);
}

export function renderSamples(samples: AskSample[], lead: string): string {
  if (samples.length === 0) return '';
  const chips = samples
    .map((sample, i) => `<button type="button" class="chip" data-sample="${i}">${escapeHtml(sample.question)}</button>`)
    .join('');
  return `<p class="xs mut">${escapeHtml(lead)}</p><div class="chips">${chips}</div>`;
}

export function renderUnanswerable(reason: string, samples: AskSample[]): string {
  return `<p class="sm">The records can't answer that. ${escapeHtml(reason)}</p>` +
    renderSamples(samples, 'These ones they can:');
}

export function renderBusy(samples: AskSample[]): string {
  return `<p class="sm">The ask box is busy right now. Try again in a while, or pick one of these, which are ready:</p>` +
    renderSamples(samples, 'Ready now:');
}

function changeLine(change: Changes['changed'][number]): string {
  const name = Object.entries(change.row)
    .filter(([, value]) => typeof value === 'string')
    .map(([, value]) => value as string)
    .slice(0, 2)
    .join(', ');
  const show = (value: number) => cellText(change.column, value);
  return `<li>${escapeHtml(name || 'A record')}: ${escapeHtml(columnLabel(change.column))} was ${show(change.was)}, now ${show(change.now)}</li>`;
}

// A shared answer as it was frozen, then what today's records say about it.
export function renderReopened(reopened: Reopened, shown: number, lit: number): string {
  const { shared } = reopened;
  const frozen = `<p class="sm"><b>${escapeHtml(shared.question)}</b></p>` +
    `<p class="xs mut">Shared ${escapeHtml(snapshotDate(shared.shared_at))}, from the records of ` +
    `${escapeHtml(snapshotDate(shared.snapshot_id))}.</p>` +
    renderRecords(shared, shown, lit, false);
  if (reopened.recheck === 'same snapshot') return `${frozen}<p class="xs mut">These are still today's records.</p>`;
  if (reopened.recheck === 'cannot') {
    return `${frozen}<p class="xs mut">Can't recheck this against today's records: ${escapeHtml(reopened.reason)}</p>`;
  }
  const { changed, added, removed } = reopened.changes;
  const date = escapeHtml(snapshotDate(reopened.today.snapshot_id));
  if (changed.length === 0 && added === 0 && removed === 0) {
    return `${frozen}<p class="xs mut">Rerun on the records of ${date}: nothing changed.</p>`;
  }
  const counts = [
    added > 0 ? `${number(added)} new ${added === 1 ? 'record' : 'records'}` : '',
    removed > 0 ? `${number(removed)} ${removed === 1 ? 'record' : 'records'} gone` : '',
  ].filter(Boolean).join(', ');
  return `${frozen}<div class="ask-changed"><p class="sm"><b>Changed since it was shared</b> (records of ${date})</p>` +
    (changed.length > 0 ? `<ul class="sm">${changed.map(changeLine).join('')}</ul>` : '') +
    (counts ? `<p class="sm">${counts}.</p>` : '') + '</div>';
}

export function renderForm(): string {
  return `<form id="ask-form" class="ask-form" role="search">` +
    `<label for="ask-question" class="sm"><b>Ask the records</b></label>` +
    `<div class="row-sp"><input id="ask-question" name="question" type="text" maxlength="${MAX_QUESTION}" ` +
    `autocomplete="off" placeholder="Which members kept the most AIPAC money?" />` +
    `<button type="submit" class="chip" id="ask-go">Ask</button></div>` +
    `<p class="xs mut">Answers are records from the filings, found by a query an AI writes. You can see the query under each answer. Questions the records can't answer are kept for 30 days, with no IP address, to show what's missing.</p>` +
    `</form><div id="ask-samples"></div><div id="ask-answer"></div>`;
}

export interface AskBoxOptions {
  snapshot: string; // the published snapshot the page loaded, for ask-samples.json
  light: (ids: Set<string> | null) => void; // lights these candidates' seats; null clears
  fetcher?: typeof fetch;
  location?: Pick<Location, 'search' | 'origin' | 'pathname'>;
}

// Puts the ask box in root and wires it. The page keeps the chamber; the box only calls light().
export function mountAskBox(root: HTMLElement, options: AskBoxOptions): void {
  const fetcher = options.fetcher ?? fetch.bind(globalThis);
  const where = options.location ?? window.location;
  root.innerHTML = renderForm();
  const form = root.querySelector('#ask-form') as HTMLFormElement;
  const input = root.querySelector('#ask-question') as HTMLInputElement;
  const go = root.querySelector('#ask-go') as HTMLButtonElement;
  const sampleSlot = root.querySelector('#ask-samples') as HTMLElement;
  const out = root.querySelector('#ask-answer') as HTMLElement;

  let samples: AskSample[] = [];
  let current: Records | null = null;
  let reopened: Reopened | null = null;
  let shown = ROW_PAGE;

  function showRecords(records: Records, sharable: boolean): void {
    current = records;
    reopened = null;
    shown = ROW_PAGE;
    const ids = litCandidates(records.columns, records.rows);
    options.light(ids.size > 0 ? ids : null);
    out.innerHTML = renderRecords(records, shown, ids.size, sharable);
  }

  function showSample(sample: AskSample): void {
    input.value = sample.question;
    showRecords({ ...sample, snapshot_id: options.snapshot, truncated: false }, true);
  }

  async function ask(question: string): Promise<void> {
    go.disabled = true;
    out.innerHTML = '<p class="sm mut" aria-live="polite">Looking through the records…</p>';
    try {
      const response = await fetcher('/api/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question }),
      });
      const answer = (await response.json()) as Answer;
      if ('rows' in answer) showRecords({ question, ...answer }, true);
      else {
        current = null;
        options.light(null);
        if ('unanswerable' in answer) out.innerHTML = renderUnanswerable(answer.reason, samples);
        else if ('busy' in answer) out.innerHTML = renderBusy(samples);
        else out.innerHTML = `<p class="sm">${escapeHtml(answer.error)}</p>`;
      }
    } catch {
      current = null;
      options.light(null);
      out.innerHTML = renderBusy(samples);
    } finally {
      go.disabled = false;
    }
  }

  async function shareCurrent(button: HTMLButtonElement): Promise<void> {
    if (current === null) return;
    button.disabled = true;
    const { question, query, snapshot_id } = current;
    let result: Shares;
    try {
      const response = await fetcher('/api/share', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question, query, snapshot_id }),
      });
      result = (await response.json()) as Shares;
    } catch {
      result = { busy: true };
    }
    button.disabled = false;
    const note = document.createElement('p');
    note.className = 'xs';
    if ('hash' in result) {
      const link = `${where.origin}${where.pathname}?ask=${result.hash}`;
      note.innerHTML = `Saved. This link keeps the answer as it is today: <a href="${escapeHtml(link)}">${escapeHtml(link)}</a>`;
      navigator.clipboard?.writeText(link).catch(() => undefined);
    } else if ('stale' in result) {
      note.textContent = 'The records were updated since this answer. Ask again to share the newest records.';
    } else if ('busy' in result) {
      note.textContent = 'Sharing is busy right now. Try again in a while.';
    } else {
      note.textContent = result.error;
    }
    button.insertAdjacentElement('afterend', note);
  }

  async function openShared(hash: string): Promise<void> {
    out.innerHTML = '<p class="sm mut">Opening the shared answer…</p>';
    try {
      const response = await fetcher(`/api/shared/${hash}`);
      if (!response.ok) throw new Error(String(response.status));
      reopened = (await response.json()) as Reopened;
      current = null;
      shown = ROW_PAGE;
      const ids = litCandidates(reopened.shared.columns, reopened.shared.rows);
      options.light(ids.size > 0 ? ids : null);
      out.innerHTML = renderReopened(reopened, shown, ids.size);
    } catch {
      out.innerHTML = '<p class="sm">That shared answer did not open. The link may be wrong.</p>';
    }
  }

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    const question = input.value.trim();
    if (question === '') return;
    void ask(question);
  });

  root.addEventListener('click', (event) => {
    const target = event.target as HTMLElement;
    const chip = target.closest<HTMLButtonElement>('[data-sample]');
    if (chip !== null) {
      const sample = samples[Number(chip.dataset.sample)];
      if (sample) showSample(sample);
      return;
    }
    if (target.id === 'ask-more') {
      shown += ROW_PAGE;
      if (reopened !== null) {
        out.innerHTML = renderReopened(reopened, shown, litCandidates(reopened.shared.columns, reopened.shared.rows).size);
      } else if (current !== null) {
        out.innerHTML = renderRecords(current, shown, litCandidates(current.columns, current.rows).size);
      }
    } else if (target.id === 'ask-share') {
      void shareCurrent(target as HTMLButtonElement);
    }
  });

  loadScreen<AskSamplesScreen>('ask-samples.json', options.snapshot, fetcher)
    .then(({ screen }) => {
      samples = screen.samples;
      sampleSlot.innerHTML = renderSamples(samples, 'Or try one of these:');
    })
    .catch(() => undefined); // no samples published yet: the box works without them

  const hash = new URLSearchParams(where.search).get('ask');
  if (hash !== null && /^[0-9a-f]{64}$/.test(hash)) void openShared(hash);
}
