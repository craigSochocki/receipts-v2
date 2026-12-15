// The /learn scroll: an IntersectionObserver tells which step crossed the line 55% down the screen, and
// that step drives the pinned picture. No scroll listener. Steps past the first unwon play step stay
// hidden; "Jump to" links open the course up to a step; "Start over" clears what this device saved.
import { getState, jumpTo, lastStop, load, openUntil, reset, setActive, subscribe } from './store';
import { FIRST, ORDER } from './steps';
import { GATES } from './toys';

export function initScrolly(root: HTMLElement): void {
  load(FIRST);
  const steps = [...root.querySelectorAll<HTMLElement>('.step')];

  const reveal = () => {
    const last = ORDER.indexOf(openUntil(ORDER, GATES, getState()));
    steps.forEach((el) => (el.hidden = ORDER.indexOf(Number(el.dataset.n)) > last));
  };

  const pickActive = () => {
    const line = innerHeight * 0.55;
    let active: number | null = null;
    for (const el of steps) {
      if (el.hidden) break;
      if (el.getBoundingClientRect().top <= line) active = Number(el.dataset.n);
      else break;
    }
    setActive(active ?? FIRST);
  };

  // /learn#step-N (from the dev index) opens the course up to that step and scrolls to it.
  const linked = Number(/^#step-(\d+)$/.exec(location.hash)?.[1]);
  if (ORDER.includes(linked)) jumpTo(linked);

  reveal();
  subscribe(reveal);
  const observer = new IntersectionObserver(pickActive, { rootMargin: '0px 0px -45% 0px' });
  steps.forEach((el) => observer.observe(el));
  addEventListener('resize', pickActive);
  pickActive();
  if (ORDER.includes(linked)) root.querySelector(`[data-n="${linked}"]`)?.scrollIntoView();

  document.addEventListener('click', (event) => {
    const target = event.target as HTMLElement;
    const jump = target.closest<HTMLElement>('[data-jump]');
    if (jump) {
      event.preventDefault();
      const to = jump.dataset.jump === 'last' ? lastStop() : Number(jump.dataset.jump);
      if (to === null || !ORDER.includes(to)) return;
      jumpTo(to);
      root.querySelector(`[data-n="${to}"]`)?.scrollIntoView();
      return;
    }
    if (target.closest('[data-reset]')) {
      event.preventDefault();
      reset();
      location.reload();
    }
  });
}
