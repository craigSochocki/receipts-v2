// A level 2-7 toy: one choice and what it led to, or the level's check.
import { CHOICES, LEVEL_CHECKS, type ChoiceState } from '../../../lib/learn-course/toys/choice';
import { useToy } from '../useToy';
import Check from './Check';

export default function ChoiceToy({ step }: { step: number }) {
  const [s, set] = useToy<ChoiceState>('choice', {});
  const check = LEVEL_CHECKS[step];
  if (check) {
    const key = `c${step}`;
    return (
      <Check question={check.q} options={check.options} answer={check.answer} guess={s[key] ?? null}
        onGuess={(guess) => set({ ...s, [key]: guess })} right={check.why} wrong={check.why} repLink={false} />
    );
  }
  const toy = CHOICES[step];
  if (!toy) return null;
  const picked = s[String(step)];
  return (
    <>
      <p>{toy.q}</p>
      <div className="row">
        {toy.options.map(([label], i) => (
          <button key={label} aria-pressed={picked === i} onClick={() => set({ ...s, [String(step)]: i })}>{label}</button>
        ))}
      </div>
      {picked !== undefined && <p className="res" aria-live="polite">{toy.options[picked][1]}</p>}
    </>
  );
}
