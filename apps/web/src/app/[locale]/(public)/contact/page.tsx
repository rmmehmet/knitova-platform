import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";

import { ContactForm } from "@/features/public/contact-form";
import { TextPage } from "@/features/public/text-page";

export const generateMetadata = async (): Promise<Metadata> => ({
  title: (await getTranslations("contact"))("title"),
});

export default function ContactPage() {
  const t = useTranslations("contact");
  return (
    <TextPage title={t("title")} lead={t("lead")}>
      <div className="max-w-xl">
        <ContactForm />
      </div>
    </TextPage>
  );
}
