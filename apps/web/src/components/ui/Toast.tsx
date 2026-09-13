"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

type ToastContext = { toast: (message: string) => void };

const Ctx = createContext<ToastContext>({ toast: () => {} });

export function useToast(): ToastContext {
  return useContext(Ctx);
}

export function ToastHost({ children }: { children: React.ReactNode }) {
  const [message, setMessage] = useState<string | null>(null);

  const toast = useCallback((next: string) => setMessage(next), []);
  const value = useMemo(() => ({ toast }), [toast]);

  useEffect(() => {
    if (message === null) return;
    const timer = setTimeout(() => setMessage(null), 1900);
    return () => clearTimeout(timer);
  }, [message]);

  return (
    <Ctx.Provider value={value}>
      {children}
      <div
        role="status"
        aria-live="polite"
        className={`bg-ink pointer-events-none absolute bottom-24 left-1/2 z-40 rounded-full px-4 py-2.5 text-sm font-semibold text-white transition-all duration-200 ${
          message ? "translate-x-[-50%] translate-y-0 opacity-100" : "translate-x-[-50%] translate-y-3.5 opacity-0"
        }`}
      >
        {message ?? ""}
      </div>
    </Ctx.Provider>
  );
}
