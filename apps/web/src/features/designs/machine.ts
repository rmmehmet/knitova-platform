import type { Machine } from "@/features/workspace/data";

import type { MachineLimits } from "./types";

/** What a design keeps of its machine. A later change in the list does not change old versions. */
export const machineLimits = ({ name, gauge, needles, yarn_carriers }: Machine): MachineLimits => ({
  name,
  gauge,
  ...(needles !== null && { needles }),
  ...(yarn_carriers !== null && { yarn_carriers }),
});

export const sameMachine = (kept: MachineLimits, machine: Machine) =>
  kept.name === machine.name &&
  (kept.gauge ?? "") === machine.gauge &&
  (kept.needles ?? null) === machine.needles &&
  (kept.yarn_carriers ?? null) === machine.yarn_carriers;
