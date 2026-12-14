// Follow the money, deeper: step 303 (three paths) and 305 (the check).
import { CHECK_ANSWER, CHECK_OPTIONS, PATHS, START, see, type PathsState } from '../../../lib/learn-course/toys/paths';
import { useToy } from '../useToy';
import Check from './Check';

export default function PathsToy({ step }: { step: number }) {
  const [s, set] = useToy<PathsState>('paths', START);
  if (step === 305) {
    return (
      <Check question="Which kind of money can keep its givers hidden?" options={CHECK_OPTIONS} answer={CHECK_ANSWER} guess={s.guess}
        onGuess={(guess) => set({ ...s, guess })} right="Some outside groups report what they spend but not who funds them."
        wrong="Gifts to campaigns and PACs are filed with names. Some outside groups are the gap." />
    );
  }
  return (
    <>
      <p>Money reaches a race three ways. Tap each one to see how much of the trail is public.</p>
      <div className="row">{PATHS.map((p, i) => <button key={p.name} aria-pressed={s.seen.includes(i)} onClick={() => set(see(s, i))}>{p.name}</button>)}</div>
      <div className="why" aria-live="polite">
        {s.seen.length ? s.seen.map((i) => <p key={i} style={{ margin: '4px 0' }}><b>{PATHS[i].name}:</b> {PATHS[i].says}</p>) : 'Tap a path.'}
      </div>
      {s.seen.length === PATHS.length && <p className="res">Only the last one can hide where the money came from. Keep scrolling.</p>}
    </>
  );
}
