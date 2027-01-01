"use client";

import { useTranslations } from "next-intl";
import { toast } from "sonner";
import { z } from "zod";

import { Note } from "@/components/app/page";
import { EntityForm } from "@/components/ui/entity-form";

const schema = z.object({
  name: z.string().trim().min(1),
  email: z.email(),
  message: z.string().trim().min(1),
});

export function ContactForm() {
  const t = useTranslations("contact");
  return (
    <>
      <Note>{t("demo")}</Note>
      <EntityForm
        schema={schema}
        defaultValues={{ name: "", email: "", message: "" }}
        fields={[
          { name: "name", label: t("name"), autoComplete: "name" },
          { name: "email", label: t("email"), type: "email", autoComplete: "email" },
          { name: "message", label: t("message"), type: "textarea" },
        ]}
        submitLabel={t("check")}
        onSubmit={() => void toast(t("checked"))}
      />
    </>
  );
}
