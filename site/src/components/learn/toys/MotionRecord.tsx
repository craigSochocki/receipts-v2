// Under a Level 4 motion: the newest published roll call on that motion, from votes.json. If the file
// cannot load or holds none, a PLACEHOLDER line says what will go here.
import { useEffect, useState } from 'react';
import { loadVotes } from '../../../lib/learn-course/record';
import type { RollCallLine } from '../../../lib/screens.generated';
import { newestMotion, type Motion } from '../../../lib/learn-course/real-votes';

const CHAMBER: Record<string, string> = { H: 'House', S: 'Senate' };

export default function MotionRecord({ motion }: { motion: Motion }) {
  const [vote, setVote] = useState<RollCallLine | null | 'loading'>('loading');
  useEffect(() => {
    loadVotes().then((rolls) => setVote(newestMotion(rolls, motion))).catch(() => setVote(null));
  }, [motion]);
  if (vote === 'loading') return null;
  if (vote === null) return <p className="ph"><span className="ph-tag">PLACEHOLDER</span> the newest real roll call on this motion goes here.</p>;
  const what = [vote.legis_num, vote.description].filter(Boolean).join(': ');
  return (
    <div className="why">
      <p><b>From the record: {CHAMBER[vote.chamber] ?? vote.chamber}, {vote.vote_date}.</b> {vote.question}{what ? ` (${what})` : ''}{vote.result ? `: ${vote.result}` : ''}, {vote.yea} to {vote.nay}.</p>
      <p className="ph">The newest roll call on this motion in the latest published record. <a href={vote.source_url}>The official vote record</a></p>
    </div>
  );
}
