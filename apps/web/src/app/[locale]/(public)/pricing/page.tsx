import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";

import { Button } from "@/components/ui/button";
import { Link } from "@/i18n/routing";

const PLANS = ["pilot", "team", "enterprise"] as const;

import { TextPage } from "@/features/public/text-page";

export const generateMetadata = async (): Promise<Metadata> => ({
  title: (await getTranslations("pricing"))("title"),
});

export default function PricingPage() {
  const t = useTranslations("pricing");
  return (
    <TextPage title={t("title")} lead={t("lead")}>
      <div className="max-w-3xl divide-y divide-line border-y border-line">
        {PLANS.map((plan) => (
          <section key={plan} className="grid gap-2 py-6 sm:grid-cols-[10rem_1fr]">
            <h2 className="font-display text-xl font-semibold">{t(`plans.${plan}.title`)}</h2>
            <p className="text-ink-muted">{t(`plans.${plan}.text`)}</p>
          </section>
        ))}
      </div>
      <Button asChild variant="primary" size="lg" className="mt-8">
        <Link href="/contact">{t("contact")}</Link>
      </Button>
    </TextPage>
  );
}
