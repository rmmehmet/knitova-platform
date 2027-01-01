"use client";

import { Building2, CircleUser, LogOut, ShieldCheck } from "lucide-react";
import { useTranslations } from "next-intl";

import { Button } from "@/components/ui/button";
import { Menu, MenuItem, MenuLabel, MenuSeparator } from "@/components/ui/menu";
import { demo, useDemo } from "@/demo/store";
import { useRouter } from "@/i18n/routing";

export function UserMenu() {
  const t = useTranslations("userMenu");
  const { user } = useDemo();
  const router = useRouter();
  return (
    <Menu
      trigger={
        <Button variant="ghost" size="icon" aria-label={t("open")}>
          <CircleUser aria-hidden className="!size-5" />
        </Button>
      }
    >
      <MenuLabel>
        <span className="block text-sm font-medium text-ink">{user.name}</span>
        {user.email}
      </MenuLabel>
      <MenuSeparator />
      <MenuItem onSelect={() => router.push("/account")}>
        <CircleUser aria-hidden /> {t("account")}
      </MenuItem>
      <MenuItem onSelect={() => router.push("/companies")}>
        <Building2 aria-hidden /> {t("companies")}
      </MenuItem>
      <MenuItem onSelect={() => router.push("/admin")}>
        <ShieldCheck aria-hidden /> {t("admin")}
      </MenuItem>
      <MenuSeparator />
      <MenuItem onSelect={demo.signOut}>
        <LogOut aria-hidden /> {t("signOut")}
      </MenuItem>
    </Menu>
  );
}
