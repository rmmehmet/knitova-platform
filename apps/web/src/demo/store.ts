"use client";

import { useSyncExternalStore } from "react";

import { SEED } from "./seed";
import type {
  Activity,
  Company,
  DemoState,
  Machine,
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

export const demo = {
  /** The signed-in person, named in the activity. */
  setActor(name: string) {
    actor = name;
  },

  /** Note a change in the activity of this browser, after the API has accepted it. */
  log(companyId: string, kind: Activity["kind"], target: string) {
    update((current) => ({ activity: entry(current, companyId, kind, target) }));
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
