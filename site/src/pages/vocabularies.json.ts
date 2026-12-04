import vocabulariesJson from '../../../docs/vocabularies.json';
import { vocabulariesSchema } from '../lib/schemas';

export function GET() {
  const vocabularies = vocabulariesSchema.parse(vocabulariesJson);
  return new Response(JSON.stringify(vocabularies), {
    headers: { 'Content-Type': 'application/json' },
  });
}
