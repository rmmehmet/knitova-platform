import { useQuery } from "@tanstack/react-query";

import { api } from "@/features/session/api";

import type { Design, DesignSummary, Project } from "./types";

export const useProjects = (companyId?: string) =>
  useQuery({
    queryKey: ["projects", companyId],
    queryFn: () => api<Project[]>("GET", `/companies/${companyId}/projects`),
    enabled: Boolean(companyId),
    retry: false,
  });

export const useDesigns = (companyId?: string) =>
  useQuery({
    queryKey: ["designs", companyId],
    queryFn: () => api<DesignSummary[]>("GET", `/companies/${companyId}/designs`),
    enabled: Boolean(companyId),
    retry: false,
  });

export const designKey = (companyId: string, id: string) => ["design", companyId, id];

export const useDesign = (companyId: string, id: string) =>
  useQuery({
    queryKey: designKey(companyId, id),
    queryFn: () => api<Design>("GET", `/companies/${companyId}/designs/${id}`),
    retry: false,
  });
