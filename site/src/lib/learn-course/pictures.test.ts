import { describe, expect, it } from 'vitest';
import { room9 } from './pictures';

const circles = (svg: string) =>
  [...svg.matchAll(/<circle cx="([\d.]+)" cy="([\d.]+)" r="([\d.]+)"/g)].map((m) => m.slice(1).map(Number));
const textYs = (svg: string) => [...svg.matchAll(/<text x="[\d.]+" y="([\d.]+)"/g)].map((m) => Number(m[1]));

describe('the room of 9', () => {
  // The scales the toys draw it at, from one large room down to two side by side.
  for (const s of [0.8, 0.42, 0.38]) {
    const svg = room9(180, 150, s, () => 'x', 'Label', 'Sub');
    const seats = circles(svg);

    it(`keeps every seat apart at scale ${s}`, () => {
      for (let a = 0; a < seats.length; a++)
        for (let b = a + 1; b < seats.length; b++) {
          const [ax, ay, ar] = seats[a], [bx, by, br] = seats[b];
          expect(Math.hypot(ax - bx, ay - by)).toBeGreaterThan(ar + br);
        }
    });

    it(`puts the labels below the seats at scale ${s}`, () => {
      const lowestSeat = Math.max(...seats.map(([, y, r]) => y + r));
      const [label, sub] = textYs(svg);
      expect(label - 10).toBeGreaterThan(lowestSeat);
      expect(sub).toBeGreaterThan(label);
      expect(sub).toBeLessThan(200);
    });
  }
});
