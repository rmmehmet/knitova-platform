import { SAMPLE_MOTIF_IMAGE } from "./sample-motif-image";
import type { BeanieSettings, DemoState } from "./types";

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

const MOTIF_SETTINGS: BeanieSettings = {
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

const company = (id: string, name: string, country: string, plan: "pilot" | "team", at: string) =>
  ({ id, slug: id, name, country, plan, status: "active", createdAt: at }) as const;

/** Invented companies and people. */
export const SEED: DemoState = {
  signedIn: false,
  user: { name: "Demo User", email: "demo@example.com" },
  companies: [
    company("demo-knitwear", "Demo Knitwear", "Türkiye", "pilot", "2026-12-01T09:00:00Z"),
    company("sample-textiles", "Sample Textiles", "Italy", "team", "2026-12-10T09:00:00Z"),
  ],
  members: [
    ["m1", "demo-knitwear", "Demo User", "demo@example.com", "owner", "2026-12-01T09:00:00Z"],
    ["m2", "demo-knitwear", "Example Designer", "designer@example.com", "designer", "2026-12-03T09:00:00Z"],
    ["m3", "demo-knitwear", "Example Technician", "technician@example.com", "technician", "2026-12-04T09:00:00Z"],
    ["m4", "sample-textiles", "Example Owner", "owner@example.com", "owner", "2026-12-10T09:00:00Z"],
    ["m5", "sample-textiles", "Demo User", "demo@example.com", "viewer", "2026-12-12T09:00:00Z"],
  ].map(([id, companyId, name, email, role, joinedAt]) => ({
    id,
    companyId,
    name,
    email,
    role: role as DemoState["members"][number]["role"],
    joinedAt,
  })),
  invitations: [
    {
      id: "i1",
      companyId: "demo-knitwear",
      email: "viewer@example.com",
      role: "viewer",
      createdAt: "2026-12-28T09:00:00Z",
    },
  ],
  projects: [
    {
      id: "p1",
      companyId: "demo-knitwear",
      name: "Winter basics",
      customer: "Example Retail",
      description: "Plain double-layer beanies.",
      createdAt: "2026-12-05T09:00:00Z",
    },
    {
      id: "p2",
      companyId: "demo-knitwear",
      name: "Holiday patterns",
      customer: "Example Gifts",
      description: "Beanies with a repeated motif.",
      createdAt: "2026-12-15T09:00:00Z",
    },
    {
      id: "p3",
      companyId: "sample-textiles",
      name: "Spring samples",
      customer: "Example Outdoor",
      description: "First samples for review.",
      createdAt: "2026-12-14T09:00:00Z",
    },
  ],
  designs: [
    {
      id: "d1",
      companyId: "demo-knitwear",
      projectId: "p1",
      status: "draft",
      versions: [
        {
          number: 1,
          savedAt: "2026-12-29T10:30:00Z",
          author: "Demo User",
          settings: { ...STARTING_SETTINGS, title: "Plain navy beanie" },
        },
      ],
    },
    {
      id: "d2",
      companyId: "demo-knitwear",
      projectId: "p2",
      status: "in_review",
      versions: [
        {
          number: 1,
          savedAt: "2026-12-30T14:00:00Z",
          author: "Example Designer",
          settings: MOTIF_SETTINGS,
          motif: SAMPLE_MOTIF_IMAGE,
        },
      ],
    },
    {
      id: "d3",
      companyId: "sample-textiles",
      projectId: "p3",
      status: "approved",
      versions: [
        {
          number: 1,
          savedAt: "2026-12-20T11:00:00Z",
          author: "Example Owner",
          settings: {
            ...STARTING_SETTINGS,
            title: "Green rib beanie",
            colors: [{ name: "Green", display_hex: "#1F4A45" }],
            body: { ...STARTING_SETTINGS.body, structure: { kind: "rib", knit: 2, purl: 2 } },
          },
        },
      ],
    },
  ],
  machines: [],
  activity: [
    ["a1", "demo-knitwear", "Example Designer", "design_sent", "Pine tree beanie", "2026-12-30T14:05:00Z"],
    ["a2", "demo-knitwear", "Demo User", "design_saved", "Plain navy beanie", "2026-12-29T10:30:00Z"],
    ["a3", "demo-knitwear", "Demo User", "member_invited", "viewer@example.com", "2026-12-28T09:00:00Z"],
    ["a4", "sample-textiles", "Example Owner", "design_approved", "Green rib beanie", "2026-12-20T12:00:00Z"],
    ["a5", "demo-knitwear", "Demo User", "project_created", "Holiday patterns", "2026-12-15T09:00:00Z"],
  ].map(([id, companyId, actor, kind, target, at]) => ({
    id,
    companyId,
    actor,
    kind: kind as DemoState["activity"][number]["kind"],
    target,
    at,
  })),
};
