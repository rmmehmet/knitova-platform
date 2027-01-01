import { expect, test } from "vitest";

import { machineLimits, sameMachine } from "./machine";

const machine = {
  id: "1",
  name: "Hall 1",
  manufacturer: "SHIMA SEIKI",
  model: "",
  gauge: "12",
  needles: 1000,
  yarn_carriers: null,
};

test("a design keeps only what the checks and the sheet need", () => {
  expect(machineLimits(machine)).toEqual({ name: "Hall 1", gauge: "12", needles: 1000 });
  expect(JSON.stringify(machineLimits(machine))).not.toContain("yarn_carriers");
});

test("a machine that changed in the list is not the same any more", () => {
  const kept = machineLimits(machine);
  expect(sameMachine(kept, machine)).toBe(true);
  expect(sameMachine(kept, { ...machine, model: "Other" })).toBe(true); // Not kept in the design.
  expect(sameMachine(kept, { ...machine, needles: 900 })).toBe(false);
  expect(sameMachine(kept, { ...machine, yarn_carriers: 8 })).toBe(false);
});
