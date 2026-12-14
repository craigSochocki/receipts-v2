// One play step's island. Each toy step on /learn hydrates its own copy when it scrolls into view; this
// picks the toy by name. Toys not ported yet show a labeled stub and do not hold back the scroll.
import BillToy from './toys/BillToy';
import RepToy from './toys/RepToy';
import SpeakerToy from './toys/SpeakerToy';
import WhipToy from './toys/WhipToy';
import MemberToy from './toys/MemberToy';
import DollarToy from './toys/DollarToy';
import FloorToy from './toys/FloorToy';
import ChoiceToy from './toys/ChoiceToy';
import Level4Toy from './toys/Level4Toy';
import BrokenRanks from './toys/BrokenRanks';
import RunToy from './toys/RunToy';
import PathsToy from './toys/PathsToy';
import BudgetToy from './toys/BudgetToy';
import VetoToy from './toys/VetoToy';
import HomeToy from './toys/HomeToy';
import ReformToy from './toys/ReformToy';

interface Props {
  toy: string;
  step: number;
}

export default function LearnToy({ toy, step }: Props) {
  if (toy === 'bill') return <BillToy step={step} />;
  if (toy === 'rep') return <RepToy />;
  if (toy === 'speaker') return <SpeakerToy step={step} />;
  if (toy === 'whip') return <WhipToy step={step} />;
  if (toy === 'member') return <MemberToy step={step} />;
  if (toy === 'dollar') return <DollarToy step={step} />;
  if (toy === 'floor') return <FloorToy step={step} />;
  if (toy === 'choice') return <ChoiceToy step={step} />;
  if (toy === 'level4') return <Level4Toy step={step} />;
  if (toy === 'broken-ranks') return <BrokenRanks />;
  if (toy === 'run') return <RunToy step={step} />;
  if (toy === 'paths') return <PathsToy step={step} />;
  if (toy === 'budget') return <BudgetToy step={step} />;
  if (toy === 'veto') return <VetoToy step={step} />;
  if (toy === 'levels') return <HomeToy step={step} />;
  if (toy === 'reform') return <ReformToy step={step} />;
  return (
    <p className="ph">
      <span className="ph-tag">PLACEHOLDER</span> The “{toy}” toy is being ported from the prototype; it lands in its own change.
    </p>
  );
}
