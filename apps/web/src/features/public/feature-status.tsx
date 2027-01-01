import { useTranslations } from "next-intl";

import { Badge } from "@/components/ui/badge";

const WORKING = ["size", "layers", "motif", "checks", "files", "accounts", "storage"] as const;
const PLANNED = ["photo", "editor", "language", "machine"] as const;

/** What works and what does not, without mixing the two. */
export function FeatureStatus() {
  const t = useTranslations("features");
  return (
    <div className="grid gap-x-16 gap-y-12 lg:grid-cols-2">
      {([WORKING, PLANNED] as const).map((list, index) => (
        <section key={index}>
          <div className="mb-2 flex items-center gap-3">
            <h2 className="font-display text-2xl font-semibold">
              {index === 0 ? t("working") : t("planned")}
            </h2>
            <Badge tone={index === 0 ? "good" : "neutral"}>{list.length}</Badge>
          </div>
          <dl className="divide-y divide-line">
            {list.map((key) => (
              <div key={key} className="py-4">
                <dt className="font-semibold">{t(`items.${key}.title`)}</dt>
                <dd className="mt-1 max-w-prose text-ink-muted">{t(`items.${key}.text`)}</dd>
              </div>
            ))}
          </dl>
        </section>
      ))}
    </div>
  );
}
