/** The horizontal bar used for feed-by-item and feed-per-animal. */
export function Bar({
  name,
  value,
  fraction,
  tone = "grass",
}: {
  name: React.ReactNode;
  value: React.ReactNode;
  fraction: number;
  tone?: "grass" | "alert";
}) {
  const width = Math.max(0, Math.min(100, fraction * 100));
  return (
    <div className="flex items-center gap-2.5 py-1.5 text-[12.5px]">
      <span className="text-soft w-[86px] shrink-0">{name}</span>
      <span className="bg-paper h-2.5 flex-1 overflow-hidden rounded-md">
        <span
          className={`block h-full rounded-md ${tone === "alert" ? "bg-alert" : "bg-grass"}`}
          style={{ width: `${width}%` }}
        />
      </span>
      <span className="w-[62px] shrink-0 text-right font-semibold">{value}</span>
    </div>
  );
}
