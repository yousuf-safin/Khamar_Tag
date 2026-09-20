"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { OfficeShell } from "@/components/layout/Office";
import { getToken } from "@/lib/api-client";

/**
 * The signed-in guard, same as (farm)/layout.tsx — but the office screens get
 * the wide OfficeShell instead of the phone frame. See Office.tsx.
 */
export default function OfficeLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();

  useEffect(() => {
    if (getToken() === null) router.replace("/login");
  }, [router]);

  return <OfficeShell>{children}</OfficeShell>;
}
