import type { ReactNode } from "react";

import { SiteFrame } from "@/features/public/site-frame";

export default function PublicLayout({ children }: { children: ReactNode }) {
  return <SiteFrame>{children}</SiteFrame>;
}
