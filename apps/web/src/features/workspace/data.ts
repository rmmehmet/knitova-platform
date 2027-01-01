import { useInfiniteQuery, useQuery } from "@tanstack/react-query";

import type { ActivityItem } from "@/components/app/activity";
import { api } from "@/features/session/api";

/** What the people of the company typed. Nothing in it is verified. */
export type Machine = {
  id: string;
  name: string;
  manufacturer: string;
  model: string;
  gauge: string;
  /** Needles of one bed that one piece of fabric can use. */
  needles: number | null;
  yarn_carriers: number | null;
};

export const useMachines = (companyId: string) =>
  useQuery({
    queryKey: ["machines", companyId],
    queryFn: () => api<Machine[]>("GET", `/companies/${companyId}/machines`),
    retry: false,
  });

type Page = { entries: ActivityItem[]; next: number | null };

/** Newest first, one page at a time. The API leaves out what this person may not see. */
export const useActivity = (companyId?: string) =>
  useInfiniteQuery({
    queryKey: ["activity", companyId],
    queryFn: ({ pageParam }) =>
      api<Page>(
        "GET",
        `/companies/${companyId}/activity${pageParam === null ? "" : `?before=${pageParam}`}`,
      ),
    initialPageParam: null as number | null,
    getNextPageParam: (page) => page.next,
    select: ({ pages }) => pages.flatMap((page) => page.entries),
    enabled: Boolean(companyId),
    retry: false,
    // Colleagues work at the same time.
    refetchInterval: 60_000,
  });
