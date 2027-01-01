"use client";

import { Menu as MenuIcon } from "lucide-react";
import { useTranslations } from "next-intl";
import type { ReactNode } from "react";

import { LanguageSwitch } from "@/components/language-switch";
import { Logo } from "@/components/logo";
import { Button } from "@/components/ui/button";
import { Menu, MenuItem } from "@/components/ui/menu";
import { Link, usePathname, useRouter } from "@/i18n/routing";

const PAGES = [
  ["/features", "features"],
  ["/how-it-works", "howItWorks"],
  ["/pricing", "pricing"],
  ["/about", "about"],
  ["/contact", "contact"],
] as const;

export function SiteFrame({ children }: { children: ReactNode }) {
  const t = useTranslations("site");
  const pathname = usePathname();
  const router = useRouter();
  return (
    <div className="flex min-h-dvh flex-col bg-surface">
      <header className="on-navy bg-navy text-on-navy">
        <div className="mx-auto flex h-16 max-w-7xl items-center gap-2 px-5">
          <Link href="/" aria-label="KNITOVA" className="mr-4">
            <Logo />
          </Link>
          <nav aria-label={t("navigation")} className="hidden gap-1 lg:flex">
            {PAGES.map(([href, key]) => (
              <Link
                key={href}
                href={href}
                aria-current={pathname === href ? "page" : undefined}
                className="rounded-md px-3 py-2 text-sm text-on-navy-muted hover:text-on-navy aria-[current]:text-on-navy"
              >
                {t(key)}
              </Link>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-1">
            <div className="hidden sm:block">
              <LanguageSwitch variant="navy" />
            </div>
            <Button asChild variant="navy" className="hidden sm:inline-flex">
              <Link href="/login">{t("login")}</Link>
            </Button>
            <Button asChild variant="primary">
              <Link href="/register">{t("register")}</Link>
            </Button>
            <div className="lg:hidden">
              <Menu
                trigger={
                  <Button variant="navy" size="icon" aria-label={t("openMenu")}>
                    <MenuIcon aria-hidden />
                  </Button>
                }
              >
                {PAGES.map(([href, key]) => (
                  <MenuItem key={href} onSelect={() => router.push(href)}>
                    {t(key)}
                  </MenuItem>
                ))}
                <MenuItem onSelect={() => router.push("/login")}>{t("login")}</MenuItem>
              </Menu>
            </div>
          </div>
        </div>
      </header>
      <main className="flex-1">{children}</main>
      <footer className="border-t border-line bg-canvas">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-x-8 gap-y-4 px-5 py-8 text-sm text-ink-muted">
          <p className="max-w-prose">{t("footer")}</p>
          <nav aria-label={t("footerNavigation")} className="flex flex-wrap gap-5">
            {PAGES.map(([href, key]) => (
              <Link key={href} href={href} className="hover:text-ink">
                {t(key)}
              </Link>
            ))}
          </nav>
          <div className="sm:hidden">
            <LanguageSwitch />
          </div>
        </div>
      </footer>
    </div>
  );
}
