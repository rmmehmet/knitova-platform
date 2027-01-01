"use client";

import { Pencil, Plus, Trash2 } from "lucide-react";
import { useParams } from "next/navigation";
import { useTranslations } from "next-intl";
import { useState } from "react";
import { toast } from "sonner";
import { z } from "zod";

import { ActivityTable, ActivityText, DateText } from "@/components/app/activity";
import { FormDialog } from "@/components/app/form-dialog";
import { Empty, Note, PageHeader, Panel } from "@/components/app/page";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DataTable } from "@/components/ui/data-table";
import { ConfirmDialog } from "@/components/ui/dialog";
import { EntityForm } from "@/components/ui/entity-form";
import { Select } from "@/components/ui/field";
import { demo } from "@/demo/store";
import type { Project } from "@/features/designs/types";
import {
  api,
  type Member,
  useAttempt,
  useErrorText,
  useMembers,
  useRefresh,
  useSession,
} from "@/features/session/api";
import { Link, useRouter } from "@/i18n/routing";

import { DesignsTable, StatusBadge } from "./designs-table";
import { Invitations, InviteButton } from "./invitations";
import { ROLES } from "./permissions";
import { useCompany } from "./use-company";

const text = z.string().trim().min(1);

function NewDesignButton({ projectId }: { projectId?: string }) {
  const t = useTranslations("designs");
  const { path } = useCompany();
  return (
    <Button asChild variant="primary">
      <Link href={`${path}/designs/new${projectId ? `?project=${projectId}` : ""}`}>
        <Plus aria-hidden /> {t("new")}
      </Link>
    </Button>
  );
}

const PROJECT_SCHEMA = z.object({
  name: text.max(120),
  customer: z.string().trim().max(2000),
  description: z.string().trim().max(2000),
});

/** Create a project, or change the given one. */
function ProjectDialog({
  project,
  open,
  onOpenChange,
}: {
  project?: Project;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const t = useTranslations("projects");
  const { company, path } = useCompany();
  const router = useRouter();
  const refresh = useRefresh();
  const list = `/companies/${company.id}/projects`;
  return (
    <FormDialog
      open={open}
      onOpenChange={onOpenChange}
      title={t(project ? "edit" : "new")}
      schema={PROJECT_SCHEMA}
      defaultValues={{
        name: project?.name ?? "",
        customer: project?.customer ?? "",
        description: project?.description ?? "",
      }}
      fields={[
        { name: "name", label: t("name") },
        { name: "customer", label: t("customer"), hint: t("optional") },
        { name: "description", label: t("description"), hint: t("optional"), type: "textarea" },
      ]}
      submitLabel={t(project ? "save" : "create")}
      onSubmit={async (values) => {
        if (project) {
          await api("PATCH", `${list}/${project.id}`, values);
          toast(t("changed"));
        } else {
          const created = await api<Project>("POST", list, values);
          demo.log(company.id, "project_created", created.name);
          // The page of the project needs the new list.
          await refresh();
          router.push(`${path}/projects/${created.id}`);
        }
        await refresh();
      }}
    />
  );
}

function NewProject({ primary }: { primary?: boolean }) {
  const t = useTranslations("projects");
  const [open, setOpen] = useState(false);
  return (
    <>
      <Button variant={primary ? "primary" : "secondary"} onClick={() => setOpen(true)}>
        <Plus aria-hidden /> {t("new")}
      </Button>
      <ProjectDialog open={open} onOpenChange={setOpen} />
    </>
  );
}

export function DashboardPage() {
  const t = useTranslations("dashboard");
  const { path, may, designs, projects, activity } = useCompany();
  const waiting = designs.filter((design) => design.status === "in_review");
  const recent = designs.slice(0, 5); // The API lists the last saved first.
  return (
    <>
      <PageHeader
        title={t("title")}
        description={t("summary", { projects: projects.length, designs: designs.length })}
        actions={may("editDesigns") && projects.length > 0 && <NewDesignButton />}
      />
      {projects.length === 0 ? (
        <Empty
          title={t("startTitle")}
          action={may("editDesigns") && <NewProject primary />}
        >
          {t("startText")}
        </Empty>
      ) : (
        <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
          <div className="grid grid-cols-[minmax(0,1fr)] gap-5">
            <Panel
              title={t("recent")}
              action={
                <Link href={`${path}/designs`} className="text-sm text-brand-ink hover:underline">
                  {t("all")}
                </Link>
              }
            >
              {recent.length === 0 ? (
                <p className="p-4 text-sm text-ink-muted">{t("noDesigns")}</p>
              ) : (
                <ul className="divide-y divide-line">
                  {recent.map((design) => (
                    <li key={design.id}>
                      <Link
                        href={`${path}/designs/${design.id}`}
                        className="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-3 text-sm hover:bg-canvas"
                      >
                        <span className="min-w-40 flex-1 font-medium">{design.title}</span>
                        <StatusBadge status={design.status} />
                        <span className="text-ink-muted">
                          <DateText value={design.saved_at} />
                        </span>
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </Panel>
            <Panel title={t("waiting")}>
              {waiting.length === 0 ? (
                <p className="p-4 text-sm text-ink-muted">{t("nothingWaiting")}</p>
              ) : (
                <ul className="divide-y divide-line">
                  {waiting.map((design) => (
                    <li key={design.id} className="flex items-center gap-4 px-4 py-3 text-sm">
                      <span className="flex-1 font-medium">{design.title}</span>
                      <Button asChild>
                        <Link href={`${path}/designs/${design.id}`}>{t("open")}</Link>
                      </Button>
                    </li>
                  ))}
                </ul>
              )}
            </Panel>
          </div>
          <Panel
            title={t("activity")}
            action={
              <Link href={`${path}/activity`} className="text-sm text-brand-ink hover:underline">
                {t("all")}
              </Link>
            }
          >
            <ul className="divide-y divide-line text-sm">
              {activity.slice(0, 6).map((item) => (
                <li key={item.id} className="px-4 py-3">
                  <ActivityText item={item} />
                </li>
              ))}
            </ul>
          </Panel>
        </div>
      )}
    </>
  );
}

export function ProjectsPage() {
  const t = useTranslations("projects");
  const { path, may, projects, designs } = useCompany();
  const count = (id: string) => designs.filter((design) => design.project_id === id).length;
  return (
    <>
      <PageHeader
        title={t("title")}
        description={t("text")}
        actions={may("editDesigns") && projects.length > 0 && <NewProject primary />}
      />
      <DataTable
        label={t("title")}
        rows={projects}
        rowKey={(project) => project.id}
        search={(project) => `${project.name} ${project.customer}`}
        empty={
          <Empty title={t("emptyTitle")} action={may("editDesigns") && <NewProject primary />}>
            {t("emptyText")}
          </Empty>
        }
        columns={[
          {
            key: "name",
            label: t("name"),
            sort: (project) => project.name,
            cell: (project) => (
              <Link
                href={`${path}/projects/${project.id}`}
                className="font-medium hover:text-brand-ink hover:underline"
              >
                {project.name}
              </Link>
            ),
          },
          {
            key: "customer",
            label: t("customer"),
            cell: (project) => project.customer || "–",
            sort: (project) => project.customer,
          },
          {
            key: "designs",
            label: t("designs"),
            cell: (project) => count(project.id),
            sort: (project) => count(project.id),
            className: "tabular-nums",
          },
          {
            key: "created",
            label: t("created"),
            cell: (project) => <DateText value={project.created_at} />,
            sort: (project) => project.created_at,
          },
        ]}
      />
    </>
  );
}

export function ProjectPage() {
  const t = useTranslations("projects");
  const missing = useTranslations("notFound");
  const { id } = useParams<{ id: string }>();
  const { company, path, may, projects, designs } = useCompany();
  const router = useRouter();
  const [deleting, setDeleting] = useState(false);
  const [editing, setEditing] = useState(false);
  const attempt = useAttempt();
  const refresh = useRefresh();
  const project = projects.find((item) => item.id === id);
  if (!project) {
    return (
      <Empty
        title={missing("title")}
        action={
          <Button asChild>
            <Link href={`${path}/projects`}>{t("back")}</Link>
          </Button>
        }
      >
        {missing("text")}
      </Empty>
    );
  }
  const own = designs.filter((design) => design.project_id === id);
  const remove = async () => {
    const address = `/companies/${company.id}/projects/${id}`;
    if (!(await attempt(() => api("DELETE", address)))) return;
    demo.log(company.id, "project_deleted", project.name);
    router.push(`${path}/projects`);
    await refresh();
  };
  return (
    <>
      <nav aria-label={t("breadcrumbs")} className="mb-2 text-sm text-ink-muted">
        <Link href={`${path}/projects`} className="hover:text-ink hover:underline">
          {t("title")}
        </Link>{" "}
        / {project.name}
      </nav>
      <PageHeader
        title={project.name}
        description={[project.customer, project.description].filter(Boolean).join(". ")}
        actions={
          may("editDesigns") && (
            <>
              <Button onClick={() => setEditing(true)}>
                <Pencil aria-hidden /> {t("edit")}
              </Button>
              <Button variant="danger" onClick={() => setDeleting(true)}>
                <Trash2 aria-hidden /> {t("delete")}
              </Button>
              {own.length > 0 && <NewDesignButton projectId={id} />}
            </>
          )
        }
      />
      <DesignsTable
        designs={own}
        empty={
          <Empty
            title={t("noDesignsTitle")}
            action={may("editDesigns") && <NewDesignButton projectId={id} />}
          >
            {t("noDesignsText")}
          </Empty>
        }
      />
      <ConfirmDialog
        open={deleting}
        onOpenChange={setDeleting}
        title={t("deleteTitle", { name: project.name })}
        description={t("deleteText", { count: own.length })}
        confirmLabel={t("delete")}
        onConfirm={() => void remove()}
      />
      <ProjectDialog project={project} open={editing} onOpenChange={setEditing} />
    </>
  );
}

export function DesignsPage() {
  const t = useTranslations("designs");
  const { may, designs, projects } = useCompany();
  const canStart = may("editDesigns") && projects.length > 0;
  return (
    <>
      <PageHeader
        title={t("title")}
        description={t("text")}
        actions={canStart && designs.length > 0 && <NewDesignButton />}
      />
      <DesignsTable
        designs={designs}
        empty={
          <Empty
            title={t("emptyTitle")}
            action={canStart ? <NewDesignButton /> : may("editDesigns") && <NewProject primary />}
          >
            {projects.length > 0 ? t("emptyText") : t("projectFirst")}
          </Empty>
        }
      />
    </>
  );
}

export function MachinesPage() {
  const t = useTranslations("machines");
  const { company, may, machines } = useCompany();
  const [open, setOpen] = useState(false);
  const add = may("manageMachines") && (
    <Button variant="primary" onClick={() => setOpen(true)}>
      <Plus aria-hidden /> {t("add")}
    </Button>
  );
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} actions={machines.length > 0 && add} />
      <Note>{t("unverified")}</Note>
      <DataTable
        label={t("title")}
        rows={machines}
        rowKey={(machine) => machine.id}
        empty={
          <Empty title={t("emptyTitle")} action={add}>
            {t("emptyText")}
          </Empty>
        }
        columns={[
          { key: "name", label: t("name"), cell: (machine) => machine.name },
          { key: "manufacturer", label: t("manufacturer"), cell: (machine) => machine.manufacturer },
          { key: "model", label: t("model"), cell: (machine) => machine.model || "–" },
          { key: "gauge", label: t("gauge"), cell: (machine) => machine.gauge || "–" },
          { key: "state", label: t("state"), cell: () => <Badge tone="warn">{t("notVerified")}</Badge> },
          ...(may("manageMachines")
            ? [
                {
                  key: "remove",
                  label: "",
                  className: "text-right",
                  cell: (machine: (typeof machines)[number]) => (
                    <Button
                      variant="ghost"
                      size="icon"
                      aria-label={t("remove", { name: machine.name })}
                      onClick={() => {
                        demo.removeMachine(machine.id);
                        toast(t("removed", { name: machine.name }));
                      }}
                    >
                      <Trash2 aria-hidden />
                    </Button>
                  ),
                },
              ]
            : []),
        ]}
      />
      <FormDialog
        open={open}
        onOpenChange={setOpen}
        title={t("add")}
        description={t("addText")}
        schema={z.object({
          name: text,
          manufacturer: text,
          model: z.string().trim(),
          gauge: z.string().trim(),
        })}
        defaultValues={{ name: "", manufacturer: "SHIMA SEIKI", model: "", gauge: "" }}
        fields={[
          { name: "name", label: t("name"), hint: t("nameHint") },
          { name: "manufacturer", label: t("manufacturer") },
          { name: "model", label: t("model"), hint: t("plateHint") },
          { name: "gauge", label: t("gauge"), hint: t("plateHint") },
        ]}
        submitLabel={t("add")}
        onSubmit={(values) => demo.addMachine(company.id, values)}
      />
    </>
  );
}

export function TeamPage() {
  const t = useTranslations("team");
  const roles = useTranslations("roles");
  const errorText = useErrorText();
  const { data: me } = useSession();
  const { company, role, may } = useCompany();
  const { data: members, error, refetch } = useMembers(company.id);
  const attempt = useAttempt();
  const refresh = useRefresh();
  const [busy, setBusy] = useState(false);
  const [removing, setRemoving] = useState<Member | null>(null);
  const manage = may("manageMembers");
  const owners = members?.filter((member) => member.role === "owner").length;
  // The API enforces the same: an admin cannot change an owner, and the last owner always stays.
  const locked = (member: Member) =>
    !manage || (member.role === "owner" && (role !== "owner" || owners === 1));
  const available = ROLES.filter((item) => item !== "owner" || role === "owner");
  const change = async (member: Member, method: "PATCH" | "DELETE", body?: object) => {
    setBusy(true);
    const path = `/companies/${company.id}/members/${member.user_id}`;
    if (await attempt(() => api(method, path, body))) {
      toast(t(method === "PATCH" ? "roleChanged" : "removed"));
    }
    await refresh();
    setBusy(false);
  };

  return (
    <>
      <PageHeader
        title={t("title")}
        description={t("text")}
        actions={manage && <InviteButton roles={available} />}
      />
      <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
        {!members && error && (
          <Empty
            title={t("loadErrorTitle")}
            action={<Button onClick={() => void refetch()}>{t("retry")}</Button>}
          >
            {errorText(error)}
          </Empty>
        )}
        {!members && !error && <p className="text-sm text-ink-muted">{t("loading")}</p>}
        {members && (
          <DataTable
            label={t("title")}
            rows={members}
            rowKey={(member) => member.user_id}
            search={(member) => `${member.name} ${member.email}`}
            empty={null}
            columns={[
              {
                key: "name",
                label: t("name"),
                sort: (member) => member.name,
                cell: (member) => (
                  <>
                    <span className="font-medium">{member.name}</span>{" "}
                    {member.user_id === me?.id && <Badge>{t("you")}</Badge>}
                    <span className="block text-ink-muted">{member.email}</span>
                  </>
                ),
              },
              {
                key: "role",
                label: t("role"),
                cell: (member) =>
                  locked(member) ? (
                    roles(member.role)
                  ) : (
                    <Select
                      aria-label={t("roleOf", { name: member.name })}
                      className="w-36"
                      value={member.role}
                      disabled={busy}
                      onChange={(event) =>
                        void change(member, "PATCH", { role: event.target.value })
                      }
                    >
                      {available.map((value) => (
                        <option key={value} value={value}>
                          {roles(value)}
                        </option>
                      ))}
                    </Select>
                  ),
              },
              {
                key: "joined",
                label: t("joined"),
                cell: (member) => <DateText value={member.joined_at} />,
                sort: (member) => member.joined_at,
              },
              ...(manage
                ? [
                    {
                      key: "remove",
                      label: "",
                      className: "text-right",
                      cell: (member: Member) =>
                        !locked(member) && (
                          <Button
                            variant="ghost"
                            size="icon"
                            aria-label={t("remove", { name: member.name })}
                            onClick={() => setRemoving(member)}
                          >
                            <Trash2 aria-hidden />
                          </Button>
                        ),
                    },
                  ]
                : []),
            ]}
          />
        )}
        {manage && <Invitations mayCancelOwners={role === "owner"} />}
        <Panel title={t("rolesTitle")}>
          <dl className="grid gap-x-8 gap-y-4 p-4 text-sm sm:grid-cols-2 xl:grid-cols-3">
            {ROLES.map((item) => (
              <div key={item}>
                <dt className="font-medium">{roles(item)}</dt>
                <dd className="text-ink-muted">{t(`roleTexts.${item}`)}</dd>
              </div>
            ))}
          </dl>
        </Panel>
      </div>
      <ConfirmDialog
        open={removing !== null}
        onOpenChange={() => setRemoving(null)}
        title={t("removeTitle", { name: removing?.name ?? "" })}
        description={t("removeText")}
        confirmLabel={t("removeConfirm")}
        onConfirm={() => removing && void change(removing, "DELETE")}
      />
    </>
  );
}

export function ActivityPage() {
  const t = useTranslations("activity");
  const { activity } = useCompany();
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      <ActivityTable items={activity} />
    </>
  );
}

export function SettingsPage() {
  const t = useTranslations("companySettings");
  const { company, may } = useCompany();
  const refresh = useRefresh();
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      <div className="grid max-w-3xl gap-6">
        <Panel title={t("details")}>
          <div className="p-4">
            <EntityForm
              key={company.id}
              schema={z.object({ name: text.max(120), country: text.max(120) })}
              defaultValues={{ name: company.name, country: company.country }}
              fields={[
                { name: "name", label: t("name") },
                { name: "country", label: t("country") },
              ]}
              submitLabel={t("save")}
              disabled={!may("manageCompany")}
              onSubmit={async (values) => {
                await api("PATCH", `/companies/${company.id}`, values);
                await refresh();
                toast(t("saved"));
              }}
            />
          </div>
        </Panel>
        <Panel title={t("subscription")}>
          <div className="grid gap-1 p-4 text-sm">
            <p className="text-ink-muted">{t("billing")}</p>
          </div>
        </Panel>
      </div>
    </>
  );
}
