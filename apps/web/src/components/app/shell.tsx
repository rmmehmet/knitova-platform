"use client";

import { type LucideIcon, Menu as MenuIcon, X } from "lucide-react";
import { useTranslations } from "next-intl";
import { type ReactNode, useEffect, useState } from "react";

import { LanguageSwitch } from "@/components/language-switch";
import { Logo } from "@/components/logo";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/dialog";
import { demo } from "@/demo/store";
import { useErrorText, useSession } from "@/features/session/api";
import { Link, usePathname, useRouter } from "@/i18n/routing";
import { cn } from "@/lib/cn";

import { Empty } from "./page";
import { UserMenu } from "./user-menu";

export type NavItem = { href: string; label: string; icon: LucideIcon };

type ShellProps = {
  nav: NavItem[];
  navLabel: string;
  /** Shown above the navigation, such as the company switcher. */
  context: ReactNode;
  headerActions?: ReactNode;
  /** Says which parts of these pages are examples. Without it, everything is real. */
  demoNotice?: string;
  children: ReactNode;
};

/** Navy sidebar, header and demo notice around every signed-in page. */
export function Shell({ nav, navLabel, context, headerActions, demoNotice, children }: ShellProps) {
  const t = useTranslations("shell");
  const { data: me, error, refetch } = useSession();
  const errorText = useErrorText();
  const pathname = usePathname();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [resetting, setResetting] = useState(false);

  useEffect(() => {
    if (me === null) router.replace("/login");
  }, [me, router]);

  useEffect(() => {
    if (!open) return;
    const close = (event: KeyboardEvent) => event.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [open]);

  if (!me && error) {
    return (
      <main className="mx-auto max-w-2xl px-5 py-24">
        <Empty
          title={t("offlineTitle")}
          action={
            <Button variant="primary" onClick={() => void refetch()}>
              {t("retry")}
            </Button>
          }
        >
          {errorText(error)}
        </Empty>
      </main>
    );
  }
  if (!me) {
    return <p className="p-8 text-sm text-ink-muted">{t("loading")}</p>;
  }

  // The most specific match is the current page.
  const current = nav
    .filter(({ href }) => pathname === href || pathname.startsWith(`${href}/`))
    .sort((a, b) => b.href.length - a.href.length)[0];

  return (
    <div className="lg:grid lg:grid-cols-[15rem_minmax(0,1fr)]">
      <a
        href="#content"
        className="sr-only z-50 rounded-md bg-surface px-4 py-2 focus:not-sr-only focus:fixed focus:top-3 focus:left-3"
      >
        {t("skip")}
      </a>
      {open && (
        <div className="fixed inset-0 z-30 bg-navy/60 lg:hidden" onClick={() => setOpen(false)} />
      )}
      <aside
        className={cn(
          "on-navy fixed inset-y-0 left-0 z-40 w-60 flex-col overflow-y-auto bg-navy text-on-navy lg:sticky lg:top-0 lg:flex lg:h-dvh",
          open ? "flex" : "hidden",
        )}
      >
        <div className="flex h-14 shrink-0 items-center justify-between px-4">
          <Link href="/" aria-label="KNITOVA">
            <Logo />
          </Link>
          <Button
            variant="navy"
            size="icon"
            className="lg:hidden"
            aria-label={t("closeMenu")}
            onClick={() => setOpen(false)}
          >
            <X aria-hidden />
          </Button>
        </div>
        <div className="px-3 pt-1 pb-4">{context}</div>
        <nav aria-label={navLabel} className="grid gap-0.5 px-3">
          {nav.map(({ href, label, icon: Icon }) => (
            <Link
              key={href}
              href={href}
              onClick={() => setOpen(false)}
              aria-current={current?.href === href ? "page" : undefined}
              className="flex items-center gap-3 rounded-md px-3 py-2 text-sm text-on-navy-muted transition-colors hover:bg-navy-raised hover:text-on-navy aria-[current]:bg-navy-raised aria-[current]:font-medium aria-[current]:text-on-navy"
            >
              <Icon aria-hidden className="size-4 shrink-0" />
              {label}
            </Link>
          ))}
        </nav>
      </aside>
      <div className="flex min-h-dvh min-w-0 flex-col">
        {demoNotice && (
          <div className="flex flex-wrap items-center justify-center gap-x-3 bg-warn-wash px-4 py-1.5 text-center text-xs text-warn-ink">
            <span>{demoNotice}</span>
            <button type="button" className="underline" onClick={() => setResetting(true)}>
              {t("reset")}
            </button>
          </div>
        )}
        <header className="sticky top-0 z-20 flex h-14 items-center gap-2 border-b border-line bg-surface px-4">
          <Button
            variant="ghost"
            size="icon"
            className="lg:hidden"
            aria-label={t("openMenu")}
            aria-expanded={open}
            onClick={() => setOpen(true)}
          >
            <MenuIcon aria-hidden />
          </Button>
          <span className="truncate text-sm font-medium">{current?.label}</span>
          <div className="ml-auto flex items-center gap-1">
            <div className="hidden sm:block">
              <LanguageSwitch />
            </div>
            {headerActions}
            <UserMenu />
          </div>
        </header>
        <main id="content" tabIndex={-1} className="w-full max-w-[100rem] flex-1 p-4 outline-none sm:p-6">
          {children}
        </main>
      </div>
      <ConfirmDialog
        open={resetting}
        onOpenChange={setResetting}
        title={t("resetTitle")}
        description={t("resetText")}
        confirmLabel={t("reset")}
        onConfirm={demo.reset}
      />
    </div>
  );
}
