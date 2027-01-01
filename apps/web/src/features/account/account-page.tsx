"use client";

import { useQueryClient } from "@tanstack/react-query";
import { Building2, CircleUser } from "lucide-react";
import { useTranslations } from "next-intl";
import { toast } from "sonner";
import { z } from "zod";

import { PageHeader, Panel } from "@/components/app/page";
import { Shell } from "@/components/app/shell";
import { LanguageSwitch } from "@/components/language-switch";
import { ThemeSelect } from "@/components/theme-select";
import { EntityForm } from "@/components/ui/entity-form";
import { api, isAccountData, useSession } from "@/features/session/api";
import { Link } from "@/i18n/routing";

export function AccountPage() {
  const t = useTranslations("account");
  const { data: me } = useSession();
  const client = useQueryClient();
  return (
    <Shell
      navLabel={t("title")}
      context={null}
      nav={[
        { href: "/account", label: t("title"), icon: CircleUser },
        { href: "/companies", label: t("companies"), icon: Building2 },
      ]}
    >
      <PageHeader title={t("title")} description={t("text")} />
      <div className="grid max-w-3xl gap-6">
        <Panel title={t("profile")}>
          <div className="p-4">
            <EntityForm
              key={me?.id}
              schema={z.object({ name: z.string().trim().min(1).max(120) })}
              defaultValues={{ name: me?.name ?? "" }}
              fields={[{ name: "name", label: t("name"), autoComplete: "name" }]}
              submitLabel={t("save")}
              onSubmit={async (values) => {
                await api("PATCH", "/me", values);
                await client.invalidateQueries({ predicate: isAccountData });
                toast(t("saved"));
              }}
            />
            <p className="mt-4 text-sm text-ink-muted">{t("emailFixed", { email: me?.email ?? "" })}</p>
          </div>
        </Panel>
        <Panel title={t("appearance")}>
          <div className="grid items-end gap-4 p-4 sm:grid-cols-2">
            <ThemeSelect />
            <div>
              <LanguageSwitch />
            </div>
          </div>
        </Panel>
        <Panel title={t("security")}>
          <p className="p-4 text-sm text-ink-muted">
            {t("securityText")}{" "}
            <Link href="/forgot-password" className="text-brand-ink underline">
              {t("newPassword")}
            </Link>
          </p>
        </Panel>
      </div>
    </Shell>
  );
}
