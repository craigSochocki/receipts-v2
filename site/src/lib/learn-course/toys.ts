// Which toys are ported, and the pictures they draw. A toy lands in its own PR: it adds its island to
// LearnToy.tsx, its scenes here, and its play steps to GATES so the scroll waits for it again.
import type { PicFn } from './pictures';
import { BILL_PICTURES } from './toys/bill-pictures';
import { REP_PICTURES } from './toys/rep-pictures';
import { SPEAKER_PICTURES } from './toys/speaker-pictures';
import { WHIP_PICTURES } from './toys/whip-pictures';
import { MEMBER_PICTURES } from './toys/member-pictures';
import { DOLLAR_PICTURES } from './toys/dollar-pictures';
import { FLOOR_PICTURES } from './toys/floor-pictures';
import { CHOICE_PICTURES } from './toys/choice-pictures';
import { LEVEL4_PICTURES } from './toys/level4-pictures';
import { RUN_PICTURES } from './toys/run-pictures';
import { PATHS_PICTURES } from './toys/paths-pictures';
import { BUDGET_PICTURES } from './toys/budget-pictures';
import { VETO_PICTURES } from './toys/veto-pictures';
import { HOME_PICTURES } from './toys/home-pictures';
import { REFORM_PICTURES } from './toys/reform-pictures';

export const TOY_PICTURES: Record<number, PicFn> = { ...BILL_PICTURES, ...REP_PICTURES, ...SPEAKER_PICTURES, ...WHIP_PICTURES, ...MEMBER_PICTURES, ...DOLLAR_PICTURES, ...FLOOR_PICTURES, ...CHOICE_PICTURES, ...LEVEL4_PICTURES, ...RUN_PICTURES, ...PATHS_PICTURES, ...BUDGET_PICTURES, ...VETO_PICTURES, ...HOME_PICTURES, ...REFORM_PICTURES };

// Play steps that hold back the rest of the course until they are won or answered.
export const GATES = new Set<number>([105, 1, 3, 4, 9, 11, 15, 16, 19, 20, 22, 23, 25]);
