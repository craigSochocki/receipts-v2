// Drag-to-rate for Door 2 cards: right supports, left opposes, down skips. The buttons stay, so the gesture is
// optional; arrow keys work too. Reduced motion skips the fly-off. The pure parts are tested; attachSwipe is the DOM.

import type { Rating } from './app-swipe';

export const THRESHOLD = 90;

export function choiceOf(dx: number, dy: number): Rating | null {
  if (dy > THRESHOLD && dy > Math.abs(dx)) return 'skip';
  if (dx > THRESHOLD) return 'support';
  if (dx < -THRESHOLD) return 'oppose';
  return null;
}

const clamp = (v: number): number => Math.max(0, Math.min(1, v));

// How visible each ink stamp is while the card is dragged: 0 untouched, 1 at the threshold.
export function stampOpacity(dx: number, dy: number): Record<Rating, number> {
  const down = dy > Math.abs(dx);
  return {
    support: down ? 0 : clamp(dx / THRESHOLD),
    oppose: down ? 0 : clamp(-dx / THRESHOLD),
    skip: down ? clamp(dy / THRESHOLD) : 0,
  };
}

const KEYS: Record<string, Rating> = { ArrowRight: 'support', ArrowLeft: 'oppose', ArrowDown: 'skip' };

export function attachSwipe(card: HTMLElement, choose: (rating: Rating) => void, reduceMotion: boolean): void {
  const stamps = (dx: number, dy: number): void => {
    const opacity = stampOpacity(dx, dy);
    for (const rating of Object.keys(opacity) as Rating[]) {
      const stamp = card.querySelector<HTMLElement>(`[data-stamp="${rating}"]`);
      if (stamp) stamp.style.opacity = String(opacity[rating]);
    }
  };
  let start: [number, number] | null = null;
  let dx = 0;
  let dy = 0;
  let done = false;
  const fly = (rating: Rating): void => {
    if (done) return;
    done = true;
    stamps(rating === 'support' ? THRESHOLD : rating === 'oppose' ? -THRESHOLD : 0, rating === 'skip' ? THRESHOLD : 0);
    if (reduceMotion) return choose(rating);
    card.style.transition = 'transform .28s ease-in';
    card.style.transform = rating === 'support' ? 'translate(140%,0) rotate(18deg)'
      : rating === 'oppose' ? 'translate(-140%,0) rotate(-18deg)' : 'translate(0,120%)';
    setTimeout(() => choose(rating), 300);
  };
  card.addEventListener('pointerdown', (event) => {
    // Capturing the pointer here would retarget the click away from a summary, so the card's
    // full-record fold could never open; interactive elements keep their own clicks.
    if (done || (event.target as HTMLElement).closest('button, a, summary')) return;
    start = [event.clientX, event.clientY];
    card.setPointerCapture(event.pointerId);
    card.style.transition = 'none';
  });
  card.addEventListener('pointermove', (event) => {
    if (start === null) return;
    dx = event.clientX - start[0];
    dy = Math.max(0, event.clientY - start[1]);
    if (!reduceMotion) card.style.transform = `translate(${dx}px,${dy}px) rotate(${dx / 20}deg)`;
    stamps(dx, dy);
  });
  const release = (): void => {
    if (start === null) return;
    start = null;
    const rating = choiceOf(dx, dy);
    if (rating !== null) return fly(rating);
    card.style.transition = 'transform .2s';
    card.style.transform = '';
    stamps(0, 0);
    dx = dy = 0;
  };
  card.addEventListener('pointerup', release);
  card.addEventListener('pointercancel', release);
  card.tabIndex = 0;
  card.addEventListener('keydown', (event) => {
    const rating = KEYS[event.key];
    if (rating !== undefined && event.target === card) {
      event.preventDefault();
      fly(rating);
    }
  });
}
