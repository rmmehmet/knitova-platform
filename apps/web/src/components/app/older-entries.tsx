"use client";

import { useTranslations } from "next-intl";

import { Button } from "@/components/ui/button";

type OlderEntriesProps = {
  query: { hasNextPage: boolean; isFetchingNextPage: boolean; fetchNextPage: () => unknown };
};

/** Below a list that is read one page at a time. */
export function OlderEntries({ query }: OlderEntriesProps) {
  const t = useTranslations("activity");
  if (!query.hasNextPage) return null;
  return (
    <div className="mt-4 flex flex-wrap items-center gap-3 text-sm text-ink-muted">
      <Button disabled={query.isFetchingNextPage} onClick={() => void query.fetchNextPage()}>
        {t("older")}
      </Button>
      <p>{t("searchLimit")}</p>
    </div>
  );
}
