// A row of toggle buttons for one choice.
interface Props<T extends string> {
  value: T | null;
  options: [T, string][];
  onPick: (value: T) => void;
}

export default function Picks<T extends string>({ value, options, onPick }: Props<T>) {
  return (
    <div className="row">
      {options.map(([v, label]) => <button key={v} aria-pressed={value === v} onClick={() => onPick(v)}>{label}</button>)}
    </div>
  );
}
