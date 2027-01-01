"use client";

import { ChevronRight } from "lucide-react";
import { useTranslations } from "next-intl";
import { useEffect } from "react";
import { toast } from "sonner";
import { z } from "zod";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { EntityForm } from "@/components/ui/entity-form";
import { demo, useDemo, useDemoReady } from "@/demo/store";
import { Link, useRouter } from "@/i18n/routing";

import { AuthHeading } from "./auth-frame";

const text = z.string().trim().min(1);
const link = "font-medium text-brand-ink underline underline-offset-2";

/** Passwords are never stored or sent: there is no account system yet. */
export function LoginPage() {
  const t = useTranslations("auth.login");
  const { user } = useDemo();
  const ready = useDemoReady();
  const router = useRouter();
  return (
    <>
      <AuthHeading title={t("title")} text={t("text")} />
      <EntityForm
        key={ready ? user.email : ""}
        schema={z.object({ email: z.email(), password: z.string() })}
        defaultValues={{ email: user.email, password: "" }}
        fields={[
          { name: "email", label: t("email"), type: "email", autoComplete: "off" },
          {
            name: "password",
            label: t("password"),
            hint: t("passwordHint"),
            type: "password",
            autoComplete: "off",
          },
        ]}
        submitLabel={t("submit")}
        wide
        onSubmit={() => {
          demo.signIn();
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
  const router = useRouter();
  return (
    <>
      <AuthHeading title={t("title")} text={t("text")} />
      <EntityForm
        schema={z.object({ name: text, email: z.email() })}
        defaultValues={{ name: "", email: "" }}
        fields={[
          { name: "name", label: t("name"), autoComplete: "name" },
          { name: "email", label: t("email"), type: "email", autoComplete: "email" },
        ]}
        submitLabel={t("submit")}
        wide
        onSubmit={(values) => {
          demo.updateUser(values);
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
  const { user } = useDemo();
  return (
    <>
      <AuthHeading title={t("title")} text={t("text", { email: user.email })} />
      <Button asChild variant="primary" size="lg" className="w-full">
        <Link href="/onboarding" onClick={demo.signIn}>
          {t("continue")}
        </Link>
      </Button>
    </>
  );
}

export function ForgotPasswordPage() {
  const t = useTranslations("auth.forgot");
  const router = useRouter();
  return (
    <>
      <AuthHeading title={t("title")} text={t("text")} />
      <EntityForm
        schema={z.object({ email: z.email() })}
        defaultValues={{ email: "" }}
        fields={[{ name: "email", label: t("email"), type: "email", autoComplete: "email" }]}
        submitLabel={t("submit")}
        wide
        onSubmit={() => router.push("/reset-password")}
      />
    </>
  );
}

export function ResetPasswordPage() {
  const t = useTranslations("auth.reset");
  const router = useRouter();
  return (
    <>
      <AuthHeading title={t("title")} text={t("text")} />
      <EntityForm
        schema={z
          .object({ password: text, repeat: z.string() })
          .refine((values) => values.password === values.repeat, { path: ["repeat"] })}
        defaultValues={{ password: "", repeat: "" }}
        fields={[
          { name: "password", label: t("password"), type: "password", autoComplete: "off" },
          { name: "repeat", label: t("repeat"), type: "password", autoComplete: "off" },
        ]}
        submitLabel={t("submit")}
        wide
        onSubmit={() => {
          toast(t("done"));
          router.push("/login");
        }}
      />
    </>
  );
}

export function InvitePage() {
  const t = useTranslations("auth.invite");
  const roles = useTranslations("roles");
  return (
    <>
      <AuthHeading title={t("title")} text={t("text", { role: roles("viewer") })} />
      <Button asChild variant="primary" size="lg" className="w-full">
        <Link href="/c/sample-textiles" onClick={demo.signIn}>
          {t("submit")}
        </Link>
      </Button>
    </>
  );
}

export function CompaniesPage() {
  const t = useTranslations("auth.companies");
  const roles = useTranslations("roles");
  const { companies, members, user, signedIn } = useDemo();
  const ready = useDemoReady();
  const router = useRouter();
  useEffect(() => {
    if (ready && !signedIn) router.replace("/login");
  }, [ready, signedIn, router]);

  const own = members.filter((member) => member.email === user.email);
  return (
    <>
      <AuthHeading title={t("title")} text={t("text")} />
      <ul className="divide-y divide-line border-y border-line">
        {own.map((member) => {
          const company = companies.find((item) => item.id === member.companyId);
          if (!company) return null;
          return (
            <li key={member.id}>
              <Link
                href={`/c/${company.slug}`}
                className="flex items-center gap-3 py-3.5 hover:text-brand-ink"
              >
                <span className="min-w-0 flex-1 truncate font-medium">{company.name}</span>
                <Badge>{roles(member.role)}</Badge>
                <ChevronRight aria-hidden className="size-4 text-ink-muted" />
              </Link>
            </li>
          );
        })}
      </ul>
      <Button asChild className="mt-5">
        <Link href="/onboarding">{t("create")}</Link>
      </Button>
    </>
  );
}

export function OnboardingPage() {
  const t = useTranslations("auth.onboarding");
  const router = useRouter();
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
        onSubmit={(values) => {
          demo.signIn();
          router.push(`/c/${demo.addCompany(values)}`);
        }}
      />
    </>
  );
}
