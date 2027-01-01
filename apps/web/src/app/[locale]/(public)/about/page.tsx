import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";

const PARTS = ["why", "first", "honest"] as const;

import { TextPage } from "@/features/public/text-page";

export const generateMetadata = async (): Promise<Metadata> => ({
  title: (await getTranslations("about"))("title"),
});

export default function AboutPage() {
  const t = useTranslations("about");
  return (
    <TextPage title={t("title")} lead={t("lead")}>
      <div className="grid max-w-3xl gap-10">
        {PARTS.map((part) => (
          <section key={part}>
            <h2 className="text-lg font-semibold">{t(`parts.${part}.title`)}</h2>
            <p className="mt-2 max-w-prose text-ink-muted">{t(`parts.${part}.text`)}</p>
          </section>
        ))}
      </div>
    </TextPage>
  );
}
