import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";

import { FeatureStatus } from "@/features/public/feature-status";
import { TextPage } from "@/features/public/text-page";

export const generateMetadata = async (): Promise<Metadata> => ({
  title: (await getTranslations("features"))("title"),
});

export default function FeaturesPage() {
  const t = useTranslations("features");
  return (
    <TextPage title={t("title")} lead={t("lead")}>
      <FeatureStatus />
    </TextPage>
  );
}
