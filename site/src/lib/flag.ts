// The card button's path for flagging a plain-English rendering
// (design: receipts-cycle1-review-queue-design-v2.md). The site key comes from
// the flag endpoint itself, which answers 503 while Turnstile is unconfigured —
// the page then hides every flag button, so flagging is never offered
// unverified. On tap, Turnstile runs invisibly, the token is fetched, and the
// flag is one POST of {bill_key, source_hash, turnstile_token}: no text, ever.
// Success is local state only — the button becomes the thanks line.

export interface FlagTarget {
  bill_key: string;
  source_hash: string;
}

type FetchFn = (url: string, init?: RequestInit) => Promise<Response>;

export async function fetchFlagSiteKey(fetchFn: FetchFn = fetch): Promise<string | null> {
  try {
    const response = await fetchFn('/api/explainers/flag');
    if (!response.ok) return null;
    const data = (await response.json()) as { site_key?: unknown };
    return typeof data.site_key === 'string' && data.site_key !== '' ? data.site_key : null;
  } catch {
    return null;
  }
}

export async function postFlag(target: FlagTarget, token: string, fetchFn: FetchFn = fetch): Promise<boolean> {
  try {
    const response = await fetchFn('/api/explainers/flag', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ bill_key: target.bill_key, source_hash: target.source_hash, turnstile_token: token }),
    });
    return response.status === 202;
  } catch {
    return false;
  }
}

interface TurnstileLike {
  render(container: HTMLElement, options: Record<string, unknown>): string;
  execute(widget: string): void;
  remove?(widget: string): void;
}

declare global {
  interface Window {
    turnstile?: TurnstileLike;
  }
}

let turnstileLoading: Promise<TurnstileLike | null> | null = null;

function loadTurnstile(): Promise<TurnstileLike | null> {
  if (window.turnstile) return Promise.resolve(window.turnstile);
  turnstileLoading ??= new Promise((resolve) => {
    const script = document.createElement('script');
    script.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
    script.async = true;
    script.onload = () => resolve(window.turnstile ?? null);
    script.onerror = () => resolve(null);
    document.head.append(script);
  });
  return turnstileLoading;
}

// One invisible widget per tap, removed once it settles; a token or nothing within 15 seconds.
function turnstileToken(turnstile: TurnstileLike, siteKey: string, anchor: HTMLElement): Promise<string | null> {
  return new Promise((resolve) => {
    const holder = document.createElement('div');
    holder.hidden = true;
    anchor.after(holder);
    let widget = '';
    const settle = (token: string | null) => {
      window.clearTimeout(timer);
      if (widget && turnstile.remove) turnstile.remove(widget);
      holder.remove();
      resolve(token);
    };
    const timer = window.setTimeout(() => settle(null), 15_000);
    try {
      widget = turnstile.render(holder, {
        sitekey: siteKey,
        size: 'invisible',
        execution: 'execute',
        callback: (token: string) => settle(token),
        'error-callback': () => settle(null),
        'expired-callback': () => settle(null),
      });
      turnstile.execute(widget);
    } catch {
      settle(null);
    }
  });
}

export async function flagRendering(button: HTMLButtonElement, siteKey: string): Promise<void> {
  const bill_key = button.dataset.bill;
  const source_hash = button.dataset.hash;
  if (!bill_key || !source_hash || button.disabled) return;
  button.disabled = true;
  let done = false;
  try {
    const turnstile = await loadTurnstile();
    if (turnstile === null) return;
    const token = await turnstileToken(turnstile, siteKey, button);
    if (token === null) return;
    if (await postFlag({ bill_key, source_hash }, token)) {
      button.textContent = 'Thanks — flagged for review';
      done = true;
    }
  } finally {
    button.disabled = done;
  }
}
