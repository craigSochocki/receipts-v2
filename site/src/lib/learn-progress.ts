// Learn progress (the design plan's section 7): quiet ticks in the browser, nothing else.
// localStorage key receipts.learn.v1 holds { done: ["floor/01", "floor/07h"], updated: "<ISO date>" }.
// Nothing leaves the device, there are no analytics on answers, and if storage is unavailable
// everything still works, just with no ticks. The state logic is pure; the browser wrapper is thin.

export const LEARN_PROGRESS_KEY = 'receipts.learn.v1';

export interface LearnProgress {
  done: string[];
  updated: string;
}

export function emptyProgress(): LearnProgress {
  return { done: [], updated: '' };
}

export function parseProgress(raw: string | null): LearnProgress {
  if (raw === null) return emptyProgress();
  try {
    const parsed = JSON.parse(raw) as Partial<LearnProgress>;
    if (!Array.isArray(parsed.done) || !parsed.done.every((id) => typeof id === 'string')) return emptyProgress();
    return { done: [...new Set(parsed.done)], updated: typeof parsed.updated === 'string' ? parsed.updated : '' };
  } catch {
    return emptyProgress();
  }
}

export function markDone(progress: LearnProgress, levelId: string, now: Date = new Date()): LearnProgress {
  if (progress.done.includes(levelId)) return progress;
  return { done: [...progress.done, levelId], updated: now.toISOString() };
}

export function readProgress(storage: Pick<Storage, 'getItem'> | null): LearnProgress {
  if (storage === null) return emptyProgress();
  try {
    return parseProgress(storage.getItem(LEARN_PROGRESS_KEY));
  } catch {
    return emptyProgress();
  }
}

export function recordDone(levelId: string, storage: Pick<Storage, 'getItem' | 'setItem'> | null): LearnProgress {
  const next = markDone(readProgress(storage), levelId);
  if (storage !== null) {
    try {
      storage.setItem(LEARN_PROGRESS_KEY, JSON.stringify(next));
    } catch {
      // Storage full or blocked: the tick is lost, the page keeps working.
    }
  }
  return next;
}

export function browserStorage(): Storage | null {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

// The first level in order that has no tick yet — the one the track list bolds. Null when all are done.
export function nextUnread(done: string[], order: string[]): string | null {
  return order.find((id) => !done.includes(id)) ?? null;
}

// "3 of 8" once a visitor has started a track; null before the first tick (the hub shows nothing then).
export function progressLine(done: string[], order: string[]): string | null {
  const count = order.filter((id) => done.includes(id)).length;
  return count === 0 ? null : `${count} of ${order.length}`;
}
