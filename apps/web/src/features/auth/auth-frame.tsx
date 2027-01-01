import { useTranslations } from "next-intl";
import type { ReactNode } from "react";

import { Note } from "@/components/app/page";
import { LanguageSwitch } from "@/components/language-switch";
import { Logo } from "@/components/logo";
import { Link } from "@/i18n/routing";

import { KnitChart } from "../public/knit-chart";

export function AuthFrame({ children }: { children: ReactNode }) {
  const t = useTranslations("auth");
  return (
    <div className="grid min-h-dvh lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <div className="flex flex-col bg-surface px-5 py-5 sm:px-10">
        <div className="flex items-center justify-between">
          <Link href="/" aria-label="KNITOVA">
            <Logo />
          </Link>
          <LanguageSwitch />
        </div>
        <main className="mx-auto grid w-full max-w-sm flex-1 content-center py-10">
          <div>
            {children}
            {process.env.NODE_ENV === "development" && (
              <div className="mt-6">
                <Note>{t("development")}</Note>
              </div>
            )}
          </div>
        </main>
      </div>
      <div className="on-navy hidden content-center bg-navy p-12 text-on-navy lg:grid">
        <KnitChart />
      </div>
    </div>
  );
}

export const AuthHeading = ({ title, text }: { title: string; text?: ReactNode }) => (
  <div className="mb-6">
    <h1 className="font-display text-3xl font-semibold">{title}</h1>
    {text && <p className="mt-2 text-sm text-ink-muted">{text}</p>}
  </div>
);
