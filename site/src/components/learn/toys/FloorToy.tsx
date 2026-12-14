// Read the floor: step 161 (the clip, paused at each motion) and 162 (the check).
import { pass } from '../../../lib/learn-course/store';
import { CHECK_ANSWER, CHECK_OPTIONS, CLIP_SOURCE, LINES, PAUSES, START, answer, finished, readNext, waiting, type FloorState } from '../../../lib/learn-course/toys/floor';
import { useToy } from '../useToy';
import Check from './Check';

export default function FloorToy({ step }: { step: number }) {
  const [s, set] = useToy<FloorState>('floor', START);
  if (step === 162) {
    return (
      <Check
        question={'A bill manager has 6 of their 10 minutes left and says, "I reserve the balance of my time." What happens to those 6 minutes?'}
        options={CHECK_OPTIONS}
        answer={CHECK_ANSWER}
        guess={s.guess}
        onGuess={(guess) => set({ ...s, guess })}
        right="Reserving keeps the minutes for later. Yielding back is what gives them up."
        wrong="Reserving keeps the minutes for later. Yielding back is what gives them up."
      />
    );
  }
  const pause = PAUSES[s.at], answered = s.answers[s.at];
  const next = () => {
    const moved = readNext(s);
    set(moved);
    if (finished(moved)) pass(161);
  };
  return (
    <>
      <p>Read a real stretch of House debate on the FAA bill: a set of changes offered together, "en bloc". It stops at each motion so you can guess what comes next.</p>
      <div className="why" aria-live="polite">
        {s.at === 0 ? <span className="ph">The clip starts here.</span> : LINES.slice(0, s.at).map(([, who, text], i) => (
          <p key={i} style={{ margin: '4px 0' }}><span className={i === s.at - 1 ? 'hou' : ''} style={{ fontWeight: 600 }}>{who}:</span> {text}</p>
        ))}
      </div>
      {waiting(s) ? (
        <>
          <p><b>{pause.q}</b></p>
          <div className="picks">{pause.options.map((o, i) => <button key={o} onClick={() => set(answer(s, i))}>{o}</button>)}</div>
        </>
      ) : (
        <>
          {pause && <p className="res">{answered === pause.answer ? 'Right.' : 'Not quite.'} {pause.why}</p>}
          {finished(s) ? <p className="res">That is the clip. Keep scrolling.</p> : <div className="row"><button className="main" onClick={next}>{s.at ? 'Next line' : 'Start the clip'}</button></div>}
        </>
      )}
      <p className="ph">From the Congressional Record, July 20, 2023, trimmed to the procedural turns. <a href={CLIP_SOURCE}>The full debate</a></p>
    </>
  );
}
