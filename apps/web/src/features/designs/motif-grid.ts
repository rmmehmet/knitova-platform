/** Rows of a motif, first knitted first. Each character is a colour position in hexadecimal. */
export type Rows = readonly string[];

export type Cell = { row: number; stitch: number };

export type History = {
  past: readonly Rows[];
  rows: Rows;
  future: readonly Rows[];
  /** The stroke being drawn has its undo step already. */
  open: boolean;
};

const MAX_STEPS = 200;

/** Colour a straight line of stitches. A fast pointer skips stitches, a line does not. */
export function paint(rows: Rows, from: Cell, to: Cell, color: number): Rows {
  const character = color.toString(16);
  const steps = Math.max(Math.abs(to.row - from.row), Math.abs(to.stitch - from.stitch), 1);
  const next = [...rows];
  let changed = false;
  for (let step = 0; step <= steps; step++) {
    const row = Math.round(from.row + ((to.row - from.row) * step) / steps);
    const stitch = Math.round(from.stitch + ((to.stitch - from.stitch) * step) / steps);
    const old = next[row]?.[stitch];
    if (old === undefined || old === character) continue;
    next[row] = next[row].slice(0, stitch) + character + next[row].slice(stitch + 1);
    changed = true;
  }
  return changed ? next : rows;
}

/** Colour all stitches that touch this one and have its colour. */
export function fill(rows: Rows, start: Cell, color: number): Rows {
  const character = color.toString(16);
  const old = rows[start.row]?.[start.stitch];
  if (old === undefined || old === character) return rows;
  const cells = rows.map((row) => [...row]);
  const waiting: [number, number][] = [[start.row, start.stitch]];
  while (waiting.length > 0) {
    const [row, stitch] = waiting.pop()!;
    if (cells[row]?.[stitch] !== old) continue;
    cells[row][stitch] = character;
    waiting.push([row - 1, stitch], [row + 1, stitch], [row, stitch - 1], [row, stitch + 1]);
  }
  return cells.map((row) => row.join(""));
}

export const startHistory = (rows: Rows): History => ({ past: [], rows, future: [], open: false });

/** Changes until `endStroke` are undone together. */
export function change(history: History, rows: Rows): History {
  if (rows === history.rows) return history;
  if (history.open) return { ...history, rows };
  return {
    past: [...history.past, history.rows].slice(-MAX_STEPS),
    rows,
    future: [],
    open: true,
  };
}

export const endStroke = (history: History): History =>
  history.open ? { ...history, open: false } : history;

export function undo(history: History): History {
  const { past, rows, future } = history;
  if (past.length === 0) return history;
  return { past: past.slice(0, -1), rows: past.at(-1)!, future: [rows, ...future], open: false };
}

export function redo(history: History): History {
  const { past, rows, future } = history;
  if (future.length === 0) return history;
  return { past: [...past, rows], rows: future[0], future: future.slice(1), open: false };
}
