// Whip the votes: step 16 (win 6 of your 9) and 19 (the check).
import { pass, unpass } from '../../../lib/learn-course/store';
import { CHECK_ANSWER, CHECK_OPTIONS, PARTY, START, applyPressure, holdVote, offerFavor, yesCount, type WhipState } from '../../../lib/learn-course/toys/whip';
import { activeStep, usePictureTaps, useToy } from '../useToy';
import Check from './Check';

function Hearing({ s, set }: { s: WhipState; set: (next: WhipState) => void }) {
  const i = s.selected;
  if (i === null) return <>Tap a member in the picture to hear where they stand.</>;
  const m = PARTY[i], who = `Member ${i + 1}`;
  if (m.kind === 'yes') return <><b>{who}: Yes.</b> I am with you.</>;
  if (m.kind === 'no') return <><b>{who}: No.</b> {m.says}</>;
  if (s.won.includes(i)) return <b>{who}: Now a yes.</b>;
  return (
    <>
      <b>{who}: Not sure.</b> {m.says}
      <div className="row">
        <button onClick={() => set(offerFavor(s))}>Offer a favor ({s.favors} left)</button>
        <button onClick={() => set(applyPressure(s))}>Apply pressure</button>
      </div>
    </>
  );
}

export default function WhipToy({ step }: { step: number }) {
  const [s, set] = useToy<WhipState>('whip', START);
  usePictureTaps('data-w', (i) => {
    if (activeStep() === 16) set({ ...s, selected: Number(i) });
  }, step === 16);

  if (step === 16) {
    const hold = () => {
      const next = holdVote(s);
      set(next);
      if (next.passed) pass(16);
    };
    return (
      <>
        <p>Your party has 9 members, and you need 6 of them on your bill. Some are sure, some are wavering, and some will never move.</p>
        <div className="why" aria-live="polite"><Hearing s={s} set={set} /></div>
        <p className="ph">Favors left: {s.favors}. Members you pushed who got angry: {s.angry}.</p>
        <div className="row"><button className="main" onClick={hold}>Hold the vote</button></div>
        <p className="res">
          {s.passed === true && `Passed with ${yesCount(s)} of your 9. Keep scrolling.`}
          {s.passed === false && <>Only {yesCount(s)} of 9. Your bill fails. <button onClick={() => set(START)}>Retry the count</button></>}
        </p>
      </>
    );
  }

  const replay = () => {
    set(START);
    unpass(16, 19);
    document.querySelector('[data-n="16"]')?.scrollIntoView({ behavior: 'smooth' });
  };
  return (
    <Check
      question="On a close vote, who decides it?"
      options={CHECK_OPTIONS}
      answer={CHECK_ANSWER}
      guess={s.guess}
      onGuess={(guess) => { set({ ...s, guess }); pass(19); }}
      right="A few members in the middle decide close votes, so whips spend their favors there."
      wrong="Close votes turn on the few in the middle. The sure ones and the never ones are already counted."
      replay={{ label: 'Replay it', run: replay }}
    />
  );
}
