import { cn } from "@/lib/cn";

/** Three knit stitches stacked into a K-like mark, and the name. */
export const Logo = ({ className }: { className?: string }) => (
  <span className={cn("inline-flex items-center gap-2.5 font-display text-xl font-semibold", className)}>
    <svg viewBox="0 0 24 24" aria-hidden className="size-6">
      <g fill="#2fa57a">
        <path d="M2 1 L12 7 V12 L2 6 Z M22 1 L12 7 V12 L22 6 Z" />
        <path d="M2 12 L12 18 V23 L2 17 Z M22 12 L12 18 V23 L22 17 Z" />
      </g>
    </svg>
    KNITOVA
  </span>
);
