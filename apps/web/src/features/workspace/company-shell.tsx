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
import type { ReactNode } from "react";

import { ActivityText } from "@/components/app/activity";
import { Empty } from "@/components/app/page";
import { type NavItem, Shell } from "@/components/app/shell";
import { Button } from "@/components/ui/button";
import { Menu, MenuItem, MenuLabel, MenuSeparator } from "@/components/ui/menu";
import { useDemo } from "@/demo/store";
import { Link, useRouter } from "@/i18n/routing";

import { useMembership } from "./use-company";

export function CompanyShell({ children }: { children: ReactNode }) {
  const t = useTranslations("workspace");
  const roles = useTranslations("roles");
  const membership = useMembership();
  const { companies, members, user, activity } = useDemo();
  const router = useRouter();

  const own = members.filter((member) => member.email === user.email);
  const path = `/c/${membership?.company.slug}`;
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
  const recent = activity.filter((item) => item.companyId === membership?.company.id).slice(0, 5);

  return (
    <Shell
      nav={nav}
      navLabel={t("navigation")}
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
                  {membership?.company.name ?? t("chooseCompany")}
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
          {own.map((member) => {
            const company = companies.find((item) => item.id === member.companyId);
            if (!company) return null;
            return (
              <MenuItem key={member.id} onSelect={() => router.push(`/c/${company.slug}`)}>
                <span className="min-w-0 flex-1 truncate">{company.name}</span>
                {company.id === membership?.company.id && <Check aria-hidden />}
              </MenuItem>
            );
          })}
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
      {membership?.company.status === "active" ? (
        children
      ) : membership ? (
        <Empty title={t("suspendedTitle")}>{t("suspendedText")}</Empty>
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
