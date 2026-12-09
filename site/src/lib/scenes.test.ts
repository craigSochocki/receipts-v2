import { describe, expect, test } from 'vitest';
import { floorLevelPages } from './learn';
import { BEAT_BAND, FLOOR_SCROLL_ORDER, TICK_BAND, floorScenes, startScenes } from './scenes';

describe('scroll scenes', () => {
  test('the Floor scenes follow the scroll order, House path before Senate path', () => {
    expect(floorScenes.map((scene) => scene.id)).toEqual([...FLOOR_SCROLL_ORDER]);
    expect(floorScenes.map((scene) => scene.id)).toEqual(['01', '02', '03', '04', '05', '06h', '07h', '06s', '07s', '08']);
  });

  test('every Floor level page is a scene exactly once, and every scene names a real level', () => {
    expect(floorScenes.length).toBe(floorLevelPages.length);
    for (const scene of floorScenes) {
      expect(floorLevelPages.some((page) => page.slug === scene.slug)).toBe(true);
    }
  });

  test('the Start Here scenes are the five beats in reading order', () => {
    expect(startScenes.map((scene) => scene.id)).toEqual(['layers', 'federal', 'bill', 'road', 'doors']);
  });

  test('every scene declares the still it falls back to', () => {
    for (const scene of [...floorScenes, ...startScenes]) {
      expect(scene.staticFrame.length).toBeGreaterThan(0);
    }
  });

  test('the trigger bands keep the margins the pages have always used', () => {
    expect(BEAT_BAND.rootMargin).toBe('-45% 0px -45% 0px');
    expect(TICK_BAND.rootMargin).toBe('-30% 0px -30% 0px');
  });
});
