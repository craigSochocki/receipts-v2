import { describe, expect, test } from 'vitest';
import { guard, type AllowList } from './guard';

// Placeholder views shaped like the real ask_* views; the real list comes from the D1 schema.
const VIEWS: AllowList = {
  ask_candidates: { columns: ['candidate_id', 'office', 'display_name', 'party', 'state'] },
  ask_member_marks: { columns: ['congress', 'candidate_id', 'mark', 'corporate_pac_kept_cents'] },
};

const passes = (sql: string) => {
  const result = guard(sql, VIEWS);
  if (!result.ok) throw new Error(`refused: ${result.reason}`);
  return result.sql;
};

const reason = (sql: string) => {
  const result = guard(sql, VIEWS);
  if (result.ok) throw new Error(`passed: ${result.sql}`);
  return result.reason;
};

describe('queries the ask box may run', () => {
  test('a join of two ask views passes with the row cap added', () => {
    const sql = `select c.display_name, m.mark from ask_candidates c
      join ask_member_marks as m on m.candidate_id = c.candidate_id where m.mark = 'Dirty'`;
    expect(passes(sql)).toBe(`${sql} LIMIT 500`);
  });

  test('a limit above the cap comes down to it, and a smaller one stays', () => {
    expect(passes('SELECT * FROM ask_candidates LIMIT 10000')).toBe('SELECT * FROM ask_candidates LIMIT 500');
    expect(passes('select * from ask_candidates limit 10 offset 20')).toBe('select * from ask_candidates limit 10 offset 20');
  });

  test('a trailing semicolon is dropped', () => {
    expect(passes('select state from ask_candidates;')).toBe('select state from ask_candidates LIMIT 500');
  });

  test('a WITH over the views, functions and subqueries pass', () => {
    passes(`with dirty as (select candidate_id from ask_member_marks where mark = 'Dirty')
      select party, count(*) as n, sum(corporate_pac_kept_cents) from ask_candidates
      where candidate_id in (select candidate_id from dirty) group by party order by n desc`);
    passes('select * from (select state, count(*) from ask_candidates group by state) as t');
    passes("select display_name from ask_candidates where display_name like 'o''%'");
  });

  test('the cap can be raised by one so the caller can tell when rows were cut', () => {
    expect(guard('select * from ask_candidates', VIEWS, 501)).toEqual({ ok: true, sql: 'select * from ask_candidates LIMIT 501' });
  });
});

describe('queries refused before D1 sees them', () => {
  test.each([
    ['DROP VIEW ask_candidates', 'must start with SELECT or WITH'],
    ['insert into ask_candidates values (1)', 'must start with SELECT or WITH'],
    ['PRAGMA table_list', 'must start with SELECT or WITH'],
    ["ATTACH DATABASE 'x' AS y", 'must start with SELECT or WITH'],
    ['select 1; drop table candidates', 'Only one statement'],
    ['select * from ask_candidates -- ; drop table candidates', 'Comments'],
    ['select * from ask_candidates /* hidden */', 'Comments'],
    ['select * from candidates', 'only read the ask views'],
    ['select * from loaded', 'only read the ask views'],
    ['select * from sqlite_master', "can't read sqlite_master"],
    ['select * from ask_candidates, contributions', 'only read the ask views'],
    ['select * from ask_candidates join loaded on 1', 'only read the ask views'],
    ['select * from (candidates)', 'only read the ask views'],
    ['select * from (select 1) as t, candidates', 'only read the ask views'],
    ['select * from main.ask_candidates', 'only read the ask views'],
    ['select * from ask_candidates where state in loaded', 'IN must be followed'],
    ['select * from pragma_table_info(\'candidates\')', 'only read the ask views'],
    ['select load_extension(\'x\')', "can't call load_extension()"],
    ['with recursive n(x) as (select 1 union all select x + 1 from n) select x from n', "can't use RECURSIVE"],
    ['with n as (select 1 as x union all select x + 1 from n) select count(*) from n', "can't read itself"],
    ['select * from ask_candidates limit (select 1)', 'LIMIT must be a plain number'],
    ['select * from ask_candidates limit 5, 10', 'LIMIT must be a plain number'],
    ['select "candidate_id" from ask_candidates', "can't use \""],
    ['select * from ask_candidates where state = \'MI', 'never closed'],
    ['select * from ask_candidates where (state = 1', 'never closed'],
    [`select '${'x'.repeat(4000)}' from ask_candidates`, 'longer than 4000'],
  ])('%s', (sql, why) => {
    expect(reason(sql)).toContain(why);
  });
});
