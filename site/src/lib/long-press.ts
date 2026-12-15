// Holding the wordmark for 2 seconds opens the hidden dev index (/dev). A normal tap still follows the link;
// moving the finger, lifting early or scrolling cancels. The click that follows a long press is swallowed.
export const HOLD_MS = 2000;
const SLOP_PX = 10;

interface Timers {
  set: (run: () => void, ms: number) => number;
  clear: (id: number) => void;
}

const windowTimers: Timers = {
  set: (run, ms) => window.setTimeout(run, ms),
  clear: (id) => window.clearTimeout(id),
};

export function onLongPress(target: HTMLElement, fire: () => void, timers: Timers = windowTimers): void {
  let timer: number | null = null;
  let startX = 0;
  let startY = 0;
  let fired = false;

  const cancel = (): void => {
    if (timer !== null) timers.clear(timer);
    timer = null;
  };

  target.addEventListener('pointerdown', (event) => {
    fired = false;
    startX = event.clientX;
    startY = event.clientY;
    cancel();
    timer = timers.set(() => {
      timer = null;
      fired = true;
      fire();
    }, HOLD_MS);
  });
  target.addEventListener('pointermove', (event) => {
    if (Math.hypot(event.clientX - startX, event.clientY - startY) > SLOP_PX) cancel();
  });
  for (const type of ['pointerup', 'pointercancel', 'pointerleave']) target.addEventListener(type, cancel);
  target.addEventListener('contextmenu', (event) => event.preventDefault());
  target.addEventListener('click', (event) => {
    if (!fired) return;
    fired = false;
    event.preventDefault();
  });
}
