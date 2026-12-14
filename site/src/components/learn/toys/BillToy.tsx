// Push a bill: steps 1 (pick an idea), 3 (committee), 4 (room of 9) and 9 (the check).
import { pass, unpass } from '../../../lib/learn-course/store';
import {
  CHECK_ANSWER, CHECK_OPTIONS, IDEAS, MEMBERS, NEED, ROOM_STEP, START, ask, callVote, pick, reasonOf, replay, retry, toggleChange, voteOf, yesCount,
  type BillState, type Room,
} from '../../../lib/learn-course/toys/bill';
import { activeStep, usePictureTaps, useToy } from '../useToy';

export default function BillToy({ step }: { step: number }) {
  const [s, set] = useToy<BillState>('bill', START);
  const room: Room | null = step === 3 ? 'c' : step === 4 ? 'r' : null;

  usePictureTaps('data-m', (value) => {
    if (room === null || value[0] !== room || activeStep() !== step) return;
    set(ask(s, room, Number(value.slice(1))));
  }, room !== null);

  if (step === 1) {
    return (
      <>
        <p>Every law starts as someone's idea. Pick one. It goes with you through every stop.</p>
        <div className="picks">
          {IDEAS.map((idea) => (
            <button key={idea.id} aria-pressed={s.id === idea.id} onClick={() => { set(pick(s, idea.id)); pass(1); }}>
              <b>{idea.name}</b><br /><span className="ph">{idea.line}</span>
            </button>
          ))}
        </div>
      </>
    );
  }

  if (room !== null) {
    const heard = s.heard[room], label = room === 'c' ? 'Committee member' : 'Member';
    const yes = yesCount(s, room), size = MEMBERS[room].length;
    const idea = IDEAS.find((x) => x.id === s.id);
    const call = () => {
      const next = callVote(s, room);
      set(next);
      if (next.result[room] === 'passed') pass(ROOM_STEP[room]);
    };
    return (
      <>
        <p>Tap members in the picture to ask how they'll vote and why. You need <b>{NEED[room]}</b> yes votes.</p>
        <div className="why" aria-live="polite">
          {heard === null ? 'Tap a dot to hear from a member.' : <><b>{label} {heard + 1}: {voteOf(s, room, heard) ? 'Yes' : 'No'}.</b> {reasonOf(s, room, heard)}</>}
        </div>
        <div className="row">
          <button aria-pressed={s.changed[room]} onClick={() => set(toggleChange(s, room))}>{s.changed[room] ? 'Undo the change' : 'Change the bill'}</button>
          <button className="main" onClick={call}>Call the vote</button>
        </div>
        {idea && <p className="ph">The change: {idea.change}.</p>}
        <p className="res">
          {s.result[room] === 'passed' && `Passed, ${yes} to ${size - yes}. Keep scrolling.`}
          {s.result[room] === 'failed' && <>Failed, {yes} to {size - yes}. Your bill stops here. <button onClick={() => set(retry(s, room))}>Retry this stop</button></>}
        </p>
      </>
    );
  }

  const replayCommittee = () => {
    set(replay(s));
    unpass(3, 4, 9);
    document.querySelector('[data-n="3"]')?.scrollIntoView({ behavior: 'smooth' });
  };
  return (
    <>
      <p>Out of all the bills Congress members introduce, what happens to most of them?</p>
      <div className="picks">
        {CHECK_OPTIONS.map((option, i) => (
          <button key={option} aria-pressed={s.guess === i} onClick={() => { set({ ...s, guess: i }); pass(9); }}>{option}</button>
        ))}
      </div>
      {s.guess !== null && (
        <p className="res">
          {s.guess === CHECK_ANSWER ? 'Right. Most bills die in committee without a vote.' : 'Not quite. Most bills die in committee without a vote. The committee is the first and hardest stop, as you just saw.'}
        </p>
      )}
      {s.guess !== null && s.guess !== CHECK_ANSWER && <div className="row"><button onClick={replayCommittee}>Replay the committee</button></div>}
      {s.guess !== null && <p className="ph"><span className="ph-tag">PLACEHOLDER</span> "See your rep's record" link goes here.</p>}
    </>
  );
}
