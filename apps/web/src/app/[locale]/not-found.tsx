import { useTranslations } from "next-intl";

import { Empty } from "@/components/app/page";
import { Button } from "@/components/ui/button";
import { Link } from "@/i18n/routing";

export default function NotFound() {
  const t = useTranslations("notFound");
  return (
    <main className="mx-auto max-w-2xl px-5 py-24">
      <Empty
        title={t("title")}
        action={
          <Button asChild variant="primary">
            <Link href="/">{t("home")}</Link>
          </Button>
        }
      >
        {t("text")}
      </Empty>
    </main>
  );
}
