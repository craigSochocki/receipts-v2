import rosterJson from '../../../docs/roster.json';
import { rosterSchema } from '../lib/schemas';

export function GET() {
  const roster = rosterSchema.parse(rosterJson);
  return new Response(JSON.stringify(roster), {
    headers: { 'Content-Type': 'application/json' },
  });
}
