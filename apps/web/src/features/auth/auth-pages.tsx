"use client";

import { ChevronRight } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";
import { useEffect, useState, useSyncExternalStore } from "react";
import { toast } from "sonner";
import { z } from "zod";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { EntityForm } from "@/components/ui/entity-form";
import {
  api,
  type Company,
  useCompanies,
  useErrorText,
  useRefresh,
  useSession,
  useSignOut,
  useSignIn,
} from "@/features/session/api";
import { Link, useRouter } from "@/i18n/routing";

import { AuthHeading } from "./auth-frame";

const text = z.string().trim().min(1).max(120);
const newPassword = z.string().min(12, "passwordLength").max(128, "passwordLength");
const link = "font-medium text-brand-ink underline underline-offset-2";

/** The secret of an e-mail link. It stays behind the #, so it never reaches a server log. */
const useLinkToken = () =>
  useSyncExternalStore(
    (listener) => {
      window.addEventListener("hashchange", listener);
      return () => window.removeEventListener("hashchange", listener);
    },
    () => new URLSearchParams(window.location.hash.slice(1)).get("token"),
    () => null,
  );

function useRequiredSession() {
  const session = useSession();
  const router = useRouter();
  useEffect(() => {
    if (session.data === null) router.replace("/login");
  }, [session.data, router]);
  return session;
}

export function LoginPage() {
  const t = useTranslations("auth.login");
  const signIn = useSignIn();
  const router = useRouter();
  return (
    <>
      <AuthHeading title={t("title")} text={t("text")} />
      <EntityForm
        schema={z.object({ email: z.email(), password: z.string().min(1) })}
        defaultValues={{ email: "", password: "" }}
        fields={[
          { name: "email", label: t("email"), type: "email", autoComplete: "username" },
          {
            name: "password",
            label: t("password"),
            type: "password",
            autoComplete: "current-password",
          },
        ]}
        submitLabel={t("submit")}
        wide
        onSubmit={async (values) => {
          await signIn(values);
          router.push("/companies");
        }}
      />
      <p className="mt-5 flex flex-wrap justify-between gap-3 text-sm">
        <Link href="/forgot-password" className={link}>
          {t("forgot")}
        </Link>
        <Link href="/register" className={link}>
          {t("register")}
        </Link>
      </p>
    </>
  );
}

export function RegisterPage() {
  const t = useTranslations("auth.register");
  const language = useLocale();
  const router = useRouter();
  return (
    <>
      <AuthHeading title={t("title")} text={t("text")} />
      <EntityForm
        schema={z.object({ name: text, email: z.email(), password: newPassword })}
        defaultValues={{ name: "", email: "", password: "" }}
        fields={[
          { name: "name", label: t("name"), autoComplete: "name" },
          { name: "email", label: t("email"), type: "email", autoComplete: "username" },
          {
            name: "password",
            label: t("password"),
            hint: t("passwordHint"),
            type: "password",
            autoComplete: "new-password",
          },
        ]}
        submitLabel={t("submit")}
        wide
        onSubmit={async (values) => {
          await api("POST", "/auth/register", { ...values, language });
          router.push("/verify-email");
        }}
      />
      <p className="mt-5 text-sm">
        <Link href="/login" className={link}>
          {t("login")}
        </Link>
      </p>
    </>
  );
}

export function VerifyEmailPage() {
  const t = useTranslations("auth.verify");
  const errorText = useErrorText();
  const token = useLinkToken();
  const router = useRouter();
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);

  if (!token) return <AuthHeading title={t("waitTitle")} text={t("waitText")} />;

  const confirm = async () => {
    setBusy(true);
    try {
      await api("POST", "/auth/confirm", { token });
      toast(t("done"));
      router.push("/login");
    } catch (problem) {
      setError(problem);
      setBusy(false);
    }
  };
  return (
    <>
      <AuthHeading title={t("title")} text={t("text")} />
      {error !== null && (
        <p role="alert" className="mb-4 rounded-md bg-danger-wash px-3 py-2 text-sm text-danger-ink">
          {errorText(error)}
        </p>
      )}
      <Button variant="primary" size="lg" className="w-full" disabled={busy} onClick={confirm}>
        {t("submit")}
      </Button>
    </>
  );
}

export function ForgotPasswordPage() {
  const t = useTranslations("auth.forgot");
  const language = useLocale();
  const [sent, setSent] = useState(false);
  if (sent) return <AuthHeading title={t("sentTitle")} text={t("sentText")} />;
  return (
    <>
      <AuthHeading title={t("title")} text={t("text")} />
      <EntityForm
        schema={z.object({ email: z.email() })}
        defaultValues={{ email: "" }}
        fields={[{ name: "email", label: t("email"), type: "email", autoComplete: "username" }]}
        submitLabel={t("submit")}
        wide
        onSubmit={async (values) => {
          await api("POST", "/auth/forgot", { ...values, language });
          setSent(true);
        }}
      />
    </>
  );
}

export function ResetPasswordPage() {
  const t = useTranslations("auth.reset");
  const token = useLinkToken();
  const refresh = useRefresh();
  const router = useRouter();
  if (!token) {
    return (
      <>
        <AuthHeading title={t("title")} text={t("noLink")} />
        <Button asChild>
          <Link href="/forgot-password">{t("newLink")}</Link>
        </Button>
      </>
    );
  }
  return (
    <>
      <AuthHeading title={t("title")} text={t("text")} />
      <EntityForm
        schema={z
          .object({ password: newPassword, repeat: z.string() })
          .refine((values) => values.password === values.repeat, { path: ["repeat"] })}
        defaultValues={{ password: "", repeat: "" }}
        fields={[
          {
            name: "password",
            label: t("password"),
            hint: t("passwordHint"),
            type: "password",
            autoComplete: "new-password",
          },
          { name: "repeat", label: t("repeat"), type: "password", autoComplete: "new-password" },
        ]}
        submitLabel={t("submit")}
        wide
        onSubmit={async ({ password }) => {
          await api("POST", "/auth/reset", { token, password });
          await refresh();
          toast(t("done"));
          router.push("/login");
        }}
      />
    </>
  );
}

export function CompaniesPage() {
  const t = useTranslations("auth.companies");
  const roles = useTranslations("roles");
  const errorText = useErrorText();
  const session = useRequiredSession();
  const companies = useCompanies();
  const error = session.error ?? companies.error;

  return (
    <>
      <AuthHeading title={t("title")} text={companies.data?.length === 0 ? t("none") : t("text")} />
      {error && (
        <p role="alert" className="mb-4 rounded-md bg-danger-wash px-3 py-2 text-sm text-danger-ink">
          {errorText(error)}
        </p>
      )}
      {companies.data && companies.data.length > 0 && (
        <ul className="divide-y divide-line border-y border-line">
          {companies.data.map((company) => (
            <li key={company.id}>
              <Link
                href={`/c/${company.slug}`}
                className="flex items-center gap-3 py-3.5 hover:text-brand-ink"
              >
                <span className="min-w-0 flex-1 truncate font-medium">{company.name}</span>
                <Badge>{roles(company.role)}</Badge>
                <ChevronRight aria-hidden className="size-4 text-ink-muted" />
              </Link>
            </li>
          ))}
        </ul>
      )}
      {companies.data && (
        <Button asChild className="mt-5">
          <Link href="/onboarding">{t("create")}</Link>
        </Button>
      )}
    </>
  );
}

export function OnboardingPage() {
  const t = useTranslations("auth.onboarding");
  const refresh = useRefresh();
  const router = useRouter();
  useRequiredSession();
  return (
    <>
      <AuthHeading title={t("title")} text={t("text")} />
      <EntityForm
        schema={z.object({ name: text, country: text })}
        defaultValues={{ name: "", country: "" }}
        fields={[
          { name: "name", label: t("name"), autoComplete: "organization" },
          { name: "country", label: t("country"), autoComplete: "country-name" },
        ]}
        submitLabel={t("submit")}
        wide
        onSubmit={async (values) => {
          const company = await api<Company>("POST", "/companies", values);
          await refresh();
          router.push(`/c/${company.slug}`);
        }}
      />
    </>
  );
}

/** Opened from the link that a colleague passed on. */
export function InvitePage() {
  const t = useTranslations("auth.invite");
  const errorText = useErrorText();
  const token = useLinkToken();
  const { data: me, error: sessionError } = useSession();
  const signOut = useSignOut();
  const refresh = useRefresh();
  const router = useRouter();
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);

  if (!token) return <AuthHeading title={t("title")} text={t("noLink")} />;
  if (me === null) {
    return (
      <>
        <AuthHeading title={t("title")} text={t("signedOut")} />
        <div className="flex flex-wrap gap-3">
          <Button asChild variant="primary">
            <Link href="/login">{t("login")}</Link>
          </Button>
          <Button asChild>
            <Link href="/register">{t("register")}</Link>
          </Button>
        </div>
      </>
    );
  }

  const accept = async () => {
    setBusy(true);
    try {
      const company = await api<Company>("POST", "/invitations/accept", { token });
      await refresh();
      router.push(`/c/${company.slug}`);
    } catch (problem) {
      setError(problem);
      setBusy(false);
    }
  };
  const problem = error ?? sessionError;
  return (
    <>
      <AuthHeading title={t("title")} text={me ? t("text", { email: me.email }) : ""} />
      {problem !== null && (
        <p role="alert" className="mb-4 rounded-md bg-danger-wash px-3 py-2 text-sm text-danger-ink">
          {errorText(problem)}
        </p>
      )}
      <Button
        variant="primary"
        size="lg"
        className="w-full"
        disabled={busy || !me}
        onClick={() => void accept()}
      >
        {t("submit")}
      </Button>
      {me && (
        <Button
          size="lg"
          className="mt-3 w-full"
          disabled={busy}
          onClick={() => void signOut()}
        >
          {t("otherAccount")}
        </Button>
      )}
    </>
  );
}
