"use client";

import { useParams, useSearchParams } from "next/navigation";
import { useTranslations } from "next-intl";
import { z } from "zod";

import { Empty, PageHeader, Panel } from "@/components/app/page";
import { Button } from "@/components/ui/button";
import { EntityForm } from "@/components/ui/entity-form";
import { SAMPLE_MOTIF_IMAGE } from "@/demo/sample-motif-image";
import { SEED, STARTING_SETTINGS } from "@/demo/seed";
import { demo } from "@/demo/store";
import { useCompany } from "@/features/workspace/use-company";
import { Link, useRouter } from "@/i18n/routing";

import { Studio } from "./studio";

export function DesignPage() {
  const t = useTranslations("notFound");
  const designsText = useTranslations("designs");
  const { id } = useParams<{ id: string }>();
  const { designs, path } = useCompany();
  const design = designs.find((item) => item.id === id);
  if (design) return <Studio key={design.id} design={design} />;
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

const MOTIF_EXAMPLE = SEED.designs[1].versions[0].settings;

export function NewDesignPage() {
  const t = useTranslations("newDesign");
  const { company, path, may, projects } = useCompany();
  const wanted = useSearchParams().get("project");
  const router = useRouter();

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
              onSubmit={({ name, projectId: project, start }) => {
                const motif = start === "motif";
                const settings = { ...(motif ? MOTIF_EXAMPLE : STARTING_SETTINGS), title: name };
                const id = demo.addDesign(
                  company.id,
                  project,
                  settings,
                  motif ? SAMPLE_MOTIF_IMAGE : undefined,
                );
                router.push(`${path}/designs/${id}`);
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
