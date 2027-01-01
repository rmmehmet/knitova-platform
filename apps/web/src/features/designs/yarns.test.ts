import { expect, test } from "vitest";

import { yarnAt, withYarn } from "./yarns";

const motif = { colors: ["#FFFFFF", "#1B2A49"], yarns: [null, 0] };

test("a yarn is found through the calculation, even if its colour moved slightly", () => {
  const yarns = [{ color: "#1C2A48", name: "Navy" }];
  expect(yarnAt(yarns, motif, 1)?.name).toBe("Navy");
  expect(yarnAt(yarns, motif, 0)).toBeUndefined();
});

test("a new yarn belongs to the colour of the motif", () => {
  const yarns = withYarn(undefined, { ...motif, yarns: [null, null] }, 1, { name: "Navy" });
  expect(yarns).toEqual([{ color: "#1B2A49", name: "Navy" }]);
});

test("more typing changes the same yarn before the next calculation", () => {
  const before = { ...motif, yarns: [null, null] };
  const first = withYarn(undefined, before, 1, { name: "N" });
  expect(withYarn(first, before, 1, { yarn_reference: "N-1" })).toEqual([
    { color: "#1B2A49", name: "N", yarn_reference: "N-1" },
  ]);
});

test("empty fields are not stated, and a list without details disappears", () => {
  const one = withYarn(undefined, { ...motif, yarns: [null, null] }, 0, { name: "W" });
  expect(withYarn(one, motif, 0, { name: "  " })).toBeUndefined();
});
