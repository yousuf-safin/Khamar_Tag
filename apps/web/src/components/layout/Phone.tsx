/**
 * The phone-width frame. Everything the farmer sees lives inside it, and on a
 * desktop it stays a phone rather than stretching — the product is a phone app
 * and pretending otherwise would hide the real layout.
 */
export function Phone({ children }: { children: React.ReactNode }) {
  return (
    <div className="bg-paper relative flex min-h-screen w-full max-w-phone flex-col overflow-hidden sm:my-6 sm:h-[860px] sm:min-h-0 sm:rounded-[34px] sm:border sm:border-[#C6D0C4] sm:shadow-phone">
      {children}
    </div>
  );
}

export function Screen({ children }: { children: React.ReactNode }) {
  return <main className="flex-1 overflow-y-auto px-[18px] pb-24">{children}</main>;
}

export function Title({ children, sub }: { children: React.ReactNode; sub?: React.ReactNode }) {
  return (
    <>
      <h2 className="mt-1 mb-0.5 text-[23px] tracking-tight">{children}</h2>
      {sub ? (
        <p className="text-soft mb-4 max-w-[36ch] text-[13px] leading-snug">{sub}</p>
      ) : null}
    </>
  );
}
