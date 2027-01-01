import { beforeEach, expect, test, vi } from "vitest";

import { slugFor } from "@/features/designs/file-name";
import { can } from "@/features/workspace/permissions";

import { SEED } from "./seed";

const saved = new Map<string, string>();

beforeEach(() => {
  saved.clear();
  vi.resetModules();
  vi.stubGlobal("localStorage", {
    getItem: (key: string) => saved.get(key) ?? null,
    setItem: (key: string, value: string) => saved.set(key, value),
  });
});

const stored = () => JSON.parse(saved.get("knitova-demo-v2")!) as typeof SEED;

test("roles limit what a person may do", () => {
  expect(can("viewer", "exportDesigns")).toBe(false);
  expect(can("designer", "reviewDesigns")).toBe(false);
  expect(can("technician", "editDesigns")).toBe(false);
  expect(can("admin", "manageMembers")).toBe(true);
});

test("activity names the person and the change", async () => {
  const { demo } = await import("./store");
  demo.setActor("Anna");
  demo.updateCompany("demo-knitwear", { plan: "team" }, "plan_changed");
  expect(stored().activity[0]).toMatchObject({
    companyId: "demo-knitwear",
    kind: "plan_changed",
    target: "Demo Knitwear",
    actor: "Anna",
  });
});

test("file names use plain letters", () => {
  expect(slugFor("Işık Örme")).toBe("isik-orme");
  expect(slugFor("毛糸")).toBe("design");
});

test("damaged saved data falls back to the examples", async () => {
  saved.set("knitova-demo-v2", "{broken");
  const { demo } = await import("./store");
  demo.reset();
  expect(stored().companies).toEqual(SEED.companies);
});
