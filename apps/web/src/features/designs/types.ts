export type Gauge = {
  wales_per_10cm: number;
  courses_per_10cm: number;
  source: "estimated" | "user_confirmed";
};

export type Structure =
  | { kind: "plain" }
  | { kind: "rib"; knit: number; purl: number }
  | { kind: "jacquard"; back: "floats" | "knitted" };

export type CrownClosing =
  | { kind: "darts"; count: number; height_mm: number }
  | { kind: "gathered" }
  | { kind: "seam" };

/** A motif corrected by hand. The first row is knitted first; see `MotifGrid` in the pipeline. */
export type MotifGrid = { colors: string[]; rows: string[] };

/** The yarn for one colour of the motif; `color` is that colour as calculated from the image. */
export type MotifYarn = {
  color: string;
  name?: string;
  yarn_reference?: string;
  display_hex?: string;
};

/** A machine as the company described it when it was chosen. Nothing in it is verified. */
export type MachineLimits = {
  name: string;
  gauge?: string;
  needles?: number;
  yarn_carriers?: number;
};

/** The settings file of the pipeline package, as JSON. */
export type BeanieSettings = {
  title: string;
  construction: "flat_seamed" | "seamless";
  layers: 1 | 2;
  width_mm: number;
  stitch_multiple?: number;
  seam_stitches_per_side?: number;
  turn_up_mm?: number;
  crown_closing?: CrownClosing;
  colors?: { name: string; display_hex: string; yarn_reference?: string }[];
  motif?: {
    image: string;
    stitches: number;
    placement: "repeated" | "centered";
    max_colors: number;
    grid?: MotifGrid;
    yarns?: MotifYarn[];
  };
  cuff?: { height_mm: number; structure: Structure; color: number; gauge: Gauge };
  body: { height_mm: number; structure: Structure; gauge: Gauge };
  crown?: {
    rows: number;
    structure: Structure;
    color: number;
    shaping?: { stitch_change: number; description: string };
  }[];
  limits?: {
    max_colors_per_row?: number;
    max_float_stitches?: number;
    machine?: MachineLimits;
  };
};

export type DesignStatus = "draft" | "in_review" | "approved";

export type Project = {
  id: string;
  name: string;
  customer: string;
  description: string;
  created_at: string;
};

export type DesignSummary = {
  id: string;
  project_id: string;
  status: DesignStatus;
  title: string;
  color: string | null;
  version: number;
  saved_at: string;
};

export type VersionInfo = { number: number; saved_at: string; author: string };

export type Version = VersionInfo & {
  settings: BeanieSettings;
  /** Image data of the motif, without a prefix. */
  motif_base64: string | null;
};

/** One review step: sent, approved, or returned to draft. */
export type Review = {
  status: DesignStatus;
  version: number;
  note: string;
  author: string;
  at: string;
};

/** Versions and reviews are newest first. */
export type Design = {
  id: string;
  project_id: string;
  status: DesignStatus;
  versions: VersionInfo[];
  latest: Version;
  reviews: Review[];
};
