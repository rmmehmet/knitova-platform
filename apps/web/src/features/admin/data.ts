import { useInfiniteQuery, useQuery } from "@tanstack/react-query";

import type { ActivityItem } from "@/components/app/activity";
import { api } from "@/features/session/api";
import type { Role } from "@/features/workspace/permissions";

export type CompanySummary = {
  id: string;
  name: string;
  country: string;
  created_at: string;
  members: number;
  projects: number;
  designs: number;
  versions: number;
};

export type PersonSummary = {
  id: string;
  name: string;
  email: string;
  confirmed: boolean;
  platform_admin: boolean;
  created_at: string;
  companies: { id: string; name: string; role: Role }[];
};

/** Without the name of what was changed: that belongs to the company. */
export type PlatformEntry = {
  id: number;
  at: string;
  company: string;
  actor: string;
  kind: ActivityItem["kind"];
};

/** `name` and `email` are empty when the address had no account. */
export type LoginEntry = {
  id: number;
  at: string;
  name: string | null;
  email: string | null;
  worked: boolean;
};

export const useCompanySummaries = () =>
  useQuery({
    queryKey: ["platform", "companies"],
    queryFn: () => api<CompanySummary[]>("GET", "/platform/companies"),
    retry: false,
  });

export const usePeople = () =>
  useQuery({
    queryKey: ["platform", "people"],
    queryFn: () => api<PersonSummary[]>("GET", "/platform/people"),
    retry: false,
  });

/** Newest first, one page at a time. */
const usePages = <Entry>(name: "activity" | "logins") =>
  useInfiniteQuery({
    queryKey: ["platform", name],
    queryFn: ({ pageParam }) =>
      api<{ entries: Entry[]; next: number | null }>(
        "GET",
        `/platform/${name}${pageParam === null ? "" : `?before=${pageParam}`}`,
      ),
    initialPageParam: null as number | null,
    getNextPageParam: (page) => page.next,
    select: ({ pages }) => pages.flatMap((page) => page.entries),
    retry: false,
    refetchInterval: 60_000,
  });

export const usePlatformActivity = () => usePages<PlatformEntry>("activity");
export const useLogins = () => usePages<LoginEntry>("logins");
