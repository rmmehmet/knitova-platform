"use client";

import { Languages } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";

import { Button } from "@/components/ui/button";
import { usePathname, useRouter } from "@/i18n/routing";

/** Switches between the two languages and stays on the same page. */
export function LanguageSwitch({ variant = "ghost" }: { variant?: "ghost" | "navy" }) {
  const t = useTranslations("common");
  const other = useLocale() === "en" ? "tr" : "en";
  const router = useRouter();
  const pathname = usePathname();
  return (
    <Button
      variant={variant}
      lang={other}
      aria-label={t("switchLanguage")}
      onClick={() => router.replace(pathname + window.location.search, { locale: other, scroll: false })}
    >
      <Languages aria-hidden />
      {other === "tr" ? "Türkçe" : "English"}
    </Button>
  );
}
