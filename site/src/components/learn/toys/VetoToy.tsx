// The veto fight: step 503 (override, needing 6 of 9 in both rooms) and 505 (the check).
import { CHECK_ANSWER, CHECK_OPTIONS, START, counts, overridden, type VetoState } from '../../../lib/learn-course/toys/veto';
import { useToy } from '../useToy';
import Check from './Check';

export default function VetoToy({ step }: { step: number }) {
  const [s, set] = useToy<VetoState>('veto', START);
  if (step === 505) {
    return (
      <Check question="What does it take to override a veto?" options={CHECK_OPTIONS} answer={CHECK_ANSWER} guess={s.guess}
        onGuess={(guess) => set({ ...s, guess })} right="Two-thirds of both rooms, which is why overrides are rare."
        wrong="It takes two-thirds of both rooms, which is why overrides are rare." />
    );
  }
  const [h, sen] = counts(s);
  return (
    <>
      <p>Your bill passed, and the president vetoed it. To override, you need two-thirds of both rooms: 6 of 9 in each.</p>
      <p>The House has {h} yes and the Senate has {sen}. One senator wants a change, but it costs you a House vote.</p>
      <div className="row">
        <button aria-pressed={s.changed} onClick={() => set({ ...s, changed: !s.changed, called: false })}>{s.changed ? 'Undo the change' : 'Make the change'}</button>
        <button className="main" onClick={() => set({ ...s, called: true })}>Call the override</button>
      </div>
      <p className="res" aria-live="polite">
        {s.called && (overridden(s) ? 'Overridden. Your bill becomes law without the president. Keep scrolling.' : `Not enough: House ${h}, Senate ${sen}. The veto stands. Try the change.`)}
      </p>
    </>
  );
}
