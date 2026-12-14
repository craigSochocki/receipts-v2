// Be the Speaker: step 11 (fill three slots), 12 (what happened to your bill), 15 (the check).
import { pass, unpass } from '../../../lib/learn-course/store';
import { CHECK_ANSWER, CHECK_OPTIONS, START, runWeek, toggle, upset, type SpeakerState } from '../../../lib/learn-course/toys/speaker';
import { activeStep, usePictureTaps, useToy } from '../useToy';
import Check from './Check';

export default function SpeakerToy({ step }: { step: number }) {
  const [s, set] = useToy<SpeakerState>('speaker', START);

  usePictureTaps('data-p', (id) => {
    if ([10, 11, 12].includes(activeStep())) set(toggle(s, id));
  }, step === 11);

  if (step === 11) {
    const run = () => {
      const next = runWeek(s);
      set(next);
      if (next.kept) pass(11);
    };
    return (
      <>
        <p>Tap bills in the picture to give them a slot. Each party member whose bill you skip gets upset. If 5 or more are upset, you lose the job.</p>
        <div className="row"><button className="main" onClick={run}>Run the week</button></div>
        <p className="res" aria-live="polite">
          {s.kept === null && s.picked.length < 3 && s.picked.length > 0 && 'Pick 3 bills, then run the week.'}
          {s.kept === true && 'You kept the job. Keep scrolling.'}
          {s.kept === false && <>{upset(s)} upset. You lost the job. <button onClick={() => set(START)}>Retry the week</button></>}
        </p>
      </>
    );
  }

  if (step === 12) {
    return (
      <>
        <p>{s.picked.includes('mine') ? 'Your bill got a vote. You used one of only 3 slots on it.' : 'Your bill sat in the pile. No vote, so it went nowhere, even if most members liked it.'}</p>
        <p>That's the Speaker's power: not voting no, just never calling the vote.</p>
      </>
    );
  }

  const replay = () => {
    set(START);
    unpass(11, 15);
    document.querySelector('[data-n="11"]')?.scrollIntoView({ behavior: 'smooth' });
  };
  return (
    <Check
      question="A bill most members would vote for: can it still never get a vote?"
      options={CHECK_OPTIONS}
      answer={CHECK_ANSWER}
      guess={s.guess}
      onGuess={(guess) => { set({ ...s, guess }); pass(15); }}
      right="Support alone does not get a vote; the Speaker has to call it."
      wrong="Support alone does not get a vote; the Speaker has to call it."
      replay={{ label: 'Replay the pile', run: replay }}
    />
  );
}
