/** Machines, activity and the invented companies of the admin panel. Kept only in the browser. */

import type { BeanieSettings, DesignStatus } from "@/features/designs/types";
import type { Role } from "@/features/workspace/permissions";

/** An invented company for the platform admin pages. */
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

export type Project = {
  id: string;
  companyId: string;
  name: string;
  customer: string;
  description: string;
  createdAt: string;
};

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
  "machine_added",
  "machine_removed",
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
  companies: Company[];
  members: Member[];
  projects: Project[];
  designs: Design[];
  machines: Machine[];
  activity: Activity[];
};
