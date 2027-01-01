import { beforeEach, expect, test, vi } from "vitest";

import { can } from "./permissions";
import { SEED, STARTING_SETTINGS } from "./seed";

const saved = new Map<string, string>();

beforeEach(() => {
  saved.clear();
  vi.resetModules();
  vi.stubGlobal("localStorage", {
    getItem: (key: string) => saved.get(key) ?? null,
    setItem: (key: string, value: string) => saved.set(key, value),
  });
});

const stored = () => JSON.parse(saved.get("knitova-demo-v1")!) as typeof SEED;

test("roles limit what a person may do", () => {
  expect(can("viewer", "exportDesigns")).toBe(false);
  expect(can("designer", "reviewDesigns")).toBe(false);
  expect(can("technician", "editDesigns")).toBe(false);
  expect(can("admin", "manageMembers")).toBe(true);
});

test("saving adds a version and returns an approved design to draft", async () => {
  const { demo } = await import("./store");
  demo.setDesignStatus("d1", "approved");
  demo.saveDesign("d1", { ...STARTING_SETTINGS, title: "Changed" });
  const design = stored().designs.find((item) => item.id === "d1")!;
  expect(design.status).toBe("draft");
  expect(design.versions.map((version) => version.settings.title)).toEqual([
    "Plain navy beanie",
    "Changed",
  ]);
  expect(stored().activity[0]).toMatchObject({ kind: "design_saved", target: "Changed" });
});

test("deleting a project deletes only its own designs", async () => {
  const { demo } = await import("./store");
  demo.removeProject("p1");
  expect(stored().designs.map((design) => design.id)).toEqual(["d2", "d3"]);
});

test("a new company gets a unique address and its creator as owner", async () => {
  const { demo, slugFor } = await import("./store");
  expect(slugFor("Işık Örme", [])).toBe("isik-orme");
  expect(demo.addCompany({ name: "Demo Knitwear", country: "Türkiye" })).toBe("demo-knitwear-2");
  expect(stored().members.at(-1)).toMatchObject({ companyId: "demo-knitwear-2", role: "owner" });
});

test("damaged saved data falls back to the examples", async () => {
  saved.set("knitova-demo-v1", "{broken");
  const { demo } = await import("./store");
  demo.signIn();
  expect(stored().companies).toEqual(SEED.companies);
});
