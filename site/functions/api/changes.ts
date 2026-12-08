// What moved between a frozen share and the same query on today's snapshot. Rows are matched by
// their text columns (names, IDs, parties); a number that differs between matched rows is a
// changed figure, named by its row and column.

import type { Row } from './records';

export interface Changed {
  row: Row;
  column: string;
  was: number;
  now: number;
}

export interface Changes {
  changed: Changed[];
  added: number;
  removed: number;
}

export function changes(columns: string[], was: Row[], now: Row[]): Changes {
  const isFigure = (column: string) => [...was, ...now].some((row) => typeof row[column] === 'number');
  const figures = columns.filter(isFigure);
  const keys = columns.filter((column) => !figures.includes(column));
  const keyOf = (row: Row) => JSON.stringify(keys.map((column) => row[column]));
  const rowKey = (row: Row) => Object.fromEntries(keys.map((column) => [column, row[column]]));

  const today = new Map(now.map((row) => [keyOf(row), row]));
  const before = new Set(was.map(keyOf));
  const changed: Changed[] = [];
  for (const row of was) {
    const match = today.get(keyOf(row));
    if (match === undefined) continue;
    for (const column of figures) {
      if (match[column] !== row[column]) {
        changed.push({ row: rowKey(row), column, was: row[column] as number, now: match[column] as number });
      }
    }
  }
  return {
    changed,
    added: now.filter((row) => !before.has(keyOf(row))).length,
    removed: was.filter((row) => !today.has(keyOf(row))).length,
  };
}
