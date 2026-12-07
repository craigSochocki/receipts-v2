// Load screen files from /data, pin a snapshot in share links, and name the figures that moved.

import type { Figure } from './screens.generated';

const SNAPSHOT_ID = /^\d{4}-\d{2}-\d{2}(\.\d+)?$/;

export interface Change {
  key: string;
  label: string;
  was: number | null;
  now: number | null;
}

export function pinnedSnapshot(url: URL): string | null {
  const snapshot = url.searchParams.get('snapshot');
  return snapshot !== null && SNAPSHOT_ID.test(snapshot) ? snapshot : null;
}

export async function latestSnapshot(fetcher: typeof fetch = fetch): Promise<string> {
  const response = await fetcher('/data/latest');
  if (!response.ok) throw new Error(`/data/latest: ${response.status}`);
  const { snapshot } = (await response.json()) as { snapshot: string };
  return snapshot;
}

export async function loadScreen<T>(
  path: string,
  snapshot?: string,
  fetcher: typeof fetch = fetch,
): Promise<{ snapshot: string; screen: T }> {
  const id = snapshot ?? (await latestSnapshot(fetcher));
  const response = await fetcher(`/data/${id}/${path}`);
  if (!response.ok) throw new Error(`${path} in snapshot ${id}: ${response.status}`);
  return { snapshot: id, screen: (await response.json()) as T };
}

// Every figure whose value differs, or that appears in only one list. Order doesn't count.
export function figuresChangedSince(pinned: Figure[], latest: Figure[]): Change[] {
  const now = new Map(latest.map((figure) => [figure.key, figure]));
  const changes: Change[] = [];
  for (const figure of pinned) {
    const current = now.get(figure.key);
    if (current === undefined) {
      changes.push({ key: figure.key, label: figure.label, was: figure.value, now: null });
    } else if (current.value !== figure.value) {
      changes.push({ key: figure.key, label: current.label, was: figure.value, now: current.value });
    }
  }
  const before = new Set(pinned.map((figure) => figure.key));
  for (const figure of latest) {
    if (!before.has(figure.key)) changes.push({ key: figure.key, label: figure.label, was: null, now: figure.value });
  }
  return changes;
}

export function shareUrl(path: string, snapshot: string): string {
  const url = new URL(path, 'https://receipts.invalid');
  url.searchParams.set('snapshot', snapshot);
  return `${url.pathname}${url.search}`;
}
