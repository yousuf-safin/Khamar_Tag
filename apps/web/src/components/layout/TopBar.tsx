"use client";

import Link from "next/link";

import { t } from "@/lib/i18n";

export function TopBar({ action }: { action?: React.ReactNode }) {
  return (
    <header className="flex items-end justify-between gap-2.5 px-[18px] pt-4 pb-2.5">
      <Link href="/" className="text-ink no-underline">
        <div className="text-lg leading-none font-bold tracking-tight">Khamar Tag</div>
        <small className="text-soft mt-1 block text-[11.5px] font-normal">
          <span className="bn">{t("app.tagline_bn")}</span> · {t("app.tagline")}
        </small>
      </Link>
      {action}
    </header>
  );
}

/** The "‹ Back" control above a detail screen. */
export function BackLink({ href, label }: { href: string; label?: string }) {
  return (
    <Link
      href={href}
      className="text-soft mt-1 mb-2 block text-[13px] font-bold no-underline"
    >
      ‹ {label ?? t("common.back")}
    </Link>
  );
}
