import type { ReactNode } from "react";

import { CompanyShell } from "@/features/workspace/company-shell";

export default function CompanyLayout({ children }: { children: ReactNode }) {
  return <CompanyShell>{children}</CompanyShell>;
}
