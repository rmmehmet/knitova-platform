import { expect, test } from "vitest";

import { can } from "./permissions";

test("roles limit what a person may do", () => {
  expect(can("viewer", "exportDesigns")).toBe(false);
  expect(can("designer", "reviewDesigns")).toBe(false);
  expect(can("technician", "editDesigns")).toBe(false);
  expect(can("admin", "manageMembers")).toBe(true);
});
