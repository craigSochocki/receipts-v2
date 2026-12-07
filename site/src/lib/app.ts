// Shared by the new app's pages: the FILED THRU footer from the latest story file.

import { loadScreen } from './data';
import type { StoryScreen } from './screens.generated';

export function filedThruText(filedThru: string | null): string {
  if (filedThru === null) return 'Filed thru —';
  const [year, month, day] = filedThru.split('-');
  return `Filed thru ${month}/${day}/${year}`;
}

export async function showFiledThru(target: HTMLElement, fetcher: typeof fetch = fetch): Promise<void> {
  try {
    const { screen } = await loadScreen<StoryScreen>('story.json', undefined, fetcher);
    target.textContent = filedThruText(screen.filed_thru);
  } catch {
    target.textContent = 'Filed thru —';
  }
}
