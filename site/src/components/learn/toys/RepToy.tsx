// Find your rep (step 105). The lookup is a PLACEHOLDER; see lib/learn-course/toys/rep.ts.
import { useState } from 'react';
import { pass } from '../../../lib/learn-course/store';
import { START, foundLine, isZip, lookUp, type RepState } from '../../../lib/learn-course/toys/rep';
import { useToy } from '../useToy';

export default function RepToy() {
  const [s, set] = useToy<RepState>('rep', START);
  const [typed, setTyped] = useState(s.zip ?? '');
  const [warn, setWarn] = useState('');
  const light = () => {
    if (!isZip(typed)) return setWarn('Type a 5-digit zip code.');
    setWarn('');
    set(lookUp(typed));
    pass(105);
  };
  return (
    <>
      <p>Where do you live? Your House rep and your two senators will light up and stay with you the whole way down.</p>
      <div className="row">
        <input className="zip" inputMode="numeric" maxLength={5} placeholder="Zip code" aria-label="Zip code" value={typed}
          onChange={(e) => setTyped(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && light()} />
        <button className="main" onClick={light}>Light up my rep</button>
      </div>
      <p className="ph"><span className="ph-tag">PLACEHOLDER</span> Any 5-digit zip lights a sample House dot; your state comes from a rough zip lookup. The real page looks up your rep and senators, and also offers "Use my location".</p>
      <p className="res" aria-live="polite">{warn || foundLine(s)}</p>
    </>
  );
}
