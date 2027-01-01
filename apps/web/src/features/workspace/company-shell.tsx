"use client";

import {
  Bell,
  Check,
  ChevronsUpDown,
  FolderClosed,
  History,
  LayoutDashboard,
  Plus,
  Settings,
  Shirt,
  Users,
  Wrench,
} from "lucide-react";
import { useTranslations } from "next-intl";
import { type ReactNode, useEffect } from "react";

import { ActivityText } from "@/components/app/activity";
import { Empty } from "@/components/app/page";
import { type NavItem, Shell } from "@/components/app/shell";
import { Button } from "@/components/ui/button";
import { Menu, MenuItem, MenuLabel, MenuSeparator } from "@/components/ui/menu";
import { demo, useDemo } from "@/demo/store";
import { useDesigns, useProjects } from "@/features/designs/data";
import { useCompanies, useErrorText, useSession } from "@/features/session/api";
import { Link, useRouter } from "@/i18n/routing";

import { useMembership } from "./use-company";

export function CompanyShell({ children }: { children: ReactNode }) {
  const t = useTranslations("workspace");
  const roles = useTranslations("roles");
  const membership = useMembership();
  const { data: me } = useSession();
  const companiesQuery = useCompanies();
  const companies = companiesQuery.data;
  const queries = [companiesQuery, useProjects(membership?.id), useDesigns(membership?.id)];
  const failed = queries.filter((query) => query.error && !query.data);
  const loading = queries.some((query) => query.isLoading);
  const errorText = useErrorText();
  const { activity } = useDemo();
  const router = useRouter();
  const path = `/c/${membership?.slug}`;

  useEffect(() => {
    if (me) demo.setActor(me.name);
  }, [me]);

  const nav: NavItem[] = membership
    ? [
        { href: path, label: t("dashboard"), icon: LayoutDashboard },
        { href: `${path}/projects`, label: t("projects"), icon: FolderClosed },
        { href: `${path}/designs`, label: t("designs"), icon: Shirt },
        { href: `${path}/machines`, label: t("machines"), icon: Wrench },
        { href: `${path}/team`, label: t("team"), icon: Users },
        { href: `${path}/activity`, label: t("activity"), icon: History },
        { href: `${path}/settings`, label: t("settings"), icon: Settings },
      ]
    : [];
  const recent = activity.filter((item) => item.companyId === membership?.id).slice(0, 5);

  return (
    <Shell
      nav={nav}
      navLabel={t("navigation")}
      demoNotice={t("demoNotice")}
      context={
        <Menu
          align="start"
          className="w-56"
          trigger={
            <button
              type="button"
              className="flex w-full items-center gap-2 rounded-md border border-navy-line px-3 py-2 text-left hover:bg-navy-raised"
            >
              <span className="min-w-0 flex-1">
                <span className="block truncate text-sm font-medium">
                  {membership?.name ?? t("chooseCompany")}
                </span>
                {membership && (
                  <span className="block text-xs text-on-navy-muted">{roles(membership.role)}</span>
                )}
              </span>
              <ChevronsUpDown aria-hidden className="size-4 text-on-navy-muted" />
            </button>
          }
        >
          <MenuLabel>{t("switchCompany")}</MenuLabel>
          {companies?.map((company) => (
            <MenuItem key={company.id} onSelect={() => router.push(`/c/${company.slug}`)}>
              <span className="min-w-0 flex-1 truncate">{company.name}</span>
              {company.id === membership?.id && <Check aria-hidden />}
            </MenuItem>
          ))}
          <MenuSeparator />
          <MenuItem onSelect={() => router.push("/onboarding")}>
            <Plus aria-hidden /> {t("newCompany")}
          </MenuItem>
        </Menu>
      }
      headerActions={
        <Menu
          className="w-80"
          trigger={
            <Button variant="ghost" size="icon" aria-label={t("notifications")}>
              <Bell aria-hidden className="!size-5" />
            </Button>
          }
        >
          <MenuLabel>{t("recent")}</MenuLabel>
          {recent.length === 0 && <MenuLabel>{t("noActivity")}</MenuLabel>}
          {recent.map((item) => (
            <MenuItem key={item.id} onSelect={() => router.push(`${path}/activity`)}>
              <ActivityText item={item} />
            </MenuItem>
          ))}
        </Menu>
      }
    >
      {failed.length > 0 ? (
        <Empty
          title={t("loadErrorTitle")}
          action={
            <Button onClick={() => failed.forEach((query) => void query.refetch())}>
              {t("retry")}
            </Button>
          }
        >
          {errorText(failed[0].error)}
        </Empty>
      ) : loading || !companies ? (
        <p className="text-sm text-ink-muted">{t("loading")}</p>
      ) : membership ? (
        children
      ) : (
        <Empty
          title={t("noAccessTitle")}
          action={
            <Button asChild variant="primary">
              <Link href="/companies">{t("chooseCompany")}</Link>
            </Button>
          }
        >
          {t("noAccessText")}
        </Empty>
      )}
    </Shell>
  );
}
