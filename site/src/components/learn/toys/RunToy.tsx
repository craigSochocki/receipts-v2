// Run for the seat: step 203 (district and strategy) and 205 (the check).
import { CHECK_ANSWER, CHECK_OPTIONS, START, outcome, outcomeLine, type RunState } from '../../../lib/learn-course/toys/run';
import { useToy } from '../useToy';
import Check from './Check';
import Picks from './Picks';

export default function RunToy({ step }: { step: number }) {
  const [s, set] = useToy<RunState>('run', START);
  if (step === 205) {
    return (
      <Check question="In a district that is safe for one party, which race usually decides who holds the seat?" options={CHECK_OPTIONS} answer={CHECK_ANSWER}
        guess={s.guess} onGuess={(guess) => set({ ...s, guess })}
        right="In a safe seat the general is already settled, so the real contest is the primary."
        wrong="In a safe seat the general is already settled, so the real contest is the primary." />
    );
  }
  return (
    <>
      <p>You want this seat. First pick your district, then pick how you run. Your party's primary voters pick the nominee; then the whole district votes in the general. You need 5 of 9 in each.</p>
      <p><b>Your district</b></p>
      <Picks value={s.district} options={[['safe', 'Safe for your party'], ['swing', 'Swing district']]} onPick={(district) => set({ ...s, district })} />
      <p><b>How you run</b></p>
      <Picks value={s.strategy} options={[['base', 'Play to the base'], ['mid', 'Play to the middle']]} onPick={(strategy) => set({ ...s, strategy })} />
      <p className="res" aria-live="polite">{outcomeLine(s)}</p>
      {outcome(s) && <p className="ph">Try the other district or the other way to run. Made-up numbers.</p>}
    </>
  );
}
