import { expect, test } from "vitest";

import { change, endStroke, fill, paint, redo, startHistory, undo } from "./motif-grid";

const rows = ["0000", "0110", "0000"];

test("painting changes every stitch between two points", () => {
  expect(paint(rows, { row: 0, stitch: 0 }, { row: 2, stitch: 2 }, 2)).toEqual([
    "2000",
    "0210",
    "0020",
  ]);
});

test("painting outside the motif does nothing there", () => {
  expect(paint(rows, { row: 0, stitch: 2 }, { row: 0, stitch: 6 }, 1)).toEqual([
    "0011",
    "0110",
    "0000",
  ]);
});

test("colours above nine are one character", () => {
  expect(paint(["0"], { row: 0, stitch: 0 }, { row: 0, stitch: 0 }, 15)).toEqual(["f"]);
});

test("painting with the same colour keeps the same rows", () => {
  expect(paint(rows, { row: 0, stitch: 0 }, { row: 0, stitch: 3 }, 0)).toBe(rows);
});

test("filling stays inside touching stitches of one colour", () => {
  expect(fill(["0100", "1000"], { row: 0, stitch: 0 }, 2)).toEqual(["2100", "1000"]);
  expect(fill(rows, { row: 1, stitch: 1 }, 2)).toEqual(["0000", "0220", "0000"]);
  expect(fill(rows, { row: 1, stitch: 1 }, 1)).toBe(rows);
});

test("filling a large motif does not fail", () => {
  const large = Array.from({ length: 500 }, () => "0".repeat(500));
  expect(fill(large, { row: 250, stitch: 250 }, 1).every((row) => row === "1".repeat(500))).toBe(
    true,
  );
});

test("one stroke is undone and redone as one step", () => {
  let history = startHistory(rows);
  history = change(history, rows); // The stroke starts on a stitch that has the colour already.
  history = change(history, ["2000", "0110", "0000"]);
  history = change(history, ["2200", "0110", "0000"]);
  history = endStroke(history);

  const before = undo(history);
  expect(before.rows).toBe(rows);
  expect(undo(before)).toBe(before);
  expect(redo(before).rows).toEqual(["2200", "0110", "0000"]);
});

test("a new change after undo removes what could be redone", () => {
  let history = endStroke(change(startHistory(["0"]), ["1"]));
  history = change(undo(history), ["2"]);
  expect(redo(history).rows).toEqual(["2"]);
  expect(undo(history).rows).toEqual(["0"]);
});
