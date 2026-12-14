// The pinned picture: an island that redraws the SVG scene for the active step. Between steps, shapes
// that share a data-k key glide to their new place, the rest cross-fade, and the 9 cast dots move with
// CSS transforms. With reduced motion everything snaps.
import { useEffect, useRef } from 'react';
import { getState, subscribe, type CourseState } from '../../lib/learn-course/store';
import { HIDDEN, NOT_YET, READING_PICTURES, type Dot, type Pic } from '../../lib/learn-course/pictures';
import { TOY_PICTURES } from '../../lib/learn-course/toys';

const ease = (t: number) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2);
const geometry = (e: Element) => (e.tagName === 'rect' ? ['x', 'y', 'width', 'height'] : ['cx', 'cy', 'r']);

export function pictureFor(state: CourseState, phase: number): Pic {
  const fn = TOY_PICTURES[state.active] ?? READING_PICTURES[state.active] ?? NOT_YET;
  return fn({ phase, toys: state.toys });
}

export default function Picture() {
  const scene = useRef<SVGGElement>(null);
  const ghost = useRef<SVGSVGElement>(null);
  const cast = useRef<SVGGElement>(null);
  const caption = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const dots = [...(cast.current!.children as HTMLCollectionOf<SVGCircleElement>)];
    const now = dots.map((_, i) => ({ x: 100 + i * 20, y: 190, r: 4 }));
    let lastStep: number | null = null;
    let castStep: number | null = null;
    let castRun = 0;
    let phase = 0;
    let timers: number[] = [];

    function swapScene(svg: string, step: number) {
      const g = scene.current!;
      const first = lastStep === null, same = step === lastStep;
      lastStep = step;
      const before: Record<string, number[]> = {};
      g.querySelectorAll('[data-k]').forEach((e) => (before[(e as SVGElement).dataset.k!] = geometry(e).map((a) => +e.getAttribute(a)!)));
      const fades = [...g.querySelectorAll('[data-fade]')].map((e) => e.getAttribute('opacity'));
      const prev = g.innerHTML;
      g.innerHTML = svg;
      if (same && !reduce) {
        // A timed beat within one step: fade the marked shapes from where they were.
        g.querySelectorAll('[data-fade]').forEach((e, i) => {
          const el = e as SVGElement, to = el.getAttribute('opacity') ?? '1';
          if (fades[i] == null || fades[i] === to) return;
          el.style.opacity = fades[i]!;
          requestAnimationFrame(() => requestAnimationFrame(() => {
            el.style.transition = 'opacity .6s';
            el.style.opacity = to;
          }));
        });
      }
      if (first || same || reduce || prev === g.innerHTML) return;
      const gh = ghost.current!;
      gh.innerHTML = prev;
      const moved: [SVGElement, number[], number[]][] = [];
      g.querySelectorAll('[data-k]').forEach((e) => {
        const el = e as SVGElement, old = before[el.dataset.k!];
        if (!old) return;
        moved.push([el, old, geometry(el).map((a) => +el.getAttribute(a)!)]);
        gh.querySelector(`[data-k="${el.dataset.k}"]`)?.remove();
      });
      const arriving = [...g.children].filter((e) => !moved.some((m) => m[0] === e)) as SVGElement[];
      gh.style.transition = 'none';
      gh.style.opacity = '1';
      arriving.forEach((e) => { e.style.transition = 'none'; e.style.opacity = '0'; });
      moved.forEach(([e, old]) => geometry(e).forEach((a, j) => e.setAttribute(a, String(old[j]))));
      requestAnimationFrame(() => requestAnimationFrame(() => {
        gh.style.transition = 'opacity .35s';
        gh.style.opacity = '0';
        arriving.forEach((e) => { e.style.transition = 'opacity .35s'; e.style.opacity = e.getAttribute('opacity') ?? '1'; });
      }));
      if (moved.length) {
        const t0 = performance.now(), n = moved.length, stagger = n > 40 ? 350 : 0;
        const tick = (t: number) => {
          let done = true;
          moved.forEach(([e, from, to], k) => {
            const q = Math.max(0, Math.min(1, (t - t0 - (stagger * k) / n) / 450));
            if (q < 1) done = false;
            geometry(e).forEach((a, j) => e.setAttribute(a, String(from[j] + (to[j] - from[j]) * ease(q))));
          });
          if (!done) requestAnimationFrame(tick);
        };
        requestAnimationFrame(tick);
      }
    }

    function moveCast(step: number, place: (i: number) => Dot, long: boolean) {
      const to = dots.map((_, i) => place(i)), from = now.map((p) => ({ ...p }));
      const snap = reduce || castStep === null;
      castStep = step;
      dots.forEach((d, i) => {
        const t = to[i];
        d.style.fill = t.f;
        d.style.opacity = String(t.o);
        d.setAttribute('stroke-width', String(t.sw));
        for (const name of [...d.getAttributeNames()]) if (name.startsWith('data-') || ['role', 'tabindex', 'aria-label'].includes(name)) d.removeAttribute(name);
        if (t.at) for (const k in t.at) d.setAttribute(k, t.at[k]);
        d.style.pointerEvents = t.at ? 'auto' : 'none';
      });
      const run = ++castRun, t0 = performance.now(), duration = snap ? 0 : long ? 1000 : 650;
      const frame = (t: number) => {
        if (run !== castRun) return;
        const p = duration ? Math.min(1, (t - t0) / duration) : 1, k = ease(p);
        now.forEach((q, i) => {
          q.x = from[i].x + (to[i].x - from[i].x) * k;
          q.y = from[i].y + (to[i].y - from[i].y) * k;
          q.r = from[i].r + (to[i].r - from[i].r) * k;
        });
        dots.forEach((d, i) => (d.style.transform = `translate(${now[i].x}px,${now[i].y}px) scale(${now[i].r})`));
        if (p < 1) requestAnimationFrame(frame);
      };
      if (duration) requestAnimationFrame(frame);
      else frame(t0);
    }

    function draw(state: CourseState) {
      const entering = state.active !== lastStep;
      if (entering) {
        timers.forEach(clearTimeout);
        timers = [];
        phase = 0;
      }
      const pic = pictureFor(state, phase);
      if (entering && pic.phases) {
        const step = state.active;
        timers = pic.phases.map((ms, k) => window.setTimeout(() => {
          if (getState().active !== step) return;
          phase = k + 1;
          const beat = pictureFor(getState(), phase);
          moveCast(step, beat.cast ?? HIDDEN, true);
          swapScene(beat.svg, step);
          caption.current!.textContent = beat.caption;
        }, reduce ? 0 : ms));
      }
      moveCast(state.active, pic.cast ?? HIDDEN, false);
      swapScene(pic.svg, state.active);
      caption.current!.textContent = pic.caption;
    }

    draw(getState());
    return subscribe(draw);
  }, []);

  return (
    <div className="pin" aria-live="off">
      <div className="stage">
        <svg id="pic" viewBox="0 0 360 200" role="img" aria-label="Picture of members as dots">
          <g ref={scene} />
          <g ref={cast}>
            {[...Array(9)].map((_, i) => (
              <circle key={i} className="dot" cx="0" cy="0" r="1" vectorEffect="non-scaling-stroke" stroke="var(--ink)" />
            ))}
          </g>
        </svg>
        <svg ref={ghost} className="ghost" viewBox="0 0 360 200" aria-hidden="true" />
      </div>
      <div className="cap" ref={caption} />
    </div>
  );
}
