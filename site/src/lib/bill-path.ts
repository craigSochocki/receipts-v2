// The BillPath visual (Learn design plan, section 10a): one horizontal track of steps with a marker
// on the step where this level's record sits. Steps can be chamber-specific; the standard path is the
// default. Pure logic here; the component renders it.

export const STANDARD_PATH = ['Introduced', 'Committee', 'Rules', 'House floor', 'Senate', 'Agreeing on one text', 'President'];

export type StepState = 'done' | 'here' | 'ahead' | 'skipped';

export interface PathStep {
  label: string;
  state: StepState;
}

export function pathSteps(labels: string[], at: number, skip?: number): PathStep[] {
  const marker = Math.max(0, Math.min(at, labels.length - 1));
  return labels.map((label, i) => ({
    label,
    state: i === skip ? 'skipped' : i < marker ? 'done' : i === marker ? 'here' : 'ahead',
  }));
}
