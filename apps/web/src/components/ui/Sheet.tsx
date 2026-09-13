"use client";

import { useEffect, useRef } from "react";

/**
 * The bottom sheet every entry form lives in.
 *
 * It is part of the app's identity, so the behaviour matters: it slides from
 * the bottom, the veil closes it, Escape closes it, and focus moves into it so
 * a farmer using the keyboard is not left behind on the page underneath.
 */
export function Sheet({
  open,
  onClose,
  title,
  hint,
  children,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  hint?: React.ReactNode;
  children: React.ReactNode;
}) {
  const panel = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    panel.current?.querySelector<HTMLElement>("input, select, button")?.focus();
    return () => document.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  return (
    <>
      <div
        aria-hidden
        onClick={onClose}
        className={`absolute inset-0 z-20 bg-[rgba(20,38,28,.45)] ${open ? "block" : "hidden"}`}
      />
      <div
        ref={panel}
        role="dialog"
        aria-modal="true"
        aria-label={title}
        // Translated off-screen rather than unmounted so it can slide; `inert`
        // is what actually takes it out of the a11y tree and the tab order.
        inert={!open}
        className={`bg-paper absolute inset-x-0 bottom-0 z-30 max-h-[88%] overflow-y-auto rounded-t-[20px] px-[18px] pt-4 pb-6 transition-transform duration-200 ${
          open ? "translate-y-0" : "translate-y-[102%]"
        }`}
      >
        {open ? (
          <>
            <div className="bg-line mx-auto mb-3 h-1 w-[38px] rounded" />
            <h3 className="m-0 mb-1 text-lg font-bold">{title}</h3>
            {hint ? <p className="text-soft m-0 mb-2 text-[12.5px] leading-snug">{hint}</p> : null}
            {children}
          </>
        ) : null}
      </div>
    </>
  );
}
