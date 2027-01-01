"use client";

import { useFormatter, useTranslations } from "next-intl";

import { DataTable } from "@/components/ui/data-table";
import type { Role } from "@/features/workspace/permissions";

import { Empty } from "./page";

export const ACTIVITY_KINDS = [
  "company_created",
  "company_updated",
  "project_created",
  "project_updated",
  "project_deleted",
  "design_created",
  "design_saved",
  "design_sent",
  "design_approved",
  "design_returned",
  "design_deleted",
  "photo_added",
  "photo_removed",
  "machine_added",
  "machine_updated",
  "machine_removed",
  "member_invited",
  "invitation_cancelled",
  "member_joined",
  "role_changed",
  "member_removed",
  // Only in the examples of the admin panel.
  "company_suspended",
  "company_reactivated",
  "plan_changed",
] as const;

export type ActivityItem = {
  id: string | number;
  at: string;
  actor: string;
  kind: (typeof ACTIVITY_KINDS)[number];
  target: string;
  /** The role that a person was given. */
  role?: Role | null;
};

function useSentence() {
  const t = useTranslations("activityKinds");
  const roles = useTranslations("roles");
  return ({ kind, target, role }: ActivityItem) =>
    t(kind, { target, role: role ? roles(role) : "none" });
}

export function ActivityText({ item }: { item: ActivityItem }) {
  const sentence = useSentence();
  return (
    <span className="min-w-0 break-words">
      <span className="block">{sentence(item)}</span>
      <span className="text-xs text-ink-muted">
        {item.actor}, <DateText value={item.at} time />
      </span>
    </span>
  );
}

/** In the time zone of the reader. Only for pages drawn in the browser, which knows the zone. */
export function DateText({ value, time }: { value: string; time?: boolean }) {
  const format = useFormatter();
  return (
    <time dateTime={value} className="whitespace-nowrap">
      {format.dateTime(new Date(value), {
        dateStyle: "medium",
        timeStyle: time ? "short" : undefined,
        timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      })}
    </time>
  );
}

type ActivityTableProps<Item> = {
  items: Item[];
  /** Adds a column with the name of the company. */
  companyOf?: (item: Item) => string;
};

export function ActivityTable<Item extends ActivityItem>({
  items,
  companyOf,
}: ActivityTableProps<Item>) {
  const t = useTranslations("activity");
  const sentence = useSentence();
  return (
    <DataTable
      label={t("title")}
      rows={items}
      rowKey={(item) => String(item.id)}
      search={(item) => `${sentence(item)} ${item.actor}`}
      empty={<Empty title={t("emptyTitle")}>{t("emptyText")}</Empty>}
      columns={[
        { key: "what", label: t("what"), cell: sentence, className: "min-w-56" },
        ...(companyOf
          ? [{ key: "company", label: t("company"), cell: companyOf, sort: companyOf }]
          : []),
        { key: "who", label: t("who"), cell: (item) => item.actor, sort: (item) => item.actor },
        {
          key: "when",
          label: t("when"),
          cell: (item) => <DateText value={item.at} time />,
          sort: (item) => item.at,
        },
      ]}
    />
  );
}
