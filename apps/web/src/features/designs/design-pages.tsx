"use client";

import { useParams, useSearchParams } from "next/navigation";
import { useLocale, useTranslations } from "next-intl";
import { z } from "zod";

import { Empty, PageHeader, Panel } from "@/components/app/page";
import { Button } from "@/components/ui/button";
import { EntityForm } from "@/components/ui/entity-form";
import { demo } from "@/demo/store";
import { api, ApiError, useErrorText, useRefresh } from "@/features/session/api";
import { useCompany } from "@/features/workspace/use-company";
import { Link, useRouter } from "@/i18n/routing";

import { useDesign } from "./data";
import { designBody } from "./engine";
import { MOTIF_SETTINGS, STARTING_SETTINGS } from "./examples";
import { SAMPLE_MOTIF_IMAGE } from "./sample-motif-image";
import { Studio } from "./studio";
import type { Design } from "./types";

export function DesignPage() {
  const t = useTranslations("notFound");
  const designsText = useTranslations("designs");
  const { id } = useParams<{ id: string }>();
  const { company, path } = useCompany();
  const shell = useTranslations("workspace");
  const errorText = useErrorText();
  const { data: design, error, refetch } = useDesign(company.id, id);
  if (design) return <Studio key={design.id} design={design} />;
  if (!error) return <p className="text-sm text-ink-muted">{shell("loading")}</p>;
  if (!(error instanceof ApiError) || error.code !== "not_found") {
    return (
      <Empty
        title={shell("loadErrorTitle")}
        action={<Button onClick={() => void refetch()}>{shell("retry")}</Button>}
      >
        {errorText(error)}
      </Empty>
    );
  }
  return (
    <Empty
      title={t("title")}
      action={
        <Button asChild>
          <Link href={`${path}/designs`}>{designsText("back")}</Link>
        </Button>
      }
    >
      {t("text")}
    </Empty>
  );
}

export function NewDesignPage() {
  const t = useTranslations("newDesign");
  const { company, path, may, projects } = useCompany();
  const wanted = useSearchParams().get("project");
  const router = useRouter();
  const language = useLocale();
  const refresh = useRefresh();

  if (!may("editDesigns") || projects.length === 0) {
    return (
      <Empty
        title={t("blockedTitle")}
        action={
          <Button asChild>
            <Link href={`${path}/projects`}>{t("toProjects")}</Link>
          </Button>
        }
      >
        {may("editDesigns") ? t("projectFirst") : t("noPermission")}
      </Empty>
    );
  }
  const projectId = projects.find((project) => project.id === wanted)?.id ?? projects[0].id;
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      <div className="grid max-w-4xl items-start gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <Panel>
          <div className="p-5">
            <EntityForm
              schema={z.object({
                name: z.string().trim().min(1),
                projectId: z.string(),
                start: z.enum(["plain", "motif"]),
              })}
              defaultValues={{ name: "", projectId, start: "plain" }}
              fields={[
                { name: "name", label: t("name") },
                {
                  name: "projectId",
                  label: t("project"),
                  options: projects.map(({ id, name }) => ({ value: id, label: name })),
                },
                {
                  name: "start",
                  label: t("start"),
                  hint: t("startHint"),
                  options: [
                    { value: "plain", label: t("plain") },
                    { value: "motif", label: t("motif") },
                  ],
                },
              ]}
              submitLabel={t("create")}
              onSubmit={async ({ name, projectId: project, start }) => {
                const motif = start === "motif";
                const settings = { ...(motif ? MOTIF_SETTINGS : STARTING_SETTINGS), title: name };
                const draft = { settings, motif: motif ? SAMPLE_MOTIF_IMAGE : undefined };
                const design = await api<Design>("POST", `/companies/${company.id}/designs`, {
                  ...designBody(draft, language),
                  project_id: project,
                });
                demo.log(company.id, "design_created", name);
                router.push(`${path}/designs/${design.id}`);
                await refresh();
              }}
            />
          </div>
        </Panel>
        <Panel title={t("plannedTitle")}>
          <p className="p-4 text-sm text-ink-muted">{t("plannedText")}</p>
        </Panel>
      </div>
    </>
  );
}
