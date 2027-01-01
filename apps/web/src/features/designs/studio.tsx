"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { CircleAlert, Download, History, Save, Trash2, TriangleAlert } from "lucide-react";
import { useFormatter, useLocale, useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { toast } from "sonner";

import { DateText } from "@/components/app/activity";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/dialog";
import { Menu, MenuItem, MenuLabel } from "@/components/ui/menu";
import { demo, latest, slugFor } from "@/demo/store";
import type { Design } from "@/demo/types";
import { StatusBadge } from "@/features/workspace/designs-table";
import { useCompany } from "@/features/workspace/use-company";
import { Link, useRouter } from "@/i18n/routing";
import { cn } from "@/lib/cn";

import { type DesignPreview, downloadPackage, EngineOffline, fetchPreview, SettingsProblem } from "./engine";
import { FabricDrawing } from "./fabric-drawing";
import { type Draft, SettingsForm } from "./settings-form";

function useSettled<Value>(value: Value, milliseconds: number) {
  const [settled, setSettled] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setSettled(value), milliseconds);
    return () => clearTimeout(timer);
  }, [value, milliseconds]);
  return settled;
}

const draftOf = ({ settings, motif }: Draft): Draft => ({ settings, motif });

/** Settings, drawing and checks side by side. Every number comes from the Knit Engine. */
export function Studio({ design }: { design: Design }) {
  const t = useTranslations("studio");
  const language = useLocale();
  const router = useRouter();
  const { path, may, projects } = useCompany();
  const saved = latest(design);
  const [draft, setDraft] = useState<Draft>(() => draftOf(saved));
  const [restored, setRestored] = useState(0);
  const [deleting, setDeleting] = useState(false);
  const [downloading, setDownloading] = useState(false);

  const canEdit = may("editDesigns");
  const changed = JSON.stringify(draft) !== JSON.stringify(draftOf(saved));
  const project = projects.find((item) => item.id === design.projectId);

  const settled = useSettled(draft, 300);
  const { data: current, error, isFetching, refetch } = useQuery({
    queryKey: ["preview", settled, language],
    queryFn: ({ signal }) => fetchPreview({ ...settled, language }, signal),
    placeholderData: keepPreviousData,
    staleTime: Infinity,
    retry: false,
    refetchOnWindowFocus: false,
  });
  // Keep the last good drawing in view while the settings have an error.
  const [data, setData] = useState(current);
  if (current && current !== data) setData(current);

  useEffect(() => {
    if (!changed) return;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [changed]);

  const save = () => {
    if (!draft.settings.title.trim()) {
      toast.error(t("nameNeeded"));
      return;
    }
    demo.saveDesign(design.id, draft.settings, draft.motif);
    toast(t("saved", { number: saved.number + 1 }));
  };

  const download = async () => {
    setDownloading(true);
    try {
      await downloadPackage({ ...draft, language }, slugFor(draft.settings.title, []));
    } catch (problem) {
      toast.error(problem instanceof SettingsProblem ? problem.messages.join(" ") : t("offlineTitle"));
    } finally {
      setDownloading(false);
    }
  };

  const setStatus = (status: Design["status"]) => {
    if (changed) {
      toast.error(t("saveFirst"));
      return;
    }
    demo.setDesignStatus(design.id, status);
    toast(t(`statusSet.${status}`));
  };

  return (
    <div className="grid gap-4">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
        <div className="mr-auto min-w-0">
          <p className="text-sm text-ink-muted">
            <Link href={`${path}/designs`} className="hover:text-ink hover:underline">
              {t("designs")}
            </Link>
            {project && (
              <>
                {" / "}
                <Link
                  href={`${path}/projects/${project.id}`}
                  className="hover:text-ink hover:underline"
                >
                  {project.name}
                </Link>
              </>
            )}
          </p>
          <h1 className="flex flex-wrap items-center gap-3 font-display text-2xl font-semibold">
            <span className="min-w-0 break-words">{draft.settings.title || t("untitled")}</span>
            <StatusBadge status={design.status} />
          </h1>
        </div>
        <span className="text-sm text-ink-muted">
          {changed ? t("unsaved") : t("versionSaved", { number: saved.number })}
        </span>
        <Menu
          trigger={
            <Button>
              <History aria-hidden /> {t("versions")}
            </Button>
          }
        >
          <MenuLabel>{t("versionsHint")}</MenuLabel>
          {[...design.versions].reverse().map((version) => (
            <MenuItem
              key={version.number}
              disabled={!canEdit}
              onSelect={() => {
                setDraft(draftOf(version));
                setRestored(restored + 1);
              }}
            >
              <span>
                <span className="block">{t("version", { number: version.number })}</span>
                <span className="text-xs text-ink-muted">
                  {version.author}, <DateText value={version.savedAt} time />
                </span>
              </span>
            </MenuItem>
          ))}
        </Menu>
        {canEdit && (
          <>
            <Button size="icon" aria-label={t("delete")} onClick={() => setDeleting(true)}>
              <Trash2 aria-hidden />
            </Button>
            <Button variant={changed ? "primary" : "secondary"} onClick={save} disabled={!changed}>
              <Save aria-hidden /> {t("save")}
            </Button>
            {design.status === "draft" && (
              <Button onClick={() => setStatus("in_review")}>{t("send")}</Button>
            )}
          </>
        )}
        {may("reviewDesigns") && design.status === "in_review" && (
          <>
            <Button onClick={() => setStatus("draft")}>{t("return")}</Button>
            <Button variant="primary" onClick={() => setStatus("approved")}>
              {t("approve")}
            </Button>
          </>
        )}
        {may("exportDesigns") && (
          <Button onClick={download} disabled={downloading || !data?.can_export || Boolean(error)}>
            <Download aria-hidden /> {downloading ? t("preparing") : t("download")}
          </Button>
        )}
      </div>

      <div className="grid items-stretch overflow-hidden rounded-lg border border-line bg-surface lg:max-xl:grid-rows-[32rem_auto] xl:h-[calc(100dvh-14.5rem)] xl:min-h-[34rem] lg:grid-cols-[18rem_minmax(0,1fr)] xl:grid-cols-[19rem_minmax(0,1fr)_19rem]">
        <div className="min-h-0 overflow-y-auto border-line max-lg:order-2 max-lg:border-t lg:border-r">
          <SettingsForm key={restored} draft={draft} onChange={setDraft} disabled={!canEdit} />
        </div>
        <div
          className="relative flex h-[60dvh] min-w-0 flex-col max-lg:order-1 lg:h-auto lg:min-h-0"
          aria-busy={isFetching}
        >
          {error && <EngineMessage error={error} onRetry={() => void refetch()} />}
          {data ? (
            <div className={cn("min-h-0 flex-1 transition-opacity", error && "opacity-40")}>
              <FabricDrawing preview={data} />
            </div>
          ) : (
            !error && <p className="p-6 text-sm text-ink-muted">{t("calculating")}</p>
          )}
        </div>
        <div className="min-h-0 overflow-y-auto border-line max-xl:border-t max-lg:order-3 lg:max-xl:col-span-2 xl:border-l">
          {data && !error && <Checks preview={data} />}
        </div>
      </div>
      <p className="text-sm text-ink-muted">{t("notice")}</p>

      <ConfirmDialog
        open={deleting}
        onOpenChange={setDeleting}
        title={t("deleteTitle", { name: saved.settings.title })}
        description={t("deleteText")}
        confirmLabel={t("delete")}
        onConfirm={() => {
          router.push(`${path}/designs`);
          demo.removeDesign(design.id);
        }}
      />
    </div>
  );
}

function EngineMessage({ error, onRetry }: { error: Error; onRetry: () => void }) {
  const t = useTranslations("studio");
  const offline = error instanceof EngineOffline || !(error instanceof SettingsProblem);
  return (
    <div role="alert" className="border-b border-line bg-danger-wash p-4 text-sm text-danger-ink">
      <p className="font-semibold">{offline ? t("offlineTitle") : t("settingsTitle")}</p>
      {offline ? (
        <>
          <p className="mt-1">{t("offlineText")}</p>
          <code className="mt-2 block text-xs break-all">{t("offlineCommand")}</code>
          <Button className="mt-3" onClick={onRetry}>
            {t("retry")}
          </Button>
        </>
      ) : (
        <ul className="mt-1 grid gap-1">
          {error.messages.map((message) => (
            <li key={message}>{message}</li>
          ))}
        </ul>
      )}
    </div>
  );
}

function Checks({ preview }: { preview: DesignPreview }) {
  const t = useTranslations("studio");
  const names = useTranslations("sections");
  const format = useFormatter();
  const millimetres = (value: number) =>
    format.number(value, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const signed = (value: number) =>
    format.number(value, {
      minimumFractionDigits: 1,
      maximumFractionDigits: 1,
      signDisplay: "exceptZero",
    });

  return (
    <div className="divide-y divide-line text-sm">
      <section className="p-4" aria-live="polite">
        <h2 className="font-semibold">{t("checks")}</h2>
        {preview.problems.length === 0 && <p className="mt-2 text-ink-muted">{t("noProblems")}</p>}
        <ul className="mt-2 grid gap-3">
          {preview.problems.map((problem, index) => {
            const Icon = problem.severity === "error" ? CircleAlert : TriangleAlert;
            return (
              <li key={index} className="flex gap-2.5">
                <Icon
                  aria-hidden
                  className={cn(
                    "mt-0.5 size-4 shrink-0",
                    problem.severity === "error" ? "text-danger-ink" : "text-warn-ink",
                  )}
                />
                <div className="min-w-0">
                  <p className="font-medium">{problem.heading}</p>
                  <p className="text-ink-muted">{problem.advice}</p>
                  {problem.locations && (
                    <details className="mt-1 text-xs text-ink-muted">
                      <summary>{t("where")}</summary>
                      <p className="mt-1">{problem.locations}</p>
                    </details>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
      </section>
      <section className="p-4">
        <h2 className="font-semibold">{t("notChecked")}</h2>
        <p className="mt-1 text-ink-muted">{t("notCheckedText", { checks: preview.not_checked.join(", ") })}</p>
      </section>
      <section className="p-4">
        <h2 className="font-semibold">{t("calculated")}</h2>
        <ul className="mt-2 grid gap-3">
          {preview.sections.map((section, index) => {
            const difference = preview.differences.find((item) => item.kind === section.kind);
            return (
              <li key={index}>
                <p className="font-medium tabular-nums">
                  {t("sectionSize", {
                    section: names(section.kind),
                    stitches: section.stitches,
                    rows: section.rows,
                  })}
                </p>
                <p className="text-ink-muted tabular-nums">
                  {millimetres(section.width_mm)} × {millimetres(section.height_mm)} mm
                </p>
                {difference && (
                  <p className="text-xs text-ink-muted tabular-nums">
                    {difference.width_mm === null
                      ? t("heightDifference", { height: signed(difference.height_mm) })
                      : t("difference", {
                          width: signed(difference.width_mm),
                          height: signed(difference.height_mm),
                        })}
                  </p>
                )}
              </li>
            );
          })}
        </ul>
        {(preview.leftover_stitches > 0 || preview.leftover_rows > 0) && (
          <p className="mt-3 text-warn-ink">
            {t("leftover", { stitches: preview.leftover_stitches, rows: preview.leftover_rows })}
          </p>
        )}
      </section>
      <section className="p-4">
        <h2 className="font-semibold">{t("facts")}</h2>
        <dl className="mt-2 grid gap-2">
          {preview.facts.map(({ label, value }) => (
            <div key={label}>
              <dt className="text-xs text-ink-muted">{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
      </section>
      <section className="p-4">
        <h2 className="font-semibold">{t("yarns")}</h2>
        <ol className="mt-2 grid gap-2">
          {preview.colors.map((color, index) => (
            <li key={color.name} className="flex items-center gap-2.5">
              <span
                aria-hidden
                className="size-5 rounded border border-line"
                style={{ background: color.display_hex }}
              />
              {index + 1}. {color.name}
              <span className="ml-auto text-xs text-ink-muted">{color.display_hex}</span>
            </li>
          ))}
        </ol>
      </section>
    </div>
  );
}
