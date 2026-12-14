// Level 4: cloture (1041), suspension (1042), motion to table (1043), motion to recommit (1044), check (1046).
import { START, CHECK_ANSWER, CHECK_OPTIONS, clotureYes, suspensionResult, type Level4State } from '../../../lib/learn-course/toys/level4';
import { useToy } from '../useToy';
import Check from './Check';
import MotionRecord from './MotionRecord';

function Picks<T extends string>({ value, options, onPick }: { value: T | null; options: [T, string][]; onPick: (v: T) => void }) {
  return <div className="row">{options.map(([v, label]) => <button key={v} aria-pressed={value === v} onClick={() => onPick(v)}>{label}</button>)}</div>;
}

export default function Level4Toy({ step }: { step: number }) {
  const [s, set] = useToy<Level4State>('level4', START);

  if (step === 1041) {
    const y = clotureYes(s), c = s.cloture;
    return (
      <>
        <p>Your bill reaches the <span className="sen">Senate</span>. Before the real vote, senators can keep debating to stall it. Ending debate takes cloture: three out of five, here 6 of 9.</p>
        <p>{y} senators back ending debate. One more wants a change first.</p>
        <div className="row">
          <button aria-pressed={c.changed} onClick={() => set({ ...s, cloture: { changed: !c.changed, called: false } })}>{c.changed ? 'Undo the change' : 'Make the change'}</button>
          <button className="main" onClick={() => set({ ...s, cloture: { ...c, called: true } })}>Call the cloture vote</button>
        </div>
        <p className="res">{c.called && (y >= 6 ? `Cloture passes, ${y} to ${9 - y}. Debate ends, and the final vote needs only 5. Keep scrolling.` : `${y} to ${9 - y}. A majority, but short of 6. Debate goes on and your bill stalls.`)}</p>
        <MotionRecord motion="cloture" />
      </>
    );
  }

  if (step === 1042) {
    const su = s.suspension;
    return (
      <>
        <p>Suspension is a fast track. It needs no slot, but it takes two-thirds, here 6 of 9, and no one can change the bill.</p>
        <p>You have one slot left and two bills. Pick a path for each.</p>
        {([['a', 'Highway repairs', 5], ['b', 'Post office name', 9]] as const).map(([k, name, y]) => (
          <div key={k}>
            <p style={{ margin: '10px 0 0' }}><b>{name}</b> <span className="ph">{y} of 9 support it</span></p>
            <Picks value={su[k]} options={[['fast', 'Fast track'], ['slot', 'Use the slot']]} onPick={(v) => set({ ...s, suspension: { ...su, [k]: v, run: false } })} />
          </div>
        ))}
        <div className="row"><button className="main" onClick={() => set({ ...s, suspension: { ...su, run: true } })}>Run the week</button></div>
        <p className="res">{suspensionResult(s)}</p>
        <MotionRecord motion="suspension" />
      </>
    );
  }

  if (step === 1043) {
    return (
      <>
        <p>The other party offers a change that cuts your bill's money in half. Three of your own members like the cut.</p>
        <p>You can let it come to a straight vote, or move to table it: a vote to set it aside without voting on the cut itself.</p>
        <Picks value={s.table} options={[['up', 'Straight vote on the cut'], ['tab', 'Move to table']]} onPick={(table) => set({ ...s, table })} />
        <p className="res">
          {s.table === 'up' && 'The cut passes, 5 to 4. Three of your members voted for it.'}
          {s.table === 'tab' && 'Tabled, 7 to 2. Those three voted to table, which they can call a vote on procedure, not on the cut. Keep scrolling.'}
        </p>
        <MotionRecord motion="table" />
      </>
    );
  }

  if (step === 1044) {
    return (
      <>
        <p>Just before the final vote, the other party moves to recommit: send your bill back to committee. Its title is written to sound good back home.</p>
        <p>Your district likes the sound of it. Your party says vote no and pass the bill.</p>
        <Picks value={s.recommit} options={[['1', 'Vote yes, send it back'], ['0', 'Vote no, keep it moving']]} onPick={(recommit) => set({ ...s, recommit })} />
        <p className="res">
          {s.recommit === '1' && 'You sided with your district. Your party is unhappy, and the bill may stall.'}
          {s.recommit === '0' && 'You sided with your party. A campaign ad may say you voted against something that sounded good. Keep scrolling.'}
        </p>
        <MotionRecord motion="recommit" />
      </>
    );
  }

  return (
    <Check question="A bill has 55 of 100 votes in the Senate. Does it pass?" options={CHECK_OPTIONS} answer={CHECK_ANSWER} guess={s.guess}
      onGuess={(guess) => set({ ...s, guess })} right="A majority can pass a bill, but ending debate usually takes 60 first."
      wrong="A majority can pass a bill, but ending debate usually takes 60 first." repLink={false} />
  );
}
