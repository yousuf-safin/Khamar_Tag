"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { t } from "@/lib/i18n";

const NAV = [
  { href: "/profile", key: "profile" },
  { href: "/farm/settings", key: "farmSettings" },
  { href: "/farm/team", key: "team" },
] as const;

/**
 * The back-office shell: profile, farm settings, team management.
 *
 * Unlike the phone-framed farmer app (Phone.tsx, used for in-the-field
 * recording), these are "sit down and manage the farm" screens — so this
 * shell uses the width a desktop actually offers rather than staying pinned
 * at phone width. A sidebar on md+ screens; a horizontal tab strip under the
 * header on narrower ones, so it still works one-handed on a phone.
 */
export function OfficeShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="bg-paper min-h-screen overflow-x-hidden">
      <header className="border-line flex items-center justify-between gap-3 border-b bg-white px-4 py-3 md:px-6">
        <Link href="/" className="text-ink min-w-0 no-underline">
          <div className="truncate text-base leading-none font-bold tracking-tight">
            {t("app.name")}
          </div>
        </Link>
        <Link
          href="/"
          className="text-soft shrink-0 text-[12.5px] font-semibold whitespace-nowrap no-underline"
        >
          ‹ {t("office.backToFarm")}
        </Link>
      </header>

      <div className="mx-auto flex max-w-5xl flex-col gap-6 px-4 py-6 md:flex-row md:px-8 md:py-8">
        <nav
          aria-label="Account"
          className="border-line -mx-4 flex gap-1 overflow-x-auto border-b px-4 pb-2 md:mx-0 md:w-52 md:shrink-0 md:flex-col md:border-b-0 md:border-r md:px-0 md:pr-5 md:pb-0"
        >
          {NAV.map((item) => {
            const current = pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={current ? "page" : undefined}
                className={`shrink-0 rounded-md px-3 py-2 text-[13.5px] font-semibold whitespace-nowrap no-underline ${
                  current ? "bg-ink text-white" : "text-soft hover:bg-paper-deep"
                }`}
              >
                {t(`office.${item.key}`)}
              </Link>
            );
          })}
        </nav>

        <main className="min-w-0 flex-1 pb-10">{children}</main>
      </div>
    </div>
  );
}

/** The page title + intro, at a comfortable reading width even on a wide screen. */
export function OfficePage({
  title,
  sub,
  children,
}: {
  title: React.ReactNode;
  sub?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <div className="min-w-0 max-w-2xl">
      <h1 className="mb-1 text-[21px] font-bold tracking-tight">{title}</h1>
      {sub ? <p className="text-soft mb-5 max-w-[52ch] text-[13.5px] leading-snug">{sub}</p> : null}
      <div className="flex min-w-0 flex-col gap-4">{children}</div>
    </div>
  );
}

/** A section card — the office-page equivalent of ui/Block, sized for a wider screen. */
export function OfficeCard({
  title,
  action,
  children,
}: {
  title?: React.ReactNode;
  action?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <section className="border-line min-w-0 rounded-lg border bg-white p-4 sm:p-5">
      {title ? (
        <div className="mb-3 flex items-center justify-between gap-2">
          <h2 className="text-[14.5px] font-bold">{title}</h2>
          {action}
        </div>
      ) : null}
      {children}
    </section>
  );
}
