import { expect, test } from "vitest";

import { slugFor } from "./file-name";

test("file names use plain letters", () => {
  expect(slugFor("Işık Örme")).toBe("isik-orme");
  expect(slugFor("毛糸")).toBe("design");
});
