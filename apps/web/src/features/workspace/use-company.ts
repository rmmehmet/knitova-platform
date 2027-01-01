import { useParams } from "next/navigation";

import { can, type Permission } from "@/demo/permissions";
import { useDemo } from "@/demo/store";
import type { Company, Role } from "@/demo/types";

/** The company in the address, if the user is a member. */
export function useMembership(): { company: Company; role: Role } | null {
  const { company: slug } = useParams<{ company: string }>();
  const { companies, members, user } = useDemo();
  const company = companies.find((item) => item.slug === slug);
  const member = members.find(
    (item) => item.companyId === company?.id && item.email === user.email,
  );
  return company && member ? { company, role: member.role } : null;
}

/** For pages inside the company layout, which only shows them to members. */
export function useCompany() {
  const membership = useMembership();
  if (!membership) throw new Error("This page needs a company.");
  const { company, role } = membership;
  const state = useDemo();
  const own = <Item extends { companyId: string }>(items: Item[]) =>
    items.filter((item) => item.companyId === company.id);
  return {
    company,
    role,
    path: `/c/${company.slug}`,
    may: (permission: Permission) => can(role, permission),
    members: own(state.members),
    invitations: own(state.invitations),
    projects: own(state.projects),
    designs: own(state.designs),
    machines: own(state.machines),
    activity: own(state.activity),
  };
}
