"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";

/**
 * One query client for the session.
 *
 * The defaults are set for a phone on 3G: cached data is shown immediately and
 * refetched quietly behind it, and a failed request is retried once rather
 * than hammering a connection that is already struggling.
 */
export function Providers({ children }: { children: React.ReactNode }) {
  const [client] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 30_000,
            gcTime: 30 * 60_000,
            retry: 1,
            refetchOnWindowFocus: false,
            // Keep the last screen on the screen while the next one loads.
            placeholderData: <T,>(previous: T) => previous,
          },
          mutations: { retry: 0 },
        },
      }),
  );

  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}
