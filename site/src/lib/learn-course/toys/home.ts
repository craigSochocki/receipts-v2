// Who handles it? (chapter 6, steps 603, 605): sort six things to the level of government that mostly
// handles them.
export type Level = 'local' | 'state' | 'federal';
export const LEVEL_NAMES: [Level, string][] = [['local', 'Local'], ['state', 'State'], ['federal', 'Federal']];

export const ITEMS: { name: string; short: string; level: Level }[] = [
  { name: 'A pothole on your street', short: 'Pothole', level: 'local' },
  { name: "Your driver's license", short: "Driver's license", level: 'state' },
  { name: 'Social Security', short: 'Social Security', level: 'federal' },
  { name: "Your school's calendar", short: "School's calendar", level: 'local' },
  { name: 'The army', short: 'The army', level: 'federal' },
  { name: 'How elections are run', short: 'How elections are run', level: 'state' },
];

export interface HomeState {
  sorted: Record<number, Level>;
  guess: number | null;
}

export const START: HomeState = { sorted: {}, guess: null };
export const done = (s: HomeState) => ITEMS.every((_, i) => s.sorted[i]);
export const rightCount = (s: HomeState) => ITEMS.filter((item, i) => s.sorted[i] === item.level).length;

export const CHECK_OPTIONS = ['The federal government', 'States and local school boards', 'The courts'];
export const CHECK_ANSWER = 1;
