import type { BeanieSettings } from "./types";

const ESTIMATED = { wales_per_10cm: 40, courses_per_10cm: 60, source: "estimated" } as const;

/** A new beanie starts from these example values instead of an empty form. */
export const STARTING_SETTINGS: BeanieSettings = {
  title: "",
  construction: "flat_seamed",
  layers: 2,
  width_mm: 400,
  turn_up_mm: 70,
  colors: [{ name: "Navy", display_hex: "#1B2A49" }],
  body: { height_mm: 600, structure: { kind: "plain" }, gauge: ESTIMATED },
};

/** Uses the sample motif image. */
export const MOTIF_SETTINGS: BeanieSettings = {
  title: "Pine tree beanie",
  construction: "flat_seamed",
  layers: 1,
  width_mm: 500,
  stitch_multiple: 4,
  seam_stitches_per_side: 1,
  motif: { image: "motif.png", stitches: 25, placement: "repeated", max_colors: 3 },
  cuff: {
    height_mm: 60,
    structure: { kind: "rib", knit: 2, purl: 2 },
    color: 2,
    gauge: { wales_per_10cm: 22, courses_per_10cm: 30, source: "estimated" },
  },
  body: {
    height_mm: 125,
    structure: { kind: "jacquard", back: "floats" },
    gauge: { wales_per_10cm: 20, courses_per_10cm: 28, source: "user_confirmed" },
  },
  limits: { max_colors_per_row: 3, max_float_stitches: 7 },
};
