import Link from "next/link";

/**
 * Placeholder root. Phase 5 replaces this with the (farm) route group,
 * which owns "/" as the herd list.
 */
export default function Home() {
  return (
    <main className="flex min-h-screen w-full max-w-phone flex-col justify-center gap-4 bg-paper px-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Khamar Tag</h1>
        <p className="bn text-soft mt-1 text-sm">খামারের হিসাব</p>
      </div>
      <p className="text-soft text-sm leading-relaxed">
        Scaffold is up. The herd list, animal record, money screen and the public buyer page arrive
        in later phases.
      </p>
      <Link
        href="/api-health"
        className="bg-ink w-full rounded-md px-4 py-3 text-center text-sm font-bold text-white"
      >
        Check API health
      </Link>
    </main>
  );
}
