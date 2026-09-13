/** One of the four tiles above the herd list, and the smaller `gain` boxes. */
export function StatTile({ value, label }: { value: React.ReactNode; label: string }) {
  return (
    <div className="bg-card border-line flex-1 rounded-md border px-[11px] py-2.5">
      <b className="block text-[19px] tracking-tight">{value}</b>
      <span className="text-soft mt-0.5 block text-[10.5px] leading-tight">{label}</span>
    </div>
  );
}

export function StatStrip({ children }: { children: React.ReactNode }) {
  return <div className="mb-3 flex gap-2">{children}</div>;
}

export function Gain({
  value,
  label,
  tone,
}: {
  value: React.ReactNode;
  label: React.ReactNode;
  tone?: "grass" | "alert";
}) {
  const colour = tone === "grass" ? "text-grass" : tone === "alert" ? "text-alert" : "";
  return (
    <div className="bg-paper flex-1 rounded-sm px-[9px] py-2">
      <b className={`block text-[15px] ${colour}`}>{value}</b>
      <span className="text-soft block text-[10px] leading-tight">{label}</span>
    </div>
  );
}

export function GainRow({ children }: { children: React.ReactNode }) {
  return <div className="mt-[11px] flex gap-2">{children}</div>;
}
