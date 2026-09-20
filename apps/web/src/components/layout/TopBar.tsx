"use client";

import Link from "next/link";

import { t } from "@/lib/i18n";
import { useLogout, useMe } from "@/lib/queries/auth";

export function TopBar({ action }: { action?: React.ReactNode }) {
  return (
    <header className="flex items-end justify-between gap-2.5 px-[18px] pt-4 pb-2.5">
      <Link href="/" className="text-ink min-w-0 no-underline">
        <div className="text-lg leading-none font-bold tracking-tight">Khamar Tag</div>
        <small className="text-soft mt-1 block truncate text-[11.5px] font-normal">
          <span className="bn">{t("app.tagline_bn")}</span> · {t("app.tagline")}
        </small>
      </Link>
      {action}
    </header>
  );
}

/**
 * Who is signed in, and the way out.
 *
 * The farm name matters more than the word "account" — a farmer who has lent
 * the phone to a son with his own farm needs to see whose records these are
 * before logging feed against them.
 */
export function AccountButton() {
  const { data } = useMe();
  const logout = useLogout();

  return (
    <div className="flex shrink-0 flex-col items-end gap-1">
      <Link
        href="/profile"
        className="text-soft max-w-[140px] truncate text-[11px] no-underline hover:underline"
      >
        {data?.farm ? data.farm.name : t("office.profile")}
      </Link>
      <button
        type="button"
        onClick={logout}
        className="border-ink text-ink cursor-pointer rounded-full border bg-transparent px-3 py-1.5 text-[12.5px] font-semibold"
      >
        {t("auth.signOut")}
      </button>
    </div>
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
