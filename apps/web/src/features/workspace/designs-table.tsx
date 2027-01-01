"use client";

import { useTranslations } from "next-intl";
import type { ReactNode } from "react";

import { DateText } from "@/components/app/activity";
import { Badge, type Tone } from "@/components/ui/badge";
import { DataTable } from "@/components/ui/data-table";
import { latest, titleOf } from "@/demo/store";
import type { Design, DesignStatus } from "@/demo/types";
import { Link } from "@/i18n/routing";

import { useCompany } from "./use-company";

const TONES: Record<DesignStatus, Tone> = { draft: "neutral", in_review: "warn", approved: "good" };

export function StatusBadge({ status }: { status: DesignStatus }) {
  const t = useTranslations("status");
  return <Badge tone={TONES[status]}>{t(status)}</Badge>;
}

export function DesignsTable({ designs, empty }: { designs: Design[]; empty: ReactNode }) {
  const t = useTranslations("designs");
  const { path, projects } = useCompany();
  const projectName = (design: Design) =>
    projects.find((project) => project.id === design.projectId)?.name ?? "";
  return (
    <DataTable
      label={t("title")}
      rows={designs}
      rowKey={(design) => design.id}
      search={(design) => `${titleOf(design)} ${projectName(design)}`}
      empty={empty}
      columns={[
        {
          key: "name",
          label: t("name"),
          sort: titleOf,
          cell: (design) => (
            <Link
              href={`${path}/designs/${design.id}`}
              className="flex items-center gap-3 font-medium hover:text-brand-ink hover:underline"
            >
              <span
                aria-hidden
                className="size-5 shrink-0 rounded border border-line"
                style={{
                  background: latest(design).settings.colors?.[0]?.display_hex ?? "#1B2A49",
                }}
              />
              {titleOf(design)}
            </Link>
          ),
        },
        { key: "project", label: t("project"), cell: projectName, sort: projectName },
        {
          key: "status",
          label: t("status"),
          cell: (design) => <StatusBadge status={design.status} />,
          sort: (design) => design.status,
        },
        {
          key: "version",
          label: t("version"),
          cell: (design) => latest(design).number,
          className: "tabular-nums",
        },
        {
          key: "saved",
          label: t("saved"),
          cell: (design) => <DateText value={latest(design).savedAt} time />,
          sort: (design) => latest(design).savedAt,
        },
      ]}
    />
  );
}
