// Weigh a reform: step 703 (read both cases, then predict) and 705 (the check).
import { CHECK_ANSWER, CHECK_OPTIONS, REFORMS, START, type ReformState } from '../../../lib/learn-course/toys/reform';
import { useToy } from '../useToy';
import Check from './Check';
import Picks from './Picks';

export default function ReformToy({ step }: { step: number }) {
  const [s, set] = useToy<ReformState>('reform', START);
  if (step === 705) {
    return (
      <Check question="Is there one reform everyone agrees would fix it?" options={CHECK_OPTIONS} answer={CHECK_ANSWER} guess={s.guess}
        onGuess={(guess) => set({ ...s, guess })} right="Every reform trades one problem for another, and the evidence is argued."
        wrong="Every reform trades one problem for another, and the evidence is argued." />
    );
  }
  const picked = REFORMS.find((r) => r.id === s.reform);
  return (
    <>
      <p>Pick one reform people propose. Read the case for and against, then predict.</p>
      <Picks value={s.reform} options={REFORMS.map((r) => [r.id, r.name])} onPick={(reform) => set({ ...s, reform, prediction: null })} />
      {picked && (
        <>
          <div className="why"><b>Supporters say:</b> {picked.pro}<br /><b>Critics say:</b> {picked.con}</div>
          <p>Would it change who wins seats?</p>
          <Picks value={s.prediction} options={[['y', 'A lot'], ['s', 'Some'], ['n', 'Not much']]} onPick={(prediction) => set({ ...s, prediction })} />
        </>
      )}
      {s.prediction && <p className="res">Noted. The reveal goes here: what studies of places that tried it found.</p>}
      <p className="ph"><span className="ph-tag">PLACEHOLDER</span> The case for and against is a draft that needs sourcing, and the evidence, with sources, is still to come.</p>
    </>
  );
}
