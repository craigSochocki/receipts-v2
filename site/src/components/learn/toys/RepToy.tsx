// Find your rep (step 105). A ZIP that spans districts asks which one; see lib/learn-course/toys/rep.ts.
import { useEffect, useState } from 'react';
import { loadHouse } from '../../../lib/learn-course/record';
import { pass } from '../../../lib/learn-course/store';
import { START, choiceLabel, findDistricts, foundLine, pickDistrict, type RepState } from '../../../lib/learn-course/toys/rep';
import type { SeatLine } from '../../../lib/screens.generated';
import { isZip } from '../../../lib/zip-lookup';
import { useToy } from '../useToy';

interface Split { zip: string; districts: string[]; house: SeatLine[] }

export default function RepToy() {
  const [s, set] = useToy<RepState>('rep', START);
  const [typed, setTyped] = useState(s.zip ?? '');
  const [warn, setWarn] = useState('');
  const [busy, setBusy] = useState(false);
  const [stuck, setStuck] = useState(false);
  const [split, setSplit] = useState<Split | null>(null);

  // Seats change hands and move in the seating order, so a saved pick is looked up again.
  useEffect(() => {
    const { zip, district } = s;
    if (!zip || !district) return;
    loadHouse().then((house) => set(pickDistrict(house, zip, district))).catch(() => {});
  }, []);

  const choose = (house: SeatLine[], zip: string, district: string) => {
    set(pickDistrict(house, zip, district));
    setSplit(null);
    pass(105);
  };
  const light = async () => {
    const zip = typed.trim();
    setSplit(null);
    setStuck(false);
    setWarn('');
    set(START);
    if (!isZip(zip)) return setWarn('Type a 5-digit zip code.');
    setBusy(true);
    try {
      const [districts, house] = await Promise.all([findDistricts(zip), loadHouse()]);
      if (districts.length === 0) {
        setWarn(`We couldn’t place ${zip} in a House district. Some zip codes, like PO boxes, aren’t on the Census map. Try one nearby.`);
        setStuck(true);
      } else if (districts.length > 1) setSplit({ zip, districts, house });
      else choose(house, zip, districts[0]);
    } catch {
      setWarn('The lookup didn’t load. Check your connection and try again.');
      setStuck(true);
    } finally {
      setBusy(false);
    }
  };
  return (
    <>
      <p>Where do you live? Your House rep and your two senators will light up and stay with you the whole way down.</p>
      <div className="row">
        <input className="zip" inputMode="numeric" autoComplete="postal-code" maxLength={5} placeholder="Zip code" aria-label="Zip code" value={typed}
          onChange={(e) => setTyped(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && !busy && void light()} />
        <button className="main" disabled={busy} onClick={() => void light()}>Light up my rep</button>
      </div>
      <p className="res" aria-live="polite">
        {busy ? 'Looking up your district…' : split ? `${split.zip} spans ${split.districts.length} House districts. Pick the one you live in.` : warn || foundLine(s)}
      </p>
      {split && (
        <div className="picks">
          {split.districts.map((district) => (
            <button key={district} onClick={() => choose(split.house, split.zip, district)}>{choiceLabel(split.house, district)}</button>
          ))}
        </div>
      )}
      {stuck && <button onClick={() => { setStuck(false); setWarn('No rep lit. Keep scrolling.'); pass(105); }}>Skip for now</button>}
      {s.repIdx !== null && s.district && (
        <p className="xs mut">Dots run in our seat chart’s order, grouped by party. Members of the House have no assigned seats.</p>
      )}
    </>
  );
}
