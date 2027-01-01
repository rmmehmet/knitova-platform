/** The invented companies of the admin panel. Kept only in the browser. */

import type { ActivityItem } from "@/components/app/activity";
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

export type Activity = ActivityItem & { companyId: string };

export type DemoState = {
  companies: Company[];
  members: Member[];
  projects: Project[];
  designs: Design[];
  activity: Activity[];
};
