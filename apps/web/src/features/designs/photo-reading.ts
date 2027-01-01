import type { Proposal, ProposalField } from "./proposal";
import type { BeanieSettings } from "./types";

export type Point = [x: number, y: number];
/** A rectangle in pixels of the photo. */
export type Region = { left: number; top: number; right: number; bottom: number };
type Size = { width: number; height: number };

/** The answer of the API. All values are estimates. */
export type BeanieReading = {
  outline: Point[];
  fold_line: [Point, Point] | null;
  color_hex: string;
  length_mm: number | null;
  turn_up_mm: number | null;
  columns_per_10cm: number | null;
  rows_per_10cm: number | null;
  notes: ("cut_off" | "no_turn_up" | "columns_unclear" | "rows_unclear")[];
};

/** The smallest rectangle that can be marked, in pixels. */
const MIN_SIDE = 10;

/** A reading in the form of a proposal, so that the user accepts it in the same way. */
export function fromPhoto(
  reading: BeanieReading,
  widthMm: number,
  layers: 1 | 2,
  colorName: string,
): Proposal {
  const { length_mm, turn_up_mm, columns_per_10cm, rows_per_10cm } = reading;
  const size = (stated_mm: number, times: number, of: 1 | 2 | null) => ({
    quote: "",
    value: stated_mm * times,
    stated_mm,
    measured_on: "finished" as const,
    layers: of,
  });
  return {
    layers: null,
    construction: null,
    structure: null,
    width_mm: reading.notes.includes("cut_off") ? null : size(widthMm, 2, null),
    height_mm: length_mm === null ? null : size(length_mm, layers, layers),
    turn_up_mm: turn_up_mm === null ? null : { quote: "", value: turn_up_mm },
    color: { quote: "", name: colorName, display_hex: reading.color_hex },
    gauge:
      columns_per_10cm === null || rows_per_10cm === null
        ? null
        : {
            quote: "",
            value: {
              wales_per_10cm: columns_per_10cm,
              courses_per_10cm: rows_per_10cm,
              source: "estimated",
            },
          },
    missing: [],
    unclear: [],
    other_wishes: [],
  };
}

/** Values to use unless the user says otherwise. The others need a look at the beanie first. */
export function isSafeFromPhoto(field: ProposalField, proposal: Proposal): boolean {
  if (field === "gauge") return false; // A rib hides some stitches.
  if (field === "height_mm") return proposal.turn_up_mm !== null; // Too short if one was missed.
  return true;
}

const COLORS = {
  black: "#111114",
  white: "#F2F2F0",
  grey: "#8A8C90",
  anthracite: "#3E4147",
  beige: "#CDB99A",
  brown: "#4E3428",
  red: "#B71F2B",
  burgundy: "#651B2C",
  pink: "#DE86AE",
  orange: "#DD6B20",
  yellow: "#DDCB32",
  green: "#2C8A43",
  darkGreen: "#1C3E38",
  turquoise: "#3F9D9B",
  blue: "#2F5FB5",
  navy: "#1B2A49",
  purple: "#69448E",
};
export type ColorName = keyof typeof COLORS;

/** A usual name near the color. It is only a start: light changes colors in a photo. */
export function colorName(hex: string): ColorName {
  const [r, g, b] = channels(hex);
  const distance = (other: string) => {
    const [r2, g2, b2] = channels(other);
    const middle = (r + r2) / 2;
    return (
      (2 + middle / 256) * (r - r2) ** 2 +
      4 * (g - g2) ** 2 +
      (2 + (255 - middle) / 256) * (b - b2) ** 2
    );
  };
  return (Object.keys(COLORS) as ColorName[]).reduce((best, name) =>
    distance(COLORS[name]) < distance(COLORS[best]) ? name : best,
  );
}

const channels = (hex: string) => [1, 3, 5].map((at) => parseInt(hex.slice(at, at + 2), 16));

/** The settings with a new motif image. Corrections of an earlier motif do not fit it. */
export function withMotif(settings: BeanieSettings, image: string): BeanieSettings {
  const { motif, body } = settings;
  return {
    ...settings,
    colors: undefined,
    motif: {
      image,
      stitches: motif?.stitches ?? 25,
      placement: motif?.placement ?? "repeated",
      max_colors: motif?.max_colors ?? 3,
    },
    body: motif ? body : { ...body, structure: { kind: "jacquard", back: "floats" } },
  };
}

const between = (value: number, low: number, high: number) =>
  Math.round(Math.min(Math.max(value, low), high));

/** The rectangle between two points, without what lies outside the photo. */
export const regionBetween = ([x, y]: Point, [x2, y2]: Point, photo: Size): Region => ({
  left: between(Math.min(x, x2), 0, photo.width),
  top: between(Math.min(y, y2), 0, photo.height),
  right: between(Math.max(x, x2), 0, photo.width),
  bottom: between(Math.max(y, y2), 0, photo.height),
});

export const isLargeEnough = ({ left, top, right, bottom }: Region) =>
  right - left >= MIN_SIDE && bottom - top >= MIN_SIDE;

/** Arrow keys move the region; with `resize` they move its right and bottom edges. */
export function movedRegion(
  region: Region,
  key: string,
  resize: boolean,
  photo: Size,
  step: number,
): Region | undefined {
  const { left, top, right, bottom } = region;
  const x = key === "ArrowLeft" ? -step : key === "ArrowRight" ? step : 0;
  const y = key === "ArrowUp" ? -step : key === "ArrowDown" ? step : 0;
  if (!x && !y) return undefined;
  if (resize) {
    return {
      left,
      top,
      right: between(right + x, left + MIN_SIDE, photo.width),
      bottom: between(bottom + y, top + MIN_SIDE, photo.height),
    };
  }
  const dx = between(x, -left, photo.width - right);
  const dy = between(y, -top, photo.height - bottom);
  return { left: left + dx, top: top + dy, right: right + dx, bottom: bottom + dy };
}
