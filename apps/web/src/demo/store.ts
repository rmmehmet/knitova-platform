"use client";

import { useSyncExternalStore } from "react";

import { SEED } from "./seed";
import type {
  Activity,
  BeanieSettings,
  Company,
  DemoState,
  DesignStatus,
  DesignVersion,
  Machine,
  Project,
} from "./types";

const KEY = "knitova-demo-v2";

let state: DemoState = SEED;
let loaded = false;
let actor = "";
const listeners = new Set<() => void>();

function read(): DemoState {
  if (!loaded) {
    loaded = true;
    try {
      const saved = localStorage.getItem(KEY);
      if (saved) state = JSON.parse(saved) as DemoState;
    } catch {
      // Blocked or damaged storage: continue with the example data.
    }
  }
  return state;
}

function subscribe(listener: () => void) {
  const fromOtherTab = (event: StorageEvent) => {
    if (event.key !== KEY) return;
    loaded = false;
    state = SEED;
    listener();
  };
  listeners.add(listener);
  window.addEventListener("storage", fromOtherTab);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", fromOtherTab);
  };
}

function update(change: (current: DemoState) => Partial<DemoState>) {
  const current = read();
  state = { ...current, ...change(current) };
  try {
    localStorage.setItem(KEY, JSON.stringify(state));
  } catch {
    // Storage is full or blocked: the change lasts until the page is closed.
  }
  listeners.forEach((listener) => listener());
}

export const useDemo = () => useSyncExternalStore(subscribe, read, () => SEED);

/** False on the server and during the first render, before saved data is read. */
export const useDemoReady = () =>
  useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );

const newId = () => crypto.randomUUID();
const now = () => new Date().toISOString();

const entry = (
  current: DemoState,
  companyId: string,
  kind: Activity["kind"],
  target: string,
): Activity[] => [
  { id: newId(), companyId, actor, kind, target, at: now() },
  ...current.activity,
];

/** A file name made of plain letters. */
export const slugFor = (name: string) =>
  name
    .toLocaleLowerCase("en")
    .replaceAll("ı", "i")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "") || "design";

export const titleOf = (design: { versions: DesignVersion[] }) => latest(design).settings.title;
export const latest = (design: { versions: DesignVersion[] }) =>
  design.versions[design.versions.length - 1];

export const demo = {
  /** The signed-in person, named in versions and activity. */
  setActor(name: string) {
    actor = name;
  },

  reset: () => update(() => SEED),

  updateCompany(
    id: string,
    values: Partial<Pick<Company, "plan" | "status">>,
    kind: Activity["kind"],
  ) {
    update((current) => {
      const companies = current.companies.map((company) =>
        company.id === id ? { ...company, ...values } : company,
      );
      const name = companies.find((company) => company.id === id)?.name ?? id;
      return { companies, activity: entry(current, id, kind, name) };
    });
  },

  addProject(companyId: string, values: Pick<Project, "name" | "customer" | "description">) {
    const id = newId();
    update((current) => ({
      projects: [{ id, companyId, ...values, createdAt: now() }, ...current.projects],
      activity: entry(current, companyId, "project_created", values.name),
    }));
    return id;
  },

  removeProject(id: string) {
    update((current) => {
      const project = current.projects.find((item) => item.id === id);
      if (!project) return {};
      return {
        projects: current.projects.filter((item) => item.id !== id),
        designs: current.designs.filter((design) => design.projectId !== id),
        activity: entry(current, project.companyId, "project_deleted", project.name),
      };
    });
  },

  addDesign(companyId: string, projectId: string, settings: BeanieSettings, motif?: string) {
    const id = newId();
    update((current) => ({
      designs: [
        {
          id,
          companyId,
          projectId,
          status: "draft",
          versions: [
            { number: 1, savedAt: now(), author: actor, settings, motif },
          ],
        },
        ...current.designs,
      ],
      activity: entry(current, companyId, "design_created", settings.title),
    }));
    return id;
  },

  /** Save a new version. An approved or reviewed design becomes a draft again. */
  saveDesign(id: string, settings: BeanieSettings, motif?: string) {
    update((current) => {
      const design = current.designs.find((item) => item.id === id);
      if (!design) return {};
      const version = {
        number: latest(design).number + 1,
        savedAt: now(),
        author: actor,
        settings,
        motif,
      };
      return {
        designs: current.designs.map((item) =>
          item.id === id
            ? { ...item, status: "draft", versions: [...item.versions, version] }
            : item,
        ),
        activity: entry(current, design.companyId, "design_saved", settings.title),
      };
    });
  },

  setDesignStatus(id: string, status: DesignStatus) {
    const kinds = {
      draft: "design_returned",
      in_review: "design_sent",
      approved: "design_approved",
    } as const;
    update((current) => {
      const design = current.designs.find((item) => item.id === id);
      if (!design) return {};
      return {
        designs: current.designs.map((item) => (item.id === id ? { ...item, status } : item)),
        activity: entry(current, design.companyId, kinds[status], titleOf(design)),
      };
    });
  },

  removeDesign(id: string) {
    update((current) => {
      const design = current.designs.find((item) => item.id === id);
      if (!design) return {};
      return {
        designs: current.designs.filter((item) => item.id !== id),
        activity: entry(current, design.companyId, "design_deleted", titleOf(design)),
      };
    });
  },

  addMachine(companyId: string, values: Omit<Machine, "id" | "companyId">) {
    update((current) => ({
      machines: [...current.machines, { id: newId(), companyId, ...values }],
      activity: entry(current, companyId, "machine_added", values.name),
    }));
  },

  removeMachine(id: string) {
    update((current) => {
      const machine = current.machines.find((item) => item.id === id);
      if (!machine) return {};
      return {
        machines: current.machines.filter((item) => item.id !== id),
        activity: entry(current, machine.companyId, "machine_removed", machine.name),
      };
    });
  },
};
