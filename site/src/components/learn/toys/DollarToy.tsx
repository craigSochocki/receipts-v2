// Follow a dollar: step 23 (move it stop by stop) and 25 (the check).
import { pass } from '../../../lib/learn-course/store';
import { CHECK_ANSWER, CHECK_OPTIONS, LAST, START, STOP_LINES, next, type DollarState } from '../../../lib/learn-course/toys/dollar';
import { activeStep, usePictureTaps, useToy } from '../useToy';
import Check from './Check';

export default function DollarToy({ step }: { step: number }) {
  const [s, set] = useToy<DollarState>('dollar', START);
  const move = () => {
    const moved = next(s);
    set(moved);
    if (moved.at === LAST) pass(23);
  };
  usePictureTaps('data-dstop', (stop) => {
    if (activeStep() === 23 && Number(stop) === s.at + 1) move();
  }, step === 23);

  if (step === 23) {
    return (
      <>
        <p>Tap the next stop in the picture to move the dollar along.</p>
        <p className="ph">Made-up donor and group.</p>
        <div className="row"><button onClick={move} disabled={s.at >= LAST}>Next stop</button></div>
        <p className="res" aria-live="polite">
          {STOP_LINES[s.at]}
          {s.at >= LAST && <> <b>Match:</b> the vote went the way the PAC wanted. A match, not proof of why. Keep scrolling.</>}
        </p>
      </>
    );
  }
  return (
    <Check
      question="A donor gave, and the member voted the donor's way. Does that prove the money bought the vote?"
      options={CHECK_OPTIONS}
      answer={CHECK_ANSWER}
      guess={s.guess}
      onGuess={(guess) => { set({ ...s, guess }); pass(25); }}
      right="It is a match worth seeing, not proof of why."
      wrong="A match shows access, not motive. Many things pull on a vote."
    />
  );
}
