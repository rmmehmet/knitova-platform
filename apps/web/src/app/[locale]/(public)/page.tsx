import { FileImage, FileJson, FileText, MonitorSmartphone } from "lucide-react";
import { useTranslations } from "next-intl";

import { Button } from "@/components/ui/button";
import { FeatureStatus } from "@/features/public/feature-status";
import { KnitChart } from "@/features/public/knit-chart";
import { Link } from "@/i18n/routing";

const FILES = [
  ["grid", FileImage],
  ["sheet", FileText],
  ["preview", MonitorSmartphone],
  ["data", FileJson],
] as const;

export default function FrontPage() {
  const t = useTranslations("front");
  return (
    <>
      <section className="on-navy bg-navy text-on-navy">
        <div className="mx-auto grid max-w-7xl items-center gap-x-14 gap-y-12 px-5 pt-12 pb-16 lg:grid-cols-[5fr_7fr] lg:pt-16 lg:pb-20">
          <div>
            <h1 className="font-display text-4xl leading-[1.1] font-semibold sm:text-5xl xl:text-6xl">
              {t("title")}
            </h1>
            <p className="mt-6 max-w-[48ch] text-lg leading-relaxed text-on-navy-muted">{t("lead")}</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Button asChild variant="primary" size="lg">
                <Link href="/register">{t("tryDemo")}</Link>
              </Button>
              <Button asChild variant="navy" size="lg" className="border border-navy-line">
                <Link href="/how-it-works">{t("seeHow")}</Link>
              </Button>
            </div>
          </div>
          <KnitChart />
        </div>
      </section>

      <section className="mx-auto grid max-w-7xl gap-x-16 gap-y-8 px-5 py-20 lg:grid-cols-[5fr_7fr]">
        <div>
          <h2 className="font-display text-3xl font-semibold">{t("filesTitle")}</h2>
          <p className="mt-3 max-w-[48ch] text-ink-muted">{t("filesText")}</p>
        </div>
        <ul className="divide-y divide-line border-y border-line">
          {FILES.map(([key, Icon]) => (
            <li key={key} className="flex gap-4 py-4">
              <Icon aria-hidden className="mt-0.5 size-5 shrink-0 text-brand-ink" />
              <div>
                <p className="font-semibold">{t(`files.${key}.title`)}</p>
                <p className="mt-0.5 text-ink-muted">{t(`files.${key}.text`)}</p>
              </div>
            </li>
          ))}
        </ul>
      </section>

      <section className="border-t border-line bg-canvas">
        <div className="mx-auto max-w-7xl px-5 py-20">
          <FeatureStatus />
        </div>
      </section>
    </>
  );
}
