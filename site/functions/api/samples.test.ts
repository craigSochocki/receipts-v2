import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import { describe, expect, test } from 'vitest';
import { guard, ROW_CAP } from './guard';
import VIEWS from './views.json';

// The ask box's sample questions are answered by the nightly pipeline in DuckDB
// (pipeline/dbt/models/screens/ask_samples.sql). Their queries must also pass the guard and run
// on D1's views unchanged, so the query shown under a sample is one Share can rerun.
const SEED = new URL('../../../pipeline/dbt/seeds/ask_sample_questions.csv', import.meta.url);
const SCHEMA = readFileSync(new URL('../../../pipeline/d1/schema.sql', import.meta.url), 'utf8');

// Enough CSV for the seed: a header, quoted fields with doubled quotes, one record per line.
function parseCsv(text: string): Record<string, string>[] {
  const records = text.trimEnd().split('\n').map((line) => {
    const fields: string[] = [];
    let field = '';
    let quoted = false;
    for (let i = 0; i < line.length; i += 1) {
      const char = line[i];
      if (quoted && char === '"' && line[i + 1] === '"') { field += '"'; i += 1; }
      else if (char === '"') quoted = !quoted;
      else if (char === ',' && !quoted) { fields.push(field); field = ''; }
      else field += char;
    }
    fields.push(field);
    return fields;
  });
  const [header, ...rows] = records;
  return rows.map((row) => Object.fromEntries(header.map((name, i) => [name, row[i]])));
}

const samples = parseCsv(readFileSync(SEED, 'utf8'));

describe('sample questions', () => {
  test('there are six to ten, numbered in order', () => {
    expect(samples.length >= 6 && samples.length <= 10).toBe(true);
    expect(samples.map((sample) => sample.position).join()).toBe(samples.map((_, i) => String(i + 1)).join());
  });

  test.each(samples.map((sample) => [sample.question, sample.query]))('%s passes the guard as written', (_question, query) => {
    const checked = guard(query, VIEWS);
    expect(checked.ok).toBe(true);
    // Its own LIMIT, within the cap, so the guard runs what the pipeline ran.
    const limit = /LIMIT (\d+)$/.exec(query);
    expect(limit !== null && Number(limit[1]) <= ROW_CAP).toBe(true);
  });

  test.each(samples.map((sample) => [sample.question, sample.query]))('%s runs on the D1 views', (_question, query) => {
    const db = new DatabaseSync(':memory:');
    db.exec(SCHEMA);
    db.exec('pragma query_only = on');
    expect(Array.isArray(db.prepare(query).all())).toBe(true);
  });
});
