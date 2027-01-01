"use client";

import { useTranslations } from "next-intl";

import { Empty } from "@/components/app/page";
import { Button } from "@/components/ui/button";
import { useErrorText } from "@/features/session/api";

/** Shown in place of a list that is not there yet, or could not be read. */
export function Waiting({ query }: { query: { error: Error | null; refetch: () => unknown } }) {
  const t = useTranslations("workspace");
  const errorText = useErrorText();
  if (!query.error) return <p className="p-4 text-sm text-ink-muted">{t("loading")}</p>;
  return (
    <Empty
      title={t("loadErrorTitle")}
      action={<Button onClick={() => void query.refetch()}>{t("retry")}</Button>}
    >
      {errorText(query.error)}
    </Empty>
  );
}
