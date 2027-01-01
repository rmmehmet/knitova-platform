/** Example data until accounts and storage exist. Nothing here reaches a server. */

export const ROLES = ["owner", "admin", "designer", "technician", "viewer"] as const;
export type Role = (typeof ROLES)[number];

export type Company = {
  id: string;
  slug: string;
  name: string;
  country: string;
  plan: "pilot" | "team" | "enterprise";
  status: "active" | "suspended";
  createdAt: string;
};

export type Member = {
  id: string;
  companyId: string;
  name: string;
  email: string;
  role: Role;
  joinedAt: string;
};

export type Invitation = {
  id: string;
  companyId: string;
  email: string;
  role: Role;
  createdAt: string;
};

export type Project = {
  id: string;
  companyId: string;
  name: string;
  customer: string;
  description: string;
  createdAt: string;
};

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
  colors?: { name: string; display_hex: string }[];
  motif?: {
    image: string;
    stitches: number;
    placement: "repeated" | "centered";
    max_colors: number;
  };
  cuff?: { height_mm: number; structure: Structure; color: number; gauge: Gauge };
  body: { height_mm: number; structure: Structure; gauge: Gauge };
  crown?: {
    rows: number;
    structure: Structure;
    color: number;
    shaping?: { stitch_change: number; description: string };
  }[];
  limits?: { max_colors_per_row?: number; max_float_stitches?: number };
};

export type DesignStatus = "draft" | "in_review" | "approved";

export type DesignVersion = {
  number: number;
  savedAt: string;
  author: string;
  settings: BeanieSettings;
  /** Base64 image data of the motif, without a prefix. */
  motif?: string;
};

export type Design = {
  id: string;
  companyId: string;
  projectId: string;
  status: DesignStatus;
  /** Oldest first. Saving always adds a version. */
  versions: DesignVersion[];
};

export type Machine = {
  id: string;
  companyId: string;
  name: string;
  manufacturer: string;
  model: string;
  gauge: string;
};

export const ACTIVITY_KINDS = [
  "project_created",
  "project_deleted",
  "design_created",
  "design_saved",
  "design_sent",
  "design_approved",
  "design_returned",
  "design_deleted",
  "member_invited",
  "invitation_cancelled",
  "role_changed",
  "member_removed",
  "machine_added",
  "machine_removed",
  "company_created",
  "company_updated",
  "company_suspended",
  "company_reactivated",
  "plan_changed",
] as const;

export type Activity = {
  id: string;
  companyId: string;
  actor: string;
  kind: (typeof ACTIVITY_KINDS)[number];
  target: string;
  at: string;
};

export type DemoState = {
  signedIn: boolean;
  user: { name: string; email: string };
  companies: Company[];
  members: Member[];
  invitations: Invitation[];
  projects: Project[];
  designs: Design[];
  machines: Machine[];
  activity: Activity[];
};
