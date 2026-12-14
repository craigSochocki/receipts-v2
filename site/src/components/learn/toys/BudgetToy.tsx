// Pass a budget: step 403 (split the pot before the deadline) and 405 (the check).
import { AREAS, CHECK_ANSWER, CHECK_OPTIONS, POT, START, adjust, left, yesCount, type BudgetState } from '../../../lib/learn-course/toys/budget';
import { useToy } from '../useToy';
import Check from './Check';

export default function BudgetToy({ step }: { step: number }) {
  const [s, set] = useToy<BudgetState>('budget', START);
  if (step === 405) {
    return (
      <Check question="If Congress does not pass the spending bills in time, what happens?" options={CHECK_OPTIONS} answer={CHECK_ANSWER} guess={s.guess}
        onGuess={(guess) => set({ ...s, guess })} right="Without a deal by the deadline, parts of the government close."
        wrong="Without a deal by the deadline, parts of the government close." />
    );
  }
  const yes = yesCount(s);
  return (
    <>
      <p>You have {POT} blocks of money to split before the deadline. Each member backs the budget only if their area gets enough. You need 5 of 9.</p>
      {AREAS.map((area, k) => (
        <div className="row" style={{ alignItems: 'center' }} key={area}>
          <span style={{ width: '6em' }}>{area}: <b>{s.blocks[k]}</b></span>
          <button aria-label={`Less for ${area}`} onClick={() => set(adjust(s, k, -1))}>−</button>
          <button aria-label={`More for ${area}`} onClick={() => set(adjust(s, k, 1))}>+</button>
        </div>
      ))}
      <p className="ph">{left(s)} blocks left. {yes} of 9 would vote yes.</p>
      <div className="row"><button className="main" onClick={() => set({ ...s, called: yes >= 5 })}>Hit the deadline</button></div>
      <p className="res" aria-live="polite">
        {s.called === true && `It passes, ${yes} to ${9 - yes}. The government stays open. Keep scrolling.`}
        {s.called === false && <>Only {yes} yes. The deadline passes and parts of the government shut down. <button onClick={() => set({ ...START, guess: s.guess })}>Try again</button></>}
      </p>
    </>
  );
}
