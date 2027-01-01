import type { ReactNode } from "react";

import { cn } from "@/lib/cn";

type PageHeaderProps = { title: string; description?: ReactNode; actions?: ReactNode };

export const PageHeader = ({ title, description, actions }: PageHeaderProps) => (
  <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
    <div className="min-w-0">
      <h1 className="font-display text-2xl font-semibold break-words">{title}</h1>
      {description && <p className="mt-1 max-w-prose text-sm text-ink-muted">{description}</p>}
    </div>
    {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
  </div>
);

type PanelProps = { title?: string; action?: ReactNode; className?: string; children: ReactNode };

export const Panel = ({ title, action, className, children }: PanelProps) => (
  <section className={cn("rounded-lg border border-line bg-surface", className)}>
    {title && (
      <div className="flex min-h-12 items-center justify-between gap-3 border-b border-line px-4">
        <h2 className="text-sm font-semibold">{title}</h2>
        {action}
      </div>
    )}
    {children}
  </section>
);

type EmptyProps = { title: string; children: ReactNode; action?: ReactNode };

export const Empty = ({ title, children, action }: EmptyProps) => (
  <div className="grid justify-items-start gap-1 rounded-lg border border-dashed border-line-strong bg-surface p-8">
    <p className="font-semibold">{title}</p>
    <p className="max-w-prose text-sm text-ink-muted">{children}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
);

export const Note = ({ children }: { children: ReactNode }) => (
  <p className="mb-5 rounded-md bg-warn-wash px-4 py-3 text-sm text-warn-ink">{children}</p>
);
