// A toy island's view of the shared course store: its own saved state, and a setter that saves it.
import { useEffect, useState } from 'react';
import { getState, setToy, subscribe, toyState } from '../../lib/learn-course/store';

export function useToy<T>(id: string, start: T): [T, (next: T) => void] {
  const [, redraw] = useState(0);
  useEffect(() => subscribe(() => redraw((n) => n + 1)), []);
  return [toyState(id, start), (next: T) => setToy(id, next)];
}

// Taps and Enter/Space on picture shapes that carry `attr`, for toys played in the pinned picture.
export function usePictureTaps(attr: string, onTap: (value: string) => void, active: boolean): void {
  useEffect(() => {
    if (!active) return;
    const pic = document.getElementById('pic');
    if (!pic) return;
    const handle = (event: Event) => {
      if (event instanceof KeyboardEvent && event.key !== 'Enter' && event.key !== ' ') return;
      const hit = (event.target as Element).closest(`[${attr}]`);
      if (!hit) return;
      event.preventDefault();
      onTap(hit.getAttribute(attr)!);
    };
    pic.addEventListener('click', handle);
    pic.addEventListener('keydown', handle);
    return () => {
      pic.removeEventListener('click', handle);
      pic.removeEventListener('keydown', handle);
    };
  });
}

export const activeStep = () => getState().active;
