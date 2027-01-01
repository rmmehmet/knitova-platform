import type { ReactNode } from "react";

/** Heading and content of a public page below the front page. */
export const TextPage = ({
  title,
  lead,
  children,
}: {
  title: string;
  lead: string;
  children: ReactNode;
}) => (
  <>
    <div className="border-b border-line bg-canvas">
      <div className="mx-auto max-w-7xl px-5 py-14">
        <h1 className="max-w-[24ch] font-display text-4xl leading-tight font-semibold">{title}</h1>
        <p className="mt-4 max-w-[60ch] text-lg text-ink-muted">{lead}</p>
      </div>
    </div>
    <div className="mx-auto max-w-7xl px-5 py-14">{children}</div>
  </>
);
