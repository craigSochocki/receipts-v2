// The ask box runs SQL that an AI wrote, so nothing reaches D1 until this guard passes it.
// It accepts one read of the ask_* views and caps the rows. D1 can't open a read-only
// connection, so ask.ts also checks that the query wrote nothing.

export type AllowList = Readonly<Record<string, { readonly columns: readonly string[] }>>;
export type Guarded = { ok: true; sql: string } | { ok: false; reason: string };

export const ROW_CAP = 500;
const MAX_LENGTH = 4000;

const FORBIDDEN = new Set([
  'alter', 'analyze', 'attach', 'begin', 'commit', 'create', 'delete', 'detach', 'drop',
  'insert', 'into', 'pragma', 'recursive', 'reindex', 'release', 'returning', 'rollback',
  'savepoint', 'trigger', 'update', 'vacuum', 'values',
]);

const KEYWORDS = new Set([
  'all', 'and', 'as', 'asc', 'between', 'by', 'case', 'cast', 'collate', 'cross', 'desc',
  'distinct', 'else', 'end', 'escape', 'except', 'exists', 'false', 'filter', 'first', 'from',
  'glob', 'group', 'having', 'in', 'inner', 'intersect', 'is', 'join', 'last', 'left', 'like',
  'limit', 'natural', 'not', 'null', 'nulls', 'offset', 'on', 'or', 'order', 'outer', 'over',
  'partition', 'right', 'select', 'then', 'true', 'union', 'using', 'when', 'where', 'with',
]);

const FUNCTIONS = new Set([
  'abs', 'avg', 'coalesce', 'count', 'date', 'datetime', 'dense_rank', 'first_value',
  'group_concat', 'ifnull', 'iif', 'instr', 'julianday', 'lag', 'last_value', 'lead', 'length',
  'lower', 'ltrim', 'max', 'min', 'ntile', 'nullif', 'percent_rank', 'printf', 'rank', 'replace',
  'round', 'row_number', 'rtrim', 'strftime', 'substr', 'substring', 'sum', 'total', 'trim',
  'upper',
]);

// Clauses that end a FROM list, so a comma after them no longer introduces a table.
const AFTER_FROM = new Set([
  'select', 'where', 'group', 'having', 'order', 'limit', 'union', 'intersect', 'except',
]);

type Token = { kind: 'word' | 'string' | 'number' | 'op'; text: string; start: number; end: number };

class Refused extends Error {}

const OPERATORS = ['<=', '>=', '<>', '!=', '==', '||', '(', ')', ',', '.', '*', '+', '-', '/', '%',
  '=', '<', '>', ';'];

function tokenize(sql: string): Token[] {
  const tokens: Token[] = [];
  let at = 0;
  while (at < sql.length) {
    const rest = sql.slice(at);
    const space = /^\s+/.exec(rest);
    if (space) {
      at += space[0].length;
      continue;
    }
    if (rest.startsWith('--') || rest.startsWith('/*')) throw new Refused('Comments are not allowed.');
    const word = /^[A-Za-z_][A-Za-z0-9_]*/.exec(rest);
    const number = /^\d+(\.\d+)?/.exec(rest);
    const string = /^'(?:[^']|'')*'/.exec(rest);
    const operator = OPERATORS.find((op) => rest.startsWith(op));
    const [kind, text] = word ? ['word', word[0]] as const
      : number ? ['number', number[0]] as const
      : string ? ['string', string[0]] as const
      : operator ? ['op', operator] as const
      : rest.startsWith("'") ? refuse('A quote is never closed.')
      : refuse(`The query can't use ${rest[0]}.`);
    tokens.push({ kind, text, start: at, end: at + text.length });
    at += text.length;
  }
  return tokens;
}

function refuse(reason: string): never {
  throw new Refused(reason);
}

const lower = (token: Token | undefined) => (token?.kind === 'word' ? token.text.toLowerCase() : token?.text);

function withoutTrailingSemicolon(tokens: Token[]): Token[] {
  const last = tokens.length - 1;
  const body = tokens[last]?.text === ';' ? tokens.slice(0, last) : tokens;
  if (body.some((token) => token.text === ';')) refuse('Only one statement is allowed.');
  return body;
}

function checkWords(tokens: Token[]): void {
  for (const token of tokens) {
    const name = lower(token) ?? '';
    if (token.kind !== 'word') continue;
    if (FORBIDDEN.has(name)) refuse(`The query can't use ${name.toUpperCase()}.`);
    if (name.startsWith('sqlite_')) refuse(`The query can't read ${token.text}.`);
  }
}

function closingParen(tokens: Token[], open: number): number {
  let depth = 0;
  for (let i = open; i < tokens.length; i += 1) {
    if (tokens[i].text === '(') depth += 1;
    if (tokens[i].text === ')') depth -= 1;
    if (depth === 0) return i;
  }
  return refuse('A parenthesis is opened that is never closed.');
}

// Reads `WITH name AS (...), name AS (...)`. SQLite runs a CTE that names itself as a
// recursive one even without RECURSIVE, so no body may name its own CTE or a later one.
function cteNames(tokens: Token[]): Set<string> {
  if (lower(tokens[0]) !== 'with') return new Set();
  const ctes: { name: string; body: Token[] }[] = [];
  let at = 1;
  for (;;) {
    const [name, as, open] = [tokens[at], tokens[at + 1], tokens[at + 2]];
    if (name?.kind !== 'word' || lower(as) !== 'as' || open?.text !== '(') {
      refuse('WITH must be written as WITH name AS (SELECT ...).');
    }
    const close = closingParen(tokens, at + 2);
    ctes.push({ name: name.text.toLowerCase(), body: tokens.slice(at + 3, close) });
    at = close + 1;
    if (tokens[at]?.text !== ',') break;
    at += 1;
  }
  ctes.forEach(({ name, body }, i) => {
    const notYet = new Set(ctes.slice(i).map((cte) => cte.name));
    if (body.some((token) => notYet.has(lower(token) ?? ''))) {
      refuse(`${name} can't read itself or a later part of the WITH.`);
    }
  });
  return new Set(ctes.map((cte) => cte.name));
}

// Walks the tokens with a stack of clauses, one per parenthesis, to find every place a
// table can be named: after FROM or JOIN, after a comma in a FROM list, or just inside a
// parenthesis that itself stands where a table goes.
function checkNames(tokens: Token[], tables: Set<string>): void {
  const frames: { clause: string | null; openedAt: number | null }[] = [{ clause: null, openedAt: null }];
  const frame = () => frames[frames.length - 1];
  const tablePosition = (i: number) => {
    const before = lower(tokens[i - 1]);
    if (before === 'from' || before === 'join') return true;
    if (before === ',') return frame().clause === 'from';
    return before === '(' && frame().openedAt === i - 1;
  };

  tokens.forEach((token, i) => {
    const name = lower(token) ?? '';
    const next = tokens[i + 1]?.text;
    if (token.text === '(') {
      const atTable = tablePosition(i);
      frames.push({ clause: atTable ? 'from' : null, openedAt: atTable ? i : null });
      return;
    }
    if (token.text === ')') {
      if (frames.length === 1) refuse('A parenthesis is closed that was never opened.');
      frames.pop();
      return;
    }
    if (token.kind !== 'word') return;

    const subquery = name === 'select' || name === 'with';
    if (tablePosition(i) && !subquery) {
      if (!tables.has(name)) refuse(`The query can only read the ask views, not ${token.text}.`);
      if (next === '.' || next === '(') refuse(`The query can only read the ask views, not ${token.text}${next}.`);
    }
    if (name === 'in' && next !== '(') refuse('IN must be followed by a list in parentheses.');
    if (next === '(' && !KEYWORDS.has(name) && !FUNCTIONS.has(name)) {
      refuse(`The query can't call ${token.text}().`);
    }
    if (name === 'from') frame().clause = 'from';
    else if (AFTER_FROM.has(name)) frame().clause = name;
  });
  if (frames.length !== 1) refuse('A parenthesis is opened that is never closed.');
}

function capRows(sql: string, tokens: Token[], cap: number): string {
  let depth = 0;
  const limits: number[] = [];
  tokens.forEach((token, i) => {
    if (token.text === '(') depth += 1;
    if (token.text === ')') depth -= 1;
    if (depth === 0 && lower(token) === 'limit') limits.push(i);
  });
  const end = tokens[tokens.length - 1].end;
  if (limits.length === 0) return `${sql.slice(0, end)} LIMIT ${cap}`;
  if (limits.length > 1) refuse('Only one LIMIT is allowed.');

  const at = limits[0];
  const count = tokens[at + 1];
  const tail = tokens.slice(at + 2).map((token) => lower(token));
  const plainTail = tail.length === 0 || (tail.length === 2 && tail[0] === 'offset' && /^\d+$/.test(tail[1] ?? ''));
  if (count?.kind !== 'number' || !/^\d+$/.test(count.text) || !plainTail) {
    refuse('LIMIT must be a plain number.');
  }
  const rows = Math.min(Number(count.text), cap);
  return `${sql.slice(0, count.start)}${rows}${sql.slice(count.end, end)}`;
}

export function guard(sql: string, views: AllowList, cap = ROW_CAP): Guarded {
  try {
    if (sql.length > MAX_LENGTH) refuse(`The query is longer than ${MAX_LENGTH} characters.`);
    const tokens = withoutTrailingSemicolon(tokenize(sql));
    const first = lower(tokens[0]);
    if (first !== 'select' && first !== 'with') refuse('The query must start with SELECT or WITH.');

    checkWords(tokens);
    const tables = new Set([...Object.keys(views).map((view) => view.toLowerCase()), ...cteNames(tokens)]);
    checkNames(tokens, tables);
    return { ok: true, sql: capRows(sql, tokens, cap) };
  } catch (error) {
    if (error instanceof Refused) return { ok: false, reason: error.message };
    throw error;
  }
}
