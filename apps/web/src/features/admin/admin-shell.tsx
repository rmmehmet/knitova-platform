"use client";

import {
  Activity,
  Building2,
  CreditCard,
  Gauge,
  LayoutDashboard,
  ScrollText,
  Settings,
  Users,
} from "lucide-react";
import { useTranslations } from "next-intl";
import { type ReactNode, useEffect } from "react";

import { Shell } from "@/components/app/shell";
import { demo } from "@/demo/store";
import { useSession } from "@/features/session/api";

export function AdminShell({ children }: { children: ReactNode }) {
  const t = useTranslations("admin");
  const { data: me } = useSession();
  useEffect(() => {
    if (me) demo.setActor(me.name);
  }, [me]);
  return (
    <Shell
      navLabel={t("navigation")}
      demoNotice={t("demoNotice")}
      context={
        <p className="rounded-md bg-navy-raised px-3 py-2 text-sm">
          <span className="block font-medium">{t("label")}</span>
          <span className="text-xs text-on-navy-muted">{t("separate")}</span>
        </p>
      }
      nav={[
        { href: "/admin", label: t("overview.title"), icon: LayoutDashboard },
        { href: "/admin/companies", label: t("companies.title"), icon: Building2 },
        { href: "/admin/users", label: t("users.title"), icon: Users },
        { href: "/admin/subscriptions", label: t("subscriptions.title"), icon: CreditCard },
        { href: "/admin/usage", label: t("usage.title"), icon: Gauge },
        { href: "/admin/activity", label: t("activity.title"), icon: Activity },
        { href: "/admin/audit", label: t("audit.title"), icon: ScrollText },
        { href: "/admin/settings", label: t("settings.title"), icon: Settings },
      ]}
    >
      {children}
    </Shell>
  );
}
