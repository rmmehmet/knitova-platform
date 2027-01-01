import type { MotifYarn } from "./types";

/** The colours of the calculated motif, and which stated yarn each one has. */
type Motif = { colors: string[]; yarns: (number | null)[] };
type Details = Omit<MotifYarn, "color">;

const indexOf = (yarns: MotifYarn[], motif: Motif, color: number) => {
  const known = motif.yarns[color];
  if (known !== null && known < yarns.length) return known;
  // A yarn that was stated after the last calculation.
  return yarns.findIndex((yarn) => yarn.color === motif.colors[color]);
};

export const yarnAt = (yarns: MotifYarn[] = [], motif: Motif, color: number) =>
  yarns[indexOf(yarns, motif, color)] as MotifYarn | undefined;

/** Change the details of one yarn. Positions stay, so the last calculation still fits. */
export function withYarn(
  yarns: MotifYarn[] = [],
  motif: Motif,
  color: number,
  change: Details,
): MotifYarn[] | undefined {
  const index = indexOf(yarns, motif, color);
  const next = [...yarns];
  const position = index < 0 ? next.length : index;
  next[position] = { ...(yarns[index] ?? { color: motif.colors[color] }), ...change };
  for (const key of ["name", "yarn_reference"] as const)
    if (!next[position][key]?.trim()) delete next[position][key];
  const stated = next.some((yarn) => yarn.name || yarn.yarn_reference || yarn.display_hex);
  return stated ? next : undefined;
}
