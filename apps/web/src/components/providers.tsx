"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ThemeProvider } from "next-themes";
import { type ReactNode, useState } from "react";
import { Toaster } from "sonner";

import { useSignedOutListener } from "@/features/session/api";

// The theme script must run only in the page sent by the server. Changing the language draws it
// again in the browser, where React reports an error unless it is marked as data.
const THEME_SCRIPT = typeof window === "undefined" ? undefined : { type: "application/json" };

export function Providers({ children }: { children: ReactNode }) {
  const [client] = useState(() => new QueryClient());
  useSignedOutListener(client);
  return (
    <ThemeProvider
      attribute="class"
      defaultTheme="light"
      enableSystem
      disableTransitionOnChange
      scriptProps={THEME_SCRIPT}
    >
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
      <Toaster
        position="bottom-right"
        toastOptions={{
          classNames: { toast: "!border-line !bg-surface !text-ink !rounded-md !font-sans" },
        }}
      />
    </ThemeProvider>
  );
}
