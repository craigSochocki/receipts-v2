// Be the Speaker: steps 11 (fill the week's 3 slots), 12 (what happened to your bill) and 15 (the check).
import { useState } from 'react';
import { pass, unpass } from '../../../lib/learn-course/store';
import { CHECK_ANSWER, CHECK_OPTIONS, SLOTS, START, retryWeek, runWeek, toggle, upset, type SpeakerState } from '../../../lib/learn-course/toys/speaker';
import { activeStep, usePictureTaps, useToy } from '../useToy';

export default function SpeakerToy({ step }: { step: number }) {
  const [s, set] = useToy<SpeakerState>('speaker', START);
  const [tooFew, setTooFew] = useState(false);

  usePictureTaps('data-p', (id) => {
    if (activeStep() !== 11) return;
    setTooFew(false);
    set(toggle(s, id));
  }, step === 11);

  if (step === 11) {
    const run = () => {
      if (s.scheduled.length < SLOTS) return setTooFew(true);
      const week = runWeek(s);
      set(week);
      if (week.kept) pass(11);
    };
    return (
      <>
        <p>Tap bills in the picture to give them a slot. Each party member whose bill you skip gets upset. If 5 or more are upset, you lose the job.</p>
        <div className="row"><button className="main" onClick={run}>Run the week</button></div>
        <p className="res" aria-live="polite">
          {tooFew && 'Pick 3 bills first.'}
          {s.kept === true && 'You kept the job. Keep scrolling.'}
          {s.kept === false && <>{upset(s)} upset. You lost the job. <button onClick={() => set(retryWeek(s))}>Retry the week</button></>}
        </p>
      </>
    );
  }

  if (step === 12) {
    return (
      <>
        <p>{s.scheduled.includes('mine') ? 'Your bill got a vote. You used one of only 3 slots on it.' : 'Your bill sat in the pile. No vote, so it went nowhere, even if most members liked it.'}</p>
        <p>That's the Speaker's power: not voting no, just never calling the vote.</p>
      </>
    );
  }

  const replayPile = () => {
    set(START);
    unpass(11, 15);
    document.querySelector('[data-n="11"]')?.scrollIntoView({ behavior: 'smooth' });
  };
  return (
    <>
      <p>A bill most members would vote for: can it still never get a vote?</p>
      <div className="picks">
        {CHECK_OPTIONS.map((option, i) => (
          <button key={option} aria-pressed={s.guess === i} onClick={() => { set({ ...s, guess: i }); pass(15); }}>{option}</button>
        ))}
      </div>
      {s.guess !== null && (
        <p className="res">
          {s.guess === CHECK_ANSWER ? 'Right.' : 'Not quite.'} Support alone does not get a vote; the Speaker has to call it.
        </p>
      )}
      {s.guess !== null && s.guess !== CHECK_ANSWER && <div className="row"><button onClick={replayPile}>Replay the pile</button></div>}
      {s.guess !== null && <p className="ph"><span className="ph-tag">PLACEHOLDER</span> "See your rep's record" link goes here.</p>}
    </>
  );
}
