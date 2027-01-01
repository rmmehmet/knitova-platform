"use client";

import { useTranslations } from "next-intl";

import { Empty } from "@/components/app/page";
import { Button } from "@/components/ui/button";

export default function ErrorPage({ reset }: { reset: () => void }) {
  const t = useTranslations("error");
  return (
    <main className="mx-auto max-w-2xl px-5 py-24">
      <Empty
        title={t("title")}
        action={
          <Button variant="primary" onClick={reset}>
            {t("retry")}
          </Button>
        }
      >
        {t("text")}
      </Empty>
    </main>
  );
}
