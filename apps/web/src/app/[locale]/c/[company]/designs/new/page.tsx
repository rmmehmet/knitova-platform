import { Suspense } from "react";

import { NewDesignPage } from "@/features/designs/design-pages";

export default function Page() {
  return (
    <Suspense>
      <NewDesignPage />
    </Suspense>
  );
}
