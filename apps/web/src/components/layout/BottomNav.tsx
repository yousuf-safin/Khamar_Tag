"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { t } from "@/lib/i18n";

const items = [
  { href: "/", glyph: "▤", key: "farm" },
  { href: "/money", glyph: "৳", key: "money" },
  { href: "/animals/new", glyph: "＋", key: "add" },
  { href: "/sell", glyph: "⌖", key: "sell" },
] as const;

export function BottomNav() {
  const pathname = usePathname();

  return (
    <nav className="border-line absolute inset-x-0 bottom-0 flex border-t bg-white/95 px-1 pt-[7px] pb-2.5 backdrop-blur-sm">
      {items.map((item) => {
        const current = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
        return (
          <Link
            key={item.href}
            href={item.href}
            aria-current={current ? "page" : undefined}
            className={`flex flex-1 flex-col items-center gap-[3px] py-[5px] text-[10px] ${
              current ? "text-ink font-bold" : "text-soft"
            }`}
          >
            <b className="text-lg leading-none font-normal" aria-hidden>
              {item.glyph}
            </b>
            {t(`nav.${item.key}`)}
          </Link>
        );
      })}
    </nav>
  );
}
