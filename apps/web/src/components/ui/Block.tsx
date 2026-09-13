/** The white card every section of the animal record sits in. */
export function Block({
  title,
  action,
  children,
}: {
  title?: string;
  action?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <section className="bg-card border-line mb-[11px] rounded-lg border p-3.5">
      {title ? (
        <div className="mb-2.5 flex items-baseline justify-between">
          <h3 className="m-0 text-[14.5px] font-bold">{title}</h3>
          {action}
        </div>
      ) : null}
      {children}
    </section>
  );
}

export function Alert({
  tone = "warn",
  icon,
  children,
}: {
  tone?: "warn" | "good";
  icon?: string;
  children: React.ReactNode;
}) {
  const good = tone === "good";
  return (
    <div
      className={`mb-3 flex gap-2.5 rounded-[10px] border border-l-4 px-3 py-[11px] text-[12.5px] leading-snug ${
        good
          ? "border-[#C3DCCA] border-l-grass bg-[#E8F1EA]"
          : "border-l-alert border-[#EBC9BF] bg-[#FBEDE9]"
      }`}
    >
      <span aria-hidden>{icon ?? (good ? "✓" : "⚠")}</span>
      <div>{children}</div>
    </div>
  );
}

export function Empty({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <div className="text-soft px-5 py-8 text-center text-[13.5px] leading-relaxed">
      <b className="text-ink mb-1.5 block text-[15px]">{title}</b>
      {children}
    </div>
  );
}

/** A shimmerless placeholder — a spinner on the herd screen is the thing to avoid. */
export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`bg-line/60 animate-pulse rounded-md ${className}`} />;
}
