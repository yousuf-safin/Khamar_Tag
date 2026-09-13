"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { BottomNav } from "@/components/layout/BottomNav";
import { Phone } from "@/components/layout/Phone";
import { getToken } from "@/lib/api-client";

/**
 * The signed-in shell: phone frame, bottom nav, and a redirect for anyone
 * without a token.
 *
 * The guard runs in an effect rather than blocking the render, so a farmer who
 * is signed in never waits on it — that is the "no blocking spinners" rule.
 */
export default function FarmLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();

  useEffect(() => {
    if (getToken() === null) router.replace("/login");
  }, [router]);

  return (
    <Phone>
      {children}
      <BottomNav />
    </Phone>
  );
}
