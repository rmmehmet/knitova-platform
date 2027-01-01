"use client";

import { useTranslations } from "next-intl";
import { useTheme } from "next-themes";

import { Field, Select } from "@/components/ui/field";
import { useMounted } from "@/lib/use-mounted";

const THEMES = ["light", "dark", "system"] as const;

export function ThemeSelect() {
  const t = useTranslations("theme");
  const { theme, setTheme } = useTheme();
  const ready = useMounted();
  return (
    <Field label={t("label")}>
      {(attributes) => (
        <Select
          {...attributes}
          value={ready ? theme : "light"}
          onChange={(event) => setTheme(event.target.value)}
        >
          {THEMES.map((name) => (
            <option key={name} value={name}>
              {t(name)}
            </option>
          ))}
        </Select>
      )}
    </Field>
  );
}
