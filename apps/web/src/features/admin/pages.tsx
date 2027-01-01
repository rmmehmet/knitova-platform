"use client";

import { useQuery } from "@tanstack/react-query";
import { useTranslations } from "next-intl";

import { DateText } from "@/components/app/activity";
import { OlderEntries } from "@/components/app/older-entries";
import { Empty, PageHeader, Panel } from "@/components/app/page";
import { Badge } from "@/components/ui/badge";
import { DataTable } from "@/components/ui/data-table";
import { Waiting } from "@/features/workspace/waiting";

import {
  type CompanySummary,
  useCompanySummaries,
  useLogins,
  usePeople,
  usePlatformActivity,
} from "./data";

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
  const kinds = useTranslations("admin.kinds");
  const companies = useCompanySummaries();
  const people = usePeople();
  const activity = usePlatformActivity();
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      {companies.data && people.data ? (
        <dl className="mb-6 grid divide-line rounded-lg border border-line bg-surface max-sm:divide-y sm:grid-cols-3 sm:divide-x">
          {(
            [
              ["companies", companies.data.length],
              ["users", people.data.length],
              ["designs", companies.data.reduce((sum, company) => sum + company.designs, 0)],
            ] as const
          ).map(([key, value]) => (
            <div key={key} className="p-4">
              <dt className="text-sm text-ink-muted">{t(key)}</dt>
              <dd className="font-display text-3xl font-semibold tabular-nums">{value}</dd>
            </div>
          ))}
        </dl>
      ) : (
        <div className="mb-6">
          <Waiting query={companies.data ? people : companies} />
        </div>
      )}
      <div className="grid items-start gap-5 xl:grid-cols-2">
        <Panel title={t("status")}>
          <ApiHealth />
        </Panel>
        <Panel title={t("recent")}>
          {!activity.data && <Waiting query={activity} />}
          {activity.data?.length === 0 && (
            <p className="p-4 text-sm text-ink-muted">{t("noActivity")}</p>
          )}
          <ul className="divide-y divide-line text-sm">
            {activity.data?.slice(0, 6).map((entry) => (
              <li key={entry.id} className="px-4 py-3 break-words">
                {kinds(entry.kind)}
                <span className="block text-xs text-ink-muted">
                  {entry.company}, {entry.actor}, <DateText value={entry.at} time />
                </span>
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
  const query = useCompanySummaries();
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      {query.data ? (
        <DataTable
          label={t("title")}
          rows={query.data}
          rowKey={(company) => company.id}
          search={(company) => `${company.name} ${company.country}`}
          empty={<Empty title={t("emptyTitle")}>{t("emptyText")}</Empty>}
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
            {
              key: "members",
              label: t("members"),
              cell: (company) => company.members,
              sort: (company) => company.members,
              className: "tabular-nums",
            },
            {
              key: "created",
              label: t("created"),
              cell: (company) => <DateText value={company.created_at} />,
              sort: (company) => company.created_at,
            },
          ]}
        />
      ) : (
        <Waiting query={query} />
      )}
    </>
  );
}

export function UsersPage() {
  const t = useTranslations("admin.users");
  const roles = useTranslations("roles");
  const query = usePeople();
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      {query.data ? (
        <DataTable
          label={t("title")}
          rows={query.data}
          rowKey={(person) => person.id}
          search={(person) => `${person.name} ${person.email}`}
          empty={null}
          columns={[
            {
              key: "name",
              label: t("name"),
              sort: (person) => person.name,
              cell: (person) => (
                <span className="flex flex-wrap items-center gap-2 font-medium">
                  {person.name}
                  {person.platform_admin && <Badge tone="neutral">{t("platformAdmin")}</Badge>}
                  {!person.confirmed && <Badge tone="warn">{t("unconfirmed")}</Badge>}
                </span>
              ),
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
              cell: (person) =>
                person.companies.length === 0 ? (
                  <span className="text-ink-muted">{t("noCompany")}</span>
                ) : (
                  <ul>
                    {person.companies.map((company) => (
                      <li key={company.id}>
                        {company.name}{" "}
                        <span className="text-ink-muted">({roles(company.role)})</span>
                      </li>
                    ))}
                  </ul>
                ),
            },
            {
              key: "created",
              label: t("created"),
              cell: (person) => <DateText value={person.created_at} />,
              sort: (person) => person.created_at,
            },
          ]}
        />
      ) : (
        <Waiting query={query} />
      )}
    </>
  );
}

export function SubscriptionsPage() {
  const t = useTranslations("admin.subscriptions");
  return (
    <>
      <PageHeader title={t("title")} />
      <Empty title={t("plannedTitle")}>{t("planned")}</Empty>
    </>
  );
}

export function UsagePage() {
  const t = useTranslations("admin.usage");
  const companies = useTranslations("admin.companies");
  const query = useCompanySummaries();
  const number = (key: "members" | "projects" | "designs" | "versions") => ({
    key,
    label: t(key),
    cell: (company: CompanySummary) => company[key],
    sort: (company: CompanySummary) => company[key],
    className: "tabular-nums",
  });
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      {query.data ? (
        <DataTable
          label={t("title")}
          rows={query.data}
          rowKey={(company) => company.id}
          empty={<Empty title={companies("emptyTitle")}>{companies("emptyText")}</Empty>}
          columns={[
            {
              key: "company",
              label: t("company"),
              cell: (company) => <span className="font-medium">{company.name}</span>,
              sort: (company) => company.name,
            },
            number("members"),
            number("projects"),
            number("designs"),
            number("versions"),
          ]}
        />
      ) : (
        <Waiting query={query} />
      )}
    </>
  );
}

export function SystemActivityPage() {
  const t = useTranslations("admin.activity");
  const columns = useTranslations("activity");
  const kinds = useTranslations("admin.kinds");
  const query = usePlatformActivity();
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      {query.data ? (
        <DataTable
          label={t("title")}
          rows={query.data}
          rowKey={(entry) => String(entry.id)}
          search={(entry) => `${kinds(entry.kind)} ${entry.company} ${entry.actor}`}
          empty={<Empty title={columns("emptyTitle")}>{t("emptyText")}</Empty>}
          columns={[
            {
              key: "what",
              label: columns("what"),
              cell: (entry) => kinds(entry.kind),
              className: "min-w-56",
            },
            {
              key: "company",
              label: t("company"),
              cell: (entry) => entry.company,
              sort: (entry) => entry.company,
            },
            {
              key: "who",
              label: columns("who"),
              cell: (entry) => entry.actor,
              sort: (entry) => entry.actor,
            },
            {
              key: "when",
              label: columns("when"),
              cell: (entry) => <DateText value={entry.at} time />,
              sort: (entry) => entry.at,
            },
          ]}
        />
      ) : (
        <Waiting query={query} />
      )}
      <OlderEntries query={query} />
    </>
  );
}

export function LoginsPage() {
  const t = useTranslations("admin.logins");
  const query = useLogins();
  return (
    <>
      <PageHeader title={t("title")} description={t("text")} />
      {query.data ? (
        <DataTable
          label={t("title")}
          rows={query.data}
          rowKey={(entry) => String(entry.id)}
          search={(entry) => `${entry.name ?? t("unknown")} ${entry.email ?? ""}`}
          empty={null}
          columns={[
            {
              key: "who",
              label: t("who"),
              sort: (entry) => entry.name ?? "",
              cell: (entry) =>
                entry.email ? (
                  <>
                    <span className="block font-medium">{entry.name}</span>
                    <span className="text-ink-muted">{entry.email}</span>
                  </>
                ) : (
                  <span className="text-ink-muted">{t("unknown")}</span>
                ),
            },
            {
              key: "result",
              label: t("result"),
              sort: (entry) => Number(entry.worked),
              cell: (entry) => (
                <Badge tone={entry.worked ? "good" : "danger"}>
                  {t(entry.worked ? "worked" : "refused")}
                </Badge>
              ),
            },
            {
              key: "when",
              label: t("when"),
              cell: (entry) => <DateText value={entry.at} time />,
              sort: (entry) => entry.at,
            },
          ]}
        />
      ) : (
        <Waiting query={query} />
      )}
      <OlderEntries query={query} />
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
