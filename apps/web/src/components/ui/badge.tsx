import type { ReactNode } from "react";

import { cn } from "@/lib/cn";

const tones = {
  neutral: "bg-sunken text-ink-muted",
  good: "bg-brand-wash text-brand-ink",
  warn: "bg-warn-wash text-warn-ink",
  danger: "bg-danger-wash text-danger-ink",
};

export type Tone = keyof typeof tones;

export const Badge = ({ tone = "neutral", children }: { tone?: Tone; children: ReactNode }) => (
  <span
    className={cn(
      "inline-flex items-center rounded px-2 py-0.5 text-xs font-medium whitespace-nowrap",
      tones[tone],
    )}
  >
    {children}
  </span>
);
