"use client";

import { useQuery } from "@tanstack/react-query";
import { useTranslations } from "next-intl";
import { useState } from "react";
import { toast } from "sonner";

import { ActivityTable, ActivityText, DateText } from "@/components/app/activity";
import { Note, PageHeader, Panel } from "@/components/app/page";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DataTable } from "@/components/ui/data-table";
import { ConfirmDialog } from "@/components/ui/dialog";
import { Select } from "@/components/ui/field";
import { demo, useDemo } from "@/demo/store";
import type { Activity, Company } from "@/demo/types";

const PLANS = ["pilot", "team", "enterprise"] as const;

/** Changes to access, people and plans, apart from everyday design work. */
const AUDITED: Activity["kind"][] = [
  "member_invited",
  "company_updated",
  "company_suspended",
  "company_reactivated",
  "plan_changed",
];

/** The example companies only. Real companies never appear on these demo pages. */
function useExamples() {
  const state = useDemo();
  const own = <Item extends { companyId: string }>(items: Item[]) =>
    items.filter((item) => state.companies.some((company) => company.id === item.companyId));
  return {
    ...state,
    projects: own(state.projects),
    designs: own(state.designs),
    activity: own(state.activity),
    companyOf: ({ companyId }: Activity) =>
      state.companies.find((company) => company.id === companyId)?.name ?? companyId,
  };
}

function useApiHealth() {
  const { data, isPending } = useQuery({
    queryKey: ["health"],
    queryFn: async () => (await fetch("/api/v1/health")).ok,
    retry: false,
    refetchInterval: 15_000,
  });
  return isPending ? "checking" : data ? "running" : "stopped";
}

function ApiHealth() {
  const t = useTranslations("admin.health");
  const health = useApiHealth();
  const tone = { checking: "neutral", running: "good", stopped: "danger" } as const;
  return (
    <div className="flex items-center justify-between gap-4 p-4 text-sm">
      <div>
        <p className="font-medium">{t("engine")}</p>
        <p className="text-ink-muted">{t("text")}</p>
      </div>
      <Badge tone={tone[health]}>{t(health)}</Badge>
    </div>
  );
}

export function OverviewPage() {
  const t = useTranslations("admin.overview");
  const { companies, members, designs, activity } = useExamples();
  const people = new Set(members.map((member) => member.email)).size;
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      <dl className="mb-6 grid divide-line rounded-lg border border-line bg-surface max-sm:divide-y sm:grid-cols-3 sm:divide-x">
        {(
          [
            ["companies", companies.length],
            ["users", people],
            ["designs", designs.length],
          ] as const
        ).map(([key, value]) => (
          <div key={key} className="p-4">
            <dt className="text-sm text-ink-muted">{t(key)}</dt>
            <dd className="font-display text-3xl font-semibold tabular-nums">{value}</dd>
          </div>
        ))}
      </dl>
      <div className="grid items-start gap-5 xl:grid-cols-2">
        <Panel title={t("status")}>
          <ApiHealth />
        </Panel>
        <Panel title={t("recent")}>
          <ul className="divide-y divide-line text-sm">
            {activity.slice(0, 6).map((item) => (
              <li key={item.id} className="px-4 py-3">
                <ActivityText item={item} />
              </li>
            ))}
          </ul>
        </Panel>
      </div>
    </>
  );
}

export function CompaniesPage() {
  const t = useTranslations("admin.companies");
  const plans = useTranslations("plans");
  const { companies, members } = useExamples();
  const [suspending, setSuspending] = useState<Company | null>(null);
  const count = (company: Company) =>
    members.filter((member) => member.companyId === company.id).length;
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      <DataTable
        label={t("title")}
        rows={companies}
        rowKey={(company) => company.id}
        search={(company) => `${company.name} ${company.country}`}
        empty={null}
        columns={[
          {
            key: "name",
            label: t("name"),
            cell: (company) => <span className="font-medium">{company.name}</span>,
            sort: (company) => company.name,
          },
          {
            key: "country",
            label: t("country"),
            cell: (company) => company.country,
            sort: (company) => company.country,
          },
          { key: "members", label: t("members"), cell: count, sort: count, className: "tabular-nums" },
          { key: "plan", label: t("plan"), cell: (company) => plans(company.plan) },
          {
            key: "created",
            label: t("created"),
            cell: (company) => <DateText value={company.createdAt} />,
            sort: (company) => company.createdAt,
          },
          {
            key: "status",
            label: t("status"),
            cell: (company) => (
              <Badge tone={company.status === "active" ? "good" : "danger"}>{t(company.status)}</Badge>
            ),
          },
          {
            key: "action",
            label: "",
            className: "text-right",
            cell: (company) =>
              company.status === "active" ? (
                <Button onClick={() => setSuspending(company)}>{t("suspend")}</Button>
              ) : (
                <Button
                  onClick={() =>
                    demo.updateCompany(company.id, { status: "active" }, "company_reactivated")
                  }
                >
                  {t("reactivate")}
                </Button>
              ),
          },
        ]}
      />
      <ConfirmDialog
        open={suspending !== null}
        onOpenChange={() => setSuspending(null)}
        title={t("suspendTitle", { name: suspending?.name ?? "" })}
        description={t("suspendText")}
        confirmLabel={t("suspend")}
        onConfirm={() =>
          suspending &&
          demo.updateCompany(suspending.id, { status: "suspended" }, "company_suspended")
        }
      />
    </>
  );
}

export function UsersPage() {
  const t = useTranslations("admin.users");
  const roles = useTranslations("roles");
  const { companies, members } = useExamples();
  const people = Object.values(Object.groupBy(members, (member) => member.email)).flatMap(
    (group) => (group ? [{ ...group[0], memberships: group }] : []),
  );
  const companyName = (id: string) => companies.find((company) => company.id === id)?.name ?? id;
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      <DataTable
        label={t("title")}
        rows={people}
        rowKey={(person) => person.email}
        search={(person) => `${person.name} ${person.email}`}
        empty={null}
        columns={[
          {
            key: "name",
            label: t("name"),
            sort: (person) => person.name,
            cell: (person) => <span className="font-medium">{person.name}</span>,
          },
          {
            key: "email",
            label: t("email"),
            cell: (person) => person.email,
            sort: (person) => person.email,
          },
          {
            key: "companies",
            label: t("companies"),
            cell: (person) => (
              <ul>
                {person.memberships.map((member) => (
                  <li key={member.id}>
                    {companyName(member.companyId)}{" "}
                    <span className="text-ink-muted">({roles(member.role)})</span>
                  </li>
                ))}
              </ul>
            ),
          },
        ]}
      />
    </>
  );
}

export function SubscriptionsPage() {
  const t = useTranslations("admin.subscriptions");
  const plans = useTranslations("plans");
  const { companies } = useExamples();
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      <Note>{t("planned")}</Note>
      <DataTable
        label={t("title")}
        rows={companies}
        rowKey={(company) => company.id}
        empty={null}
        columns={[
          {
            key: "company",
            label: t("company"),
            cell: (company) => <span className="font-medium">{company.name}</span>,
            sort: (company) => company.name,
          },
          {
            key: "plan",
            label: t("plan"),
            cell: (company) => (
              <Select
                className="w-40"
                aria-label={t("planOf", { name: company.name })}
                value={company.plan}
                onChange={(event) => {
                  demo.updateCompany(
                    company.id,
                    { plan: event.target.value as Company["plan"] },
                    "plan_changed",
                  );
                  toast(t("changed", { name: company.name }));
                }}
              >
                {PLANS.map((plan) => (
                  <option key={plan} value={plan}>
                    {plans(plan)}
                  </option>
                ))}
              </Select>
            ),
          },
        ]}
      />
    </>
  );
}

export function UsagePage() {
  const t = useTranslations("admin.usage");
  const { companies, projects, designs, members } = useExamples();
  const of = (items: { companyId: string }[], company: Company) =>
    items.filter((item) => item.companyId === company.id).length;
  const versions = (company: Company) =>
    designs
      .filter((design) => design.companyId === company.id)
      .reduce((sum, design) => sum + design.versions.length, 0);
  const number = (key: "members" | "projects" | "designs" | "versions", value: (c: Company) => number) => ({
    key,
    label: t(key),
    cell: value,
    sort: value,
    className: "tabular-nums",
  });
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      <DataTable
        label={t("title")}
        rows={companies}
        rowKey={(company) => company.id}
        empty={null}
        columns={[
          {
            key: "company",
            label: t("company"),
            cell: (company) => <span className="font-medium">{company.name}</span>,
            sort: (company) => company.name,
          },
          number("members", (company) => of(members, company)),
          number("projects", (company) => of(projects, company)),
          number("designs", (company) => of(designs, company)),
          number("versions", versions),
        ]}
      />
    </>
  );
}

export function SystemActivityPage() {
  const t = useTranslations("admin.activity");
  const { activity, companyOf } = useExamples();
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      <ActivityTable items={activity} companyOf={companyOf} />
    </>
  );
}

export function AuditPage() {
  const t = useTranslations("admin.audit");
  const { activity, companyOf } = useExamples();
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      <ActivityTable items={activity.filter((item) => AUDITED.includes(item.kind))} companyOf={companyOf} />
    </>
  );
}

export function PlatformSettingsPage() {
  const t = useTranslations("admin.settings");
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      <div className="max-w-3xl">
        <Panel title={t("fixed")}>
          <dl className="divide-y divide-line text-sm">
            {(["languages", "theme", "motif", "access"] as const).map((key) => (
              <div key={key} className="grid gap-1 px-4 py-3 sm:grid-cols-[14rem_1fr]">
                <dt className="font-medium">{t(`${key}.label`)}</dt>
                <dd className="text-ink-muted">{t(`${key}.value`)}</dd>
              </div>
            ))}
          </dl>
        </Panel>
      </div>
    </>
  );
}
