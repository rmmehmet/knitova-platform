export const ROLES = ["owner", "admin", "designer", "technician", "viewer"] as const;
export type Role = (typeof ROLES)[number];

/**
 * Decides which buttons are shown. The API enforces the first two itself; the others follow when
 * designs are stored there.
 */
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
