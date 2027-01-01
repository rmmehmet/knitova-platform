import { useParams } from "next/navigation";

import { useDemo } from "@/demo/store";
import { useDesigns, useProjects } from "@/features/designs/data";
import { type Company, useCompanies } from "@/features/session/api";

import { can, type Permission } from "./permissions";

/** The company in the address, if the signed-in person is a member. */
export function useMembership(): Company | undefined {
  const { company: slug } = useParams<{ company: string }>();
  return useCompanies().data?.find((company) => company.slug === slug);
}

/** For pages inside the company layout, which shows them to members once the lists are there. */
export function useCompany() {
  const company = useMembership();
  if (!company) throw new Error("This page needs a company.");
  const { data: projects } = useProjects(company.id);
  const { data: designs } = useDesigns(company.id);
  const state = useDemo();
  const own = <Item extends { companyId: string }>(items: Item[]) =>
    items.filter((item) => item.companyId === company.id);
  return {
    company,
    role: company.role,
    path: `/c/${company.slug}`,
    may: (permission: Permission) => can(company.role, permission),
    projects: projects ?? [],
    designs: designs ?? [],
    // Kept only in this browser, until the API stores them.
    machines: own(state.machines),
    activity: own(state.activity),
  };
}
