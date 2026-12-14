// One small store shared by the /learn page's script and its React islands. Astro bundles every island
// and the page script against the same module, so this file is one instance per page: the picture
// island, the toys and the scroll script all read and write the same state.
//
// What is saved on the device (localStorage, nothing leaves it): which play steps were passed, the
// furthest step a "Jump to" link opened, each toy's own answers, and the step the reader stopped at.

export const COURSE_KEY = 'receipts.learn-course.v1';
export const LAST_KEY = 'receipts.learn-course.last';

export interface CourseState {
  active: number;
  passed: number[];
  jumpedTo: number | null;
  toys: Record<string, unknown>;
}

type Listener = (state: CourseState) => void;

export function emptyState(first: number): CourseState {
  return { active: first, passed: [], jumpedTo: null, toys: {} };
}

// The last step a reader can see: everything up to and including the first play step not yet passed,
// or further if a jump link opened more. Steps after it stay hidden until the play step is won.
export function openUntil(order: number[], gates: Set<number>, state: CourseState): number {
  const firstLocked = order.find((n) => gates.has(n) && !state.passed.includes(n));
  const gateIndex = firstLocked === undefined ? order.length - 1 : order.indexOf(firstLocked);
  const jumpIndex = state.jumpedTo === null ? -1 : order.indexOf(state.jumpedTo);
  return order[Math.max(gateIndex, jumpIndex)];
}

export function parseSaved(raw: string | null, first: number): CourseState {
  const state = emptyState(first);
  if (raw === null) return state;
  try {
    const saved = JSON.parse(raw) as Partial<CourseState>;
    if (Array.isArray(saved.passed)) state.passed = saved.passed.filter((n) => typeof n === 'number');
    if (typeof saved.jumpedTo === 'number') state.jumpedTo = saved.jumpedTo;
    if (saved.toys && typeof saved.toys === 'object') state.toys = saved.toys as Record<string, unknown>;
  } catch {
    // A broken save starts the course over; nothing else depends on it.
  }
  return state;
}

function storage(): Storage | null {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

let state: CourseState = emptyState(0);
const listeners = new Set<Listener>();

export function getState(): CourseState {
  return state;
}

export function subscribe(listener: Listener): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function commit(next: CourseState): void {
  state = next;
  try {
    const { passed, jumpedTo, toys } = state;
    storage()?.setItem(COURSE_KEY, JSON.stringify({ passed, jumpedTo, toys }));
  } catch {
    // Storage full or blocked: the page keeps working, the answers are just not kept.
  }
  listeners.forEach((listener) => listener(state));
}

export function load(first: number): void {
  let raw: string | null = null;
  try {
    raw = storage()?.getItem(COURSE_KEY) ?? null;
  } catch {
    raw = null;
  }
  state = parseSaved(raw, first);
  // The picture island can hydrate before this runs; tell it what was loaded.
  listeners.forEach((listener) => listener(state));
}

export function setActive(n: number): void {
  if (state.active === n) return;
  try {
    storage()?.setItem(LAST_KEY, String(n));
  } catch {
    // Same as above: no "where I stopped" link this time.
  }
  commit({ ...state, active: n });
}

export function lastStop(): number | null {
  try {
    const raw = storage()?.getItem(LAST_KEY);
    return raw ? Number(raw) : null;
  } catch {
    return null;
  }
}

export function pass(n: number): void {
  if (!state.passed.includes(n)) commit({ ...state, passed: [...state.passed, n] });
}

export function unpass(...steps: number[]): void {
  commit({ ...state, passed: state.passed.filter((n) => !steps.includes(n)) });
}

export function jumpTo(n: number): void {
  commit({ ...state, jumpedTo: n });
}

export function toyState<T>(id: string, initial: T): T {
  return (state.toys[id] as T | undefined) ?? initial;
}

export function setToy<T>(id: string, value: T): void {
  commit({ ...state, toys: { ...state.toys, [id]: value } });
}

export function reset(): void {
  try {
    storage()?.removeItem(COURSE_KEY);
    storage()?.removeItem(LAST_KEY);
  } catch {
    // Nothing saved to clear.
  }
}
