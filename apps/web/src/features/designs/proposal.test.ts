import { expect, test } from "vitest";

import { applied, blockedBy, type Proposal, type ProposalField } from "./proposal";
import type { BeanieSettings } from "./types";

const settings: BeanieSettings = {
  title: "Beanie",
  construction: "flat_seamed",
  layers: 1,
  seam_stitches_per_side: 2,
  width_mm: 380,
  turn_up_mm: 50,
  colors: [{ name: "Grey", display_hex: "#888888", yarn_reference: "G-1" }],
  body: {
    height_mm: 300,
    structure: { kind: "plain" },
    gauge: { wales_per_10cm: 42, courses_per_10cm: 60, source: "user_confirmed" },
  },
};
const cuff: BeanieSettings["cuff"] = {
  height_mm: 60,
  structure: { kind: "rib", knit: 2, purl: 2 },
  color: 1,
  gauge: settings.body.gauge,
};

const proposal: Proposal = {
  layers: { quote: "double", value: 2 },
  construction: { quote: "seamless", value: "seamless" },
  width_mm: { quote: "20 cm", value: 400, stated_mm: 200, measured_on: "finished", layers: null },
  height_mm: { quote: "30 cm", value: 600, stated_mm: 300, measured_on: "finished", layers: 2 },
  turn_up_mm: null,
  structure: { quote: "rib 2x2", value: { kind: "rib", knit: 2, purl: 2 } },
  color: { quote: "navy", name: "Navy", display_hex: "#1B2A49" },
  gauge: {
    quote: "40 stitches, 58 rows",
    value: { wales_per_10cm: 40, courses_per_10cm: 58, source: "estimated" },
  },
  missing: ["turn_up_mm"],
  unclear: [],
  other_wishes: [],
};
const accept = (...fields: ProposalField[]) => new Set(fields);

test("only accepted values change", () => {
  const next = applied(proposal, accept("width_mm", "color"), settings);
  expect(next).toEqual({
    ...settings,
    width_mm: 400,
    colors: [{ name: "Navy", display_hex: "#1B2A49" }], // The old yarn code is another yarn.
  });
});

test("a value that was not proposed keeps the setting", () => {
  expect(applied(proposal, accept("turn_up_mm"), settings)).toEqual(settings);
});

test("two layers remove the cuff and the shaped crown, as the form does", () => {
  const crown = [{ rows: 4, structure: { kind: "plain" } as const, color: 1 }];
  const next = applied(proposal, accept("layers"), { ...settings, cuff, crown });
  expect(next).toMatchObject({ layers: 2, cuff: undefined, crown: undefined });
});

test("a seamless beanie has no seam stitches", () => {
  const next = applied(proposal, accept("construction"), settings);
  expect(next).toMatchObject({ construction: "seamless", seam_stitches_per_side: 0 });
});

test("a height for two layers needs two layers", () => {
  expect(blockedBy("height_mm", proposal, accept("height_mm"), settings)).toBe("layers");
  expect(applied(proposal, accept("height_mm"), settings).body.height_mm).toBe(300);
  const both = accept("height_mm", "layers");
  expect(blockedBy("height_mm", proposal, both, settings)).toBeUndefined();
  expect(applied(proposal, both, settings).body.height_mm).toBe(600);
});

test("a whole height does not replace the height of a body that has a cuff", () => {
  const one = { ...proposal, layers: null, height_mm: { ...proposal.height_mm!, layers: 1 as const } };
  const withCuff = { ...settings, cuff };
  expect(blockedBy("height_mm", one, accept("height_mm"), withCuff)).toBe("parts");
  expect(applied(one, accept("height_mm"), withCuff)).toEqual(withCuff);
});

test("a motif keeps its colours and structure", () => {
  const withMotif: BeanieSettings = {
    ...settings,
    colors: undefined,
    motif: { image: "a.png", stitches: 25, placement: "repeated", max_colors: 3 },
    body: { ...settings.body, structure: { kind: "jacquard", back: "floats" } },
  };
  const all = accept("color", "structure");
  expect(blockedBy("color", proposal, all, withMotif)).toBe("motif");
  expect(applied(proposal, all, withMotif)).toEqual(withMotif);
});

test("a proposed gauge is never confirmed", () => {
  const next = applied(proposal, accept("gauge"), settings);
  expect(next.body.gauge).toEqual({ wales_per_10cm: 40, courses_per_10cm: 58, source: "estimated" });
});
