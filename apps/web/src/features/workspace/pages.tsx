"use client";

import { Plus, Trash2, UserPlus } from "lucide-react";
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
import { demo, latest, titleOf, useDemo } from "@/demo/store";
import { type Member, type Role, ROLES } from "@/demo/types";
import { Link, useRouter } from "@/i18n/routing";

import { DesignsTable, StatusBadge } from "./designs-table";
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

function NewProject({ primary }: { primary?: boolean }) {
  const t = useTranslations("projects");
  const { company, path } = useCompany();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  return (
    <>
      <Button variant={primary ? "primary" : "secondary"} onClick={() => setOpen(true)}>
        <Plus aria-hidden /> {t("new")}
      </Button>
      <FormDialog
        open={open}
        onOpenChange={setOpen}
        title={t("new")}
        schema={z.object({ name: text, customer: z.string().trim(), description: z.string().trim() })}
        defaultValues={{ name: "", customer: "", description: "" }}
        fields={[
          { name: "name", label: t("name") },
          { name: "customer", label: t("customer"), hint: t("optional") },
          { name: "description", label: t("description"), hint: t("optional"), type: "textarea" },
        ]}
        submitLabel={t("create")}
        onSubmit={(values) => router.push(`${path}/projects/${demo.addProject(company.id, values)}`)}
      />
    </>
  );
}

export function DashboardPage() {
  const t = useTranslations("dashboard");
  const { path, may, designs, projects, activity } = useCompany();
  const waiting = designs.filter((design) => design.status === "in_review");
  const recent = [...designs]
    .sort((a, b) => latest(b).savedAt.localeCompare(latest(a).savedAt))
    .slice(0, 5);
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
                        <span className="min-w-40 flex-1 font-medium">{titleOf(design)}</span>
                        <StatusBadge status={design.status} />
                        <span className="text-ink-muted">
                          <DateText value={latest(design).savedAt} />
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
                      <span className="flex-1 font-medium">{titleOf(design)}</span>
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
  const count = (id: string) => designs.filter((design) => design.projectId === id).length;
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
            cell: (project) => <DateText value={project.createdAt} />,
            sort: (project) => project.createdAt,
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
  const { path, may, projects, designs } = useCompany();
  const router = useRouter();
  const [deleting, setDeleting] = useState(false);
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
  const own = designs.filter((design) => design.projectId === id);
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
        onConfirm={() => {
          router.push(`${path}/projects`);
          demo.removeProject(id);
        }}
      />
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
  const { user } = useDemo();
  const { company, role, may, members, invitations } = useCompany();
  const [inviting, setInviting] = useState(false);
  const [removing, setRemoving] = useState<Member | null>(null);
  const manage = may("manageMembers");
  const owners = members.filter((member) => member.role === "owner").length;
  // An admin cannot change an owner, and the last owner always stays.
  const locked = (member: Member) =>
    !manage || (member.role === "owner" && (role !== "owner" || owners === 1));
  const available = ROLES.filter((item) => item !== "owner" || role === "owner");
  const options = available.map((value) => ({ value, label: roles(value) }));

  return (
    <>
      <PageHeader
        title={t("title")}
        description={t("text")}
        actions={
          manage && (
            <Button variant="primary" onClick={() => setInviting(true)}>
              <UserPlus aria-hidden /> {t("invite")}
            </Button>
          )
        }
      />
      <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
        <DataTable
          label={t("title")}
          rows={members}
          rowKey={(member) => member.id}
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
                  {member.email === user.email && <Badge>{t("you")}</Badge>}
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
                    onChange={(event) => {
                      demo.changeRole(member.id, event.target.value as Role);
                      toast(t("roleChanged", { name: member.name }));
                    }}
                  >
                    {options.map(({ value, label }) => (
                      <option key={value} value={value}>
                        {label}
                      </option>
                    ))}
                  </Select>
                ),
            },
            {
              key: "joined",
              label: t("joined"),
              cell: (member) => <DateText value={member.joinedAt} />,
              sort: (member) => member.joinedAt,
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
        {invitations.length > 0 && (
          <Panel title={t("pending")}>
            <ul className="divide-y divide-line text-sm">
              {invitations.map((invitation) => (
                <li key={invitation.id} className="flex flex-wrap items-center gap-3 px-4 py-3">
                  <span className="min-w-48 flex-1 font-medium">{invitation.email}</span>
                  <Badge>{roles(invitation.role)}</Badge>
                  <Button asChild variant="ghost">
                    <Link href="/invite">{t("seeInvitation")}</Link>
                  </Button>
                  {manage && (
                    <Button onClick={() => demo.cancelInvitation(invitation.id)}>
                      {t("cancelInvitation")}
                    </Button>
                  )}
                </li>
              ))}
            </ul>
          </Panel>
        )}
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
      <FormDialog
        open={inviting}
        onOpenChange={setInviting}
        title={t("invite")}
        description={t("inviteText")}
        schema={z.object({ email: z.email(), role: z.enum(ROLES) })}
        defaultValues={{ email: "", role: "designer" as Role }}
        fields={[
          { name: "email", label: t("email"), type: "email", autoComplete: "off" },
          { name: "role", label: t("role"), options },
        ]}
        submitLabel={t("addInvitation")}
        onSubmit={({ email, role: invited }) => {
          demo.invite(company.id, email, invited);
          toast(t("invited"));
        }}
      />
      <ConfirmDialog
        open={removing !== null}
        onOpenChange={() => setRemoving(null)}
        title={t("removeTitle", { name: removing?.name ?? "" })}
        description={t("removeText")}
        confirmLabel={t("removeConfirm")}
        onConfirm={() => removing && demo.removeMember(removing.id)}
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
  const plans = useTranslations("plans");
  const { company, may } = useCompany();
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      <div className="grid max-w-3xl gap-6">
        <Panel title={t("details")}>
          <div className="p-4">
            <EntityForm
              key={company.id}
              schema={z.object({ name: text, country: text })}
              defaultValues={{ name: company.name, country: company.country }}
              fields={[
                { name: "name", label: t("name") },
                { name: "country", label: t("country") },
              ]}
              submitLabel={t("save")}
              disabled={!may("manageCompany")}
              onSubmit={(values) => {
                demo.updateCompany(company.id, values);
                toast(t("saved"));
              }}
            />
          </div>
        </Panel>
        <Panel title={t("subscription")}>
          <div className="grid gap-1 p-4 text-sm">
            <p className="font-medium">{plans(company.plan)}</p>
            <p className="text-ink-muted">{t("billing")}</p>
          </div>
        </Panel>
      </div>
    </>
  );
}
