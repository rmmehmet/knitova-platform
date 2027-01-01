"use client";

import {
  Activity,
  Building2,
  CreditCard,
  Gauge,
  LayoutDashboard,
  LogIn,
  Settings,
  Users,
} from "lucide-react";
import { useTranslations } from "next-intl";
import type { ReactNode } from "react";

import { Empty } from "@/components/app/page";
import { Shell } from "@/components/app/shell";
import { Button } from "@/components/ui/button";
import { useSession } from "@/features/session/api";
import { Link } from "@/i18n/routing";

/** Hides the panel from other people. The API refuses them on its own. */
export function AdminShell({ children }: { children: ReactNode }) {
  const t = useTranslations("admin");
  const missing = useTranslations("notFound");
  const { data: me } = useSession();
  if (me && !me.platform_admin) {
    return (
      <main className="mx-auto max-w-2xl px-5 py-24">
        <Empty
          title={missing("title")}
          action={
            <Button asChild variant="primary">
              <Link href="/">{missing("home")}</Link>
            </Button>
          }
        >
          {missing("text")}
        </Empty>
      </main>
    );
  }
  return (
    <Shell
      navLabel={t("navigation")}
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
        { href: "/admin/usage", label: t("usage.title"), icon: Gauge },
        { href: "/admin/activity", label: t("activity.title"), icon: Activity },
        { href: "/admin/logins", label: t("logins.title"), icon: LogIn },
        { href: "/admin/subscriptions", label: t("subscriptions.title"), icon: CreditCard },
        { href: "/admin/settings", label: t("settings.title"), icon: Settings },
      ]}
    >
      {children}
    </Shell>
  );
}
