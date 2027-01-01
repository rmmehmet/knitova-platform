"use client";

import { DropdownMenu as Radix } from "radix-ui";
import type { ComponentProps, ReactNode } from "react";

import { cn } from "@/lib/cn";

type MenuProps = { trigger: ReactNode; children: ReactNode; align?: "start" | "end"; className?: string };

export const Menu = ({ trigger, children, align = "end", className }: MenuProps) => (
  <Radix.Root>
    <Radix.Trigger asChild>{trigger}</Radix.Trigger>
    <Radix.Portal>
      <Radix.Content
        align={align}
        sideOffset={6}
        collisionPadding={12}
        className={cn(
          "z-50 max-h-96 min-w-52 overflow-y-auto rounded-md border border-line bg-surface p-1 text-sm text-ink shadow-lg shadow-navy/10",
          className,
        )}
      >
        {children}
      </Radix.Content>
    </Radix.Portal>
  </Radix.Root>
);

export const MenuItem = ({ className, ...props }: ComponentProps<typeof Radix.Item>) => (
  <Radix.Item
    className={cn(
      "flex cursor-pointer items-center gap-2 rounded px-2.5 py-2 outline-none data-[highlighted]:bg-sunken [&_svg]:size-4",
      className,
    )}
    {...props}
  />
);

export const MenuLabel = (props: ComponentProps<typeof Radix.Label>) => (
  <Radix.Label className="px-2.5 py-1.5 text-xs text-ink-muted" {...props} />
);

export const MenuSeparator = () => <Radix.Separator className="my-1 h-px bg-line" />;
