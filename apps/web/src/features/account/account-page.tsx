"use client";

import { Building2, CircleUser } from "lucide-react";
import { useTranslations } from "next-intl";
import { toast } from "sonner";
import { z } from "zod";

import { PageHeader, Panel } from "@/components/app/page";
import { Shell } from "@/components/app/shell";
import { LanguageSwitch } from "@/components/language-switch";
import { ThemeSelect } from "@/components/theme-select";
import { EntityForm } from "@/components/ui/entity-form";
import { demo, useDemo } from "@/demo/store";

export function AccountPage() {
  const t = useTranslations("account");
  const { user } = useDemo();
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
              schema={z.object({ name: z.string().trim().min(1), email: z.email() })}
              defaultValues={user}
              fields={[
                { name: "name", label: t("name"), autoComplete: "name" },
                { name: "email", label: t("email"), type: "email", autoComplete: "email" },
              ]}
              submitLabel={t("save")}
              onSubmit={(values) => {
                demo.updateUser(values);
                toast(t("saved"));
              }}
            />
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
          <p className="p-4 text-sm text-ink-muted">{t("securityText")}</p>
        </Panel>
      </div>
    </Shell>
  );
}
