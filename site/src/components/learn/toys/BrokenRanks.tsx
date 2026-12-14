// Step 17, from the record: the closest vote in the latest published roll calls where members voted
// against most of their party. If the file cannot load, the step keeps its PLACEHOLDER line.
import { useEffect, useState } from 'react';
import { loadScreen } from '../../../lib/data';
import type { VotesScreen } from '../../../lib/screens.generated';
import { closestBrokenRanks, crossingLine, type BrokenRanks as Found } from '../../../lib/learn-course/real-votes';

const CHAMBER: Record<string, string> = { H: 'House', S: 'Senate' };

export default function BrokenRanks() {
  const [found, setFound] = useState<Found | null | 'loading' | 'none'>('loading');
  useEffect(() => {
    loadScreen<VotesScreen>('votes.json')
      .then(({ screen }) => setFound(closestBrokenRanks(screen.roll_calls) ?? 'none'))
      .catch(() => setFound(null));
  }, []);

  if (found === 'loading') return <p className="ph">Loading the roll calls…</p>;
  if (found === null || found === 'none') {
    return <p className="ph"><span className="ph-tag">PLACEHOLDER</span> a close real vote where a few members broke ranks, from both parties' history.</p>;
  }
  const v = found.vote;
  const what = [v.legis_num, v.description].filter(Boolean).join(': ');
  return (
    <div className="why">
      <p><b>{CHAMBER[v.chamber] ?? v.chamber}, {v.vote_date}.</b> {v.question}{what ? ` (${what})` : ''}{v.result ? `: ${v.result}` : ''}, {v.yea} to {v.nay}.</p>
      <p>{found.crossings.map(crossingLine).join('; ')}.</p>
      <p className="ph">The closest vote in the latest published roll calls where the two parties split and someone crossed. <a href={v.source_url}>The official vote record</a></p>
    </div>
  );
}
