// One play step's island. Each toy step on /learn hydrates its own copy when it scrolls into view; this
// picks the toy by name. Toys not ported yet show a labeled stub and do not hold back the scroll.
import BillToy from './toys/BillToy';
import RepToy from './toys/RepToy';
import SpeakerToy from './toys/SpeakerToy';

interface Props {
  toy: string;
  step: number;
}

export default function LearnToy({ toy, step }: Props) {
  if (toy === 'bill') return <BillToy step={step} />;
  if (toy === 'rep') return <RepToy />;
  if (toy === 'speaker') return <SpeakerToy step={step} />;
  return (
    <p className="ph">
      <span className="ph-tag">PLACEHOLDER</span> The “{toy}” toy is being ported from the prototype; it lands in its own change.
    </p>
  );
}
