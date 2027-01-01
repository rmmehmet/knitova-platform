import type { Role } from "./types";

/** Mirrors the planned backend rules. The backend must enforce them once it exists. */
const ALLOWED = {
  manageCompany: ["owner", "admin"],
  manageMembers: ["owner", "admin"],
  manageMachines: ["owner", "admin"],
  editDesigns: ["owner", "admin", "designer"],
  reviewDesigns: ["owner", "admin", "technician"],
  exportDesigns: ["owner", "admin", "designer", "technician"],
} satisfies Record<string, Role[]>;

export type Permission = keyof typeof ALLOWED;

export const can = (role: Role, permission: Permission) =>
  (ALLOWED[permission] as Role[]).includes(role);
