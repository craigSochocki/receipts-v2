// Who handles it?: step 603 (sort six things by level of government) and 605 (the check).
import { CHECK_ANSWER, CHECK_OPTIONS, ITEMS, LEVEL_NAMES, START, done, rightCount, type HomeState } from '../../../lib/learn-course/toys/home';
import { useToy } from '../useToy';
import Check from './Check';
import Picks from './Picks';

export default function HomeToy({ step }: { step: number }) {
  const [s, set] = useToy<HomeState>('home', START);
  if (step === 605) {
    return (
      <Check question="Who runs most public schools?" options={CHECK_OPTIONS} answer={CHECK_ANSWER} guess={s.guess}
        onGuess={(guess) => set({ ...s, guess })} right="States and local boards run most schools; federal money is a small share."
        wrong="States and local boards run most schools; federal money is a small share." />
    );
  }
  const finished = done(s);
  return (
    <>
      <p>Sort each one to the level of government that mostly handles it. Local means your city, county or school board.</p>
      {ITEMS.map((item, i) => (
        <div key={item.name}>
          <p style={{ margin: '10px 0 0' }}><b>{item.name}</b>{finished && <span className="ph"> {s.sorted[i] === item.level ? 'Right' : `It's ${item.level}`}</span>}</p>
          <Picks value={s.sorted[i] ?? null} options={LEVEL_NAMES} onPick={(level) => set({ ...s, sorted: { ...s.sorted, [i]: level } })} />
        </div>
      ))}
      {finished && <p className="res">{rightCount(s)} of 6 right. Elections are run by states and counties, even for president. Keep scrolling.</p>}
    </>
  );
}
