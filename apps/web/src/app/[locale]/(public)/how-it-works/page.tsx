import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";

const STEPS = ["describe", "calculate", "check", "hand"] as const;

import { TextPage } from "@/features/public/text-page";

export const generateMetadata = async (): Promise<Metadata> => ({
  title: (await getTranslations("how"))("title"),
});

export default function HowItWorksPage() {
  const t = useTranslations("how");
  return (
    <TextPage title={t("title")} lead={t("lead")}>
      <ol className="max-w-3xl">
        {STEPS.map((step, index) => (
          <li key={step} className="flex gap-6 border-b border-line py-7 first:pt-0 last:border-0">
            <span aria-hidden className="font-display text-3xl font-semibold text-brand-ink">
              {index + 1}
            </span>
            <div>
              <h2 className="text-lg font-semibold">{t(`steps.${step}.title`)}</h2>
              <p className="mt-1 max-w-prose text-ink-muted">{t(`steps.${step}.text`)}</p>
            </div>
          </li>
        ))}
      </ol>
      <p className="mt-8 max-w-prose rounded-md bg-warn-wash px-4 py-3 text-warn-ink">{t("limit")}</p>
    </TextPage>
  );
}
