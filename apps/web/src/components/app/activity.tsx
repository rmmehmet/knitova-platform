"use client";

import { useFormatter, useTranslations } from "next-intl";

import { DataTable } from "@/components/ui/data-table";
import { useDemo } from "@/demo/store";
import type { Activity } from "@/demo/types";

import { Empty } from "./page";

export function ActivityText({ item }: { item: Activity }) {
  const t = useTranslations("activityKinds");
  return (
    <span className="min-w-0 break-words">
      <span className="block">{t(item.kind, { target: item.target })}</span>
      <span className="text-xs text-ink-muted">
        {item.actor}, <DateText value={item.at} time />
      </span>
    </span>
  );
}

export function DateText({ value, time }: { value: string; time?: boolean }) {
  const format = useFormatter();
  return (
    <time dateTime={value} className="whitespace-nowrap">
      {format.dateTime(new Date(value), {
        dateStyle: "medium",
        timeStyle: time ? "short" : undefined,
      })}
    </time>
  );
}

export function ActivityTable({ items, showCompany }: { items: Activity[]; showCompany?: boolean }) {
  const t = useTranslations("activity");
  const kinds = useTranslations("activityKinds");
  const { companies } = useDemo();
  const companyName = (id: string) => companies.find((company) => company.id === id)?.name ?? id;
  return (
    <DataTable
      label={t("title")}
      rows={items}
      rowKey={(item) => item.id}
      search={(item) => `${kinds(item.kind, { target: item.target })} ${item.actor}`}
      empty={<Empty title={t("emptyTitle")}>{t("emptyText")}</Empty>}
      columns={[
        {
          key: "what",
          label: t("what"),
          cell: (item) => kinds(item.kind, { target: item.target }),
          className: "min-w-56",
        },
        ...(showCompany
          ? [
              {
                key: "company",
                label: t("company"),
                cell: (item: Activity) => companyName(item.companyId),
                sort: (item: Activity) => companyName(item.companyId),
              },
            ]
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
