"use client";

import { Copy, Trash2, UserPlus } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";
import { toast } from "sonner";
import { z } from "zod";

import { DateText } from "@/components/app/activity";
import { FormDialog } from "@/components/app/form-dialog";
import { Panel } from "@/components/app/page";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/field";
import { demo } from "@/demo/store";
import {
  api,
  type Invitation,
  useAttempt,
  useErrorText,
  useInvitations,
  useRefresh,
} from "@/features/session/api";
import { routing } from "@/i18n/routing";

import { type Role, ROLES } from "./permissions";
import { useCompany } from "./use-company";

/** Ask for an address and a role, then show the link once. */
export function InviteButton({ roles: available }: { roles: readonly Role[] }) {
  const t = useTranslations("team.invite");
  const roles = useTranslations("roles");
  const language = useLocale();
  const refresh = useRefresh();
  const { company } = useCompany();
  const [open, setOpen] = useState(false);
  const [created, setCreated] = useState<{ email: string; link: string } | null>(null);

  const copy = async (link: string) => {
    try {
      await navigator.clipboard.writeText(link);
      toast(t("copied"));
    } catch {
      toast.error(t("copyFailed"));
    }
  };

  return (
    <>
      <Button variant="primary" onClick={() => setOpen(true)}>
        <UserPlus aria-hidden /> {t("title")}
      </Button>
      <FormDialog
        open={open}
        onOpenChange={setOpen}
        title={t("title")}
        description={t("text")}
        schema={z.object({ email: z.email(), role: z.enum(ROLES) })}
        defaultValues={{ email: "", role: "designer" }}
        fields={[
          { name: "email", label: t("email"), type: "email", autoComplete: "off" },
          {
            name: "role",
            label: t("role"),
            options: available.map((value) => ({ value, label: roles(value) })),
          },
        ]}
        submitLabel={t("create")}
        onSubmit={async (values) => {
          const path = `/companies/${company.id}/invitations`;
          const { email, token } = await api<Invitation & { token: string }>("POST", path, values);
          const prefix = language === routing.defaultLocale ? "" : `/${language}`;
          // The part after # never reaches a server or its logs.
          setCreated({ email, link: `${window.location.origin}${prefix}/invite#token=${token}` });
          demo.log(company.id, "member_invited", email);
          await refresh();
        }}
      />
      <Dialog
        open={created !== null}
        onOpenChange={() => setCreated(null)}
        title={t("linkTitle")}
        description={t("linkText", { email: created?.email ?? "" })}
      >
        {created && (
          <div className="flex gap-2">
            <Input
              readOnly
              aria-label={t("link")}
              value={created.link}
              onFocus={(event) => event.target.select()}
            />
            <Button variant="primary" onClick={() => void copy(created.link)}>
              <Copy aria-hidden /> {t("copy")}
            </Button>
          </div>
        )}
      </Dialog>
    </>
  );
}

/** Invitations that nobody has accepted yet. */
export function Invitations({ mayCancelOwners }: { mayCancelOwners: boolean }) {
  const t = useTranslations("team.invite");
  const team = useTranslations("team");
  const roles = useTranslations("roles");
  const errorText = useErrorText();
  const attempt = useAttempt();
  const refresh = useRefresh();
  const { company } = useCompany();
  const { data, error } = useInvitations(company.id, true);

  const cancel = async ({ id }: Invitation) => {
    const path = `/companies/${company.id}/invitations/${id}`;
    if (await attempt(() => api("DELETE", path))) toast(t("cancelled"));
    await refresh();
  };

  return (
    <Panel title={t("waiting")}>
      {!data ? (
        <p className="p-4 text-sm text-ink-muted">{error ? errorText(error) : team("loading")}</p>
      ) : data.length === 0 ? (
        <p className="p-4 text-sm text-ink-muted">{t("none")}</p>
      ) : (
        <ul className="divide-y divide-line text-sm">
          {data.map((invitation) => (
            <li key={invitation.id} className="flex items-center gap-4 px-4 py-3">
              <span className="min-w-0 flex-1">
                <span className="block truncate font-medium">{invitation.email}</span>
                <span className="text-ink-muted">
                  {roles(invitation.role)}, {t("until")} <DateText value={invitation.expires_at} />
                </span>
              </span>
              {(mayCancelOwners || invitation.role !== "owner") && (
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label={t("cancel", { email: invitation.email })}
                  onClick={() => void cancel(invitation)}
                >
                  <Trash2 aria-hidden />
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
    </Panel>
  );
}
