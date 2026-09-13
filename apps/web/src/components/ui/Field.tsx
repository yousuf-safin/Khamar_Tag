import type { InputHTMLAttributes, SelectHTMLAttributes } from "react";

const control =
  "w-full rounded-md border border-line bg-card px-3 py-[11px] text-sm text-ink font-sans";

export function Label({
  htmlFor,
  children,
}: {
  htmlFor?: string;
  children: React.ReactNode;
}) {
  return (
    <label htmlFor={htmlFor} className="text-soft mt-3 mb-1.5 block text-xs font-semibold">
      {children}
    </label>
  );
}

export function Input({ className = "", ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return <input {...props} className={`${control} ${className}`} />;
}

export function Select({ className = "", ...props }: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select {...props} className={`${control} ${className}`} />;
}

/** A read-only box that looks like an input — the computed cost in FeedSheet. */
export function Readout({ children }: { children: React.ReactNode }) {
  return <div className={`${control} bg-paper`}>{children}</div>;
}

export function Row({ children }: { children: React.ReactNode }) {
  return <div className="flex gap-2.5 [&>*]:flex-1">{children}</div>;
}
