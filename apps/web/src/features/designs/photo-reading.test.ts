import { expect, test } from "vitest";

import {
  colorName,
  fromPhoto,
  isSafeFromPhoto,
  movedRegion,
  regionBetween,
  withMotif,
} from "./photo-reading";
import type { BeanieSettings } from "./types";

const settings: BeanieSettings = {
  title: "Beanie",
  construction: "flat_seamed",
  layers: 2,
  width_mm: 400,
  turn_up_mm: 70,
  colors: [{ name: "Grey", display_hex: "#888888" }],
  body: {
    height_mm: 600,
    structure: { kind: "plain" },
    gauge: { wales_per_10cm: 42, courses_per_10cm: 60, source: "user_confirmed" },
  },
};
const reading = {
  outline: [],
  fold_line: null,
  color_hex: "#1B2A48",
  length_mm: 300,
  turn_up_mm: 80,
  columns_per_10cm: 44,
  rows_per_10cm: 66,
  notes: [],
};

test("sizes of the photo become sizes of the open fabric", () => {
  const proposal = fromPhoto(reading, 195, 2, "Navy");
  expect(proposal.width_mm).toMatchObject({ value: 390, stated_mm: 195, measured_on: "finished" });
  expect(proposal.height_mm).toMatchObject({ value: 600, stated_mm: 300, layers: 2 });
  expect(proposal.turn_up_mm?.value).toBe(80);
  expect(proposal.color).toMatchObject({ name: "Navy", display_hex: "#1B2A48" });
  expect(proposal.gauge?.value).toEqual({
    wales_per_10cm: 44,
    courses_per_10cm: 66,
    source: "estimated",
  });
  expect(proposal.layers).toBeNull(); // A photo cannot show it.
});

test("values that the photo does not show stay empty", () => {
  const empty = { ...reading, length_mm: null, turn_up_mm: null, rows_per_10cm: null };
  const proposal = fromPhoto(empty, 195, 1, "Navy");
  expect([proposal.height_mm, proposal.turn_up_mm, proposal.gauge]).toEqual([null, null, null]);
});

test("a beanie that is cut off has no width either", () => {
  const cut = { ...reading, length_mm: null, notes: ["cut_off" as const] };
  expect(fromPhoto(cut, 195, 1, "Navy").width_mm).toBeNull();
});

test("the nearest color name", () => {
  expect(colorName("#1A2B4C")).toBe("navy");
  expect(colorName("#0A0A0C")).toBe("black");
  expect(colorName("#B0202C")).toBe("red");
  expect(colorName("#F4F4F2")).toBe("white");
});

test("a motif from a photo replaces one color", () => {
  const next = withMotif(settings, "photo.png");
  expect(next.colors).toBeUndefined();
  expect(next.motif).toEqual({
    image: "photo.png",
    stitches: 25,
    placement: "repeated",
    max_colors: 3,
  });
  expect(next.body.structure).toEqual({ kind: "jacquard", back: "floats" });
});

test("a new motif keeps its size but not the corrections of the old one", () => {
  const old = { ...withMotif(settings, "old.png") };
  old.motif = { ...old.motif!, stitches: 40, grid: { colors: [], rows: [] }, yarns: [] };
  old.body = { ...old.body, structure: { kind: "jacquard", back: "knitted" } };
  const next = withMotif(old, "new.png");
  expect(next.motif).toEqual({
    image: "new.png",
    stitches: 40,
    placement: "repeated",
    max_colors: 3,
  });
  expect(next.body.structure).toEqual({ kind: "jacquard", back: "knitted" });
});

test("a region is marked in any direction and stays inside the photo", () => {
  const photo = { width: 100, height: 80 };
  const expected = { left: 20, top: 0, right: 100, bottom: 50 };
  expect(regionBetween([130, 50], [20, -5], photo)).toEqual(expected);
});

test("a region can be moved and resized with the keyboard", () => {
  const photo = { width: 100, height: 80 };
  const region = { left: 20, top: 10, right: 60, bottom: 50 };
  expect(movedRegion(region, "ArrowLeft", false, photo, 30)).toMatchObject({ left: 0, right: 40 });
  expect(movedRegion(region, "ArrowDown", true, photo, 50)).toMatchObject({ top: 10, bottom: 80 });
  expect(movedRegion(region, "ArrowUp", true, photo, 50)).toMatchObject({ top: 10, bottom: 20 });
  expect(movedRegion(region, "Enter", false, photo, 5)).toBeUndefined();
});

test("values that need a look at the beanie are not chosen beforehand", () => {
  const whole = fromPhoto(reading, 195, 2, "Navy");
  expect(isSafeFromPhoto("width_mm", whole)).toBe(true);
  expect(isSafeFromPhoto("height_mm", whole)).toBe(true);
  expect(isSafeFromPhoto("gauge", whole)).toBe(false);
  const noTurnUp = fromPhoto({ ...reading, turn_up_mm: null }, 195, 2, "Navy");
  expect(isSafeFromPhoto("height_mm", noTurnUp)).toBe(false);
});
