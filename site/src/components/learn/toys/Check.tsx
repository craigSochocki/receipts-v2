// Predict, then reveal: one guess, the answer and why, an optional replay, and the rep-record link to come.
interface Props {
  question: string;
  options: string[];
  answer: number;
  guess: number | null;
  onGuess: (guess: number) => void;
  right: string;
  wrong: string;
  replay?: { label: string; run: () => void };
  repLink?: boolean;
}

export default function Check({ question, options, answer, guess, onGuess, right, wrong, replay, repLink = true }: Props) {
  return (
    <>
      <p>{question}</p>
      <div className="picks">
        {options.map((option, i) => (
          <button key={option} aria-pressed={guess === i} onClick={() => onGuess(i)}>{option}</button>
        ))}
      </div>
      {guess !== null && <p className="res" aria-live="polite">{guess === answer ? `Right. ${right}` : `Not quite. ${wrong}`}</p>}
      {guess !== null && guess !== answer && replay && <div className="row"><button onClick={replay.run}>{replay.label}</button></div>}
      {guess !== null && repLink && <p className="ph"><span className="ph-tag">PLACEHOLDER</span> "See your rep's record" link goes here.</p>}
    </>
  );
}
