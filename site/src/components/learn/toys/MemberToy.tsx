// Be the member: step 20 (cast your vote) and 22 (the check, revealed against the published roll calls).
import { useEffect, useState } from 'react';
import { pass } from '../../../lib/learn-course/store';
import { loadScreen } from '../../../lib/data';
import type { VotesScreen } from '../../../lib/screens.generated';
import { loyaltyLine, partyLoyalty } from '../../../lib/learn-course/real-votes';
import { CHECK_ANSWER, CHECK_OPTIONS, START, type MemberState } from '../../../lib/learn-course/toys/member';
import { useToy } from '../useToy';
import Check from './Check';

function FromTheRecord() {
  const [line, setLine] = useState<string | null | 'loading'>('loading');
  useEffect(() => {
    loadScreen<VotesScreen>('votes.json')
      .then(({ screen }) => {
        const lines = partyLoyalty(screen.roll_calls);
        setLine(lines.length ? loyaltyLine(lines, screen.roll_calls.length) : null);
      })
      .catch(() => setLine(null));
  }, []);
  if (line === 'loading') return <p className="ph">Loading the roll calls…</p>;
  if (line === null) return <p className="ph"><span className="ph-tag">PLACEHOLDER</span> the reveal should come from real roll-call data.</p>;
  return <p className="why">{line}</p>;
}

export default function MemberToy({ step }: { step: number }) {
  const [s, set] = useToy<MemberState>('member', START);
  if (step === 20) {
    const cast = (vote: 0 | 1) => { set({ ...s, vote }); pass(20); };
    return (
      <>
        <p>Your bill is up. Your district wants it. Your party leaders and your biggest donors want you to vote no. How do you vote?</p>
        <div className="row">
          <button aria-pressed={s.vote === 1} onClick={() => cast(1)}>Vote yes</button>
          <button aria-pressed={s.vote === 0} onClick={() => cast(0)}>Vote no</button>
        </div>
        {s.vote !== null && (
          <>
            <p className="res">{s.vote === 1 ? 'You sided with your district. Your party is unhappy and donors give less next time.' : 'You sided with your party and donors. Voters back home are unhappy.'}</p>
            <p className="ph">Either way, something costs you. Keep scrolling.</p>
          </>
        )}
      </>
    );
  }
  return (
    <>
      <Check
        question="When district and party pull opposite ways, which usually wins?"
        options={CHECK_OPTIONS}
        answer={CHECK_ANSWER}
        guess={s.guess}
        onGuess={(guess) => { set({ ...s, guess }); pass(22); }}
        right="Most of the time members vote with their party."
        wrong="Most of the time members vote with their party."
      />
      {s.guess !== null && <FromTheRecord />}
    </>
  );
}
