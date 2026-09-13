import { Bar } from "@/components/ui/Bars";
import { taka } from "@/lib/format";

export type CostRow = { key: string; name: React.ReactNode; amount: number; tone?: "grass" | "alert" };

/** A set of horizontal bars scaled to the largest row. */
export function CostBars({ rows }: { rows: CostRow[] }) {
  const max = Math.max(...rows.map((r) => Math.abs(r.amount)), 1);
  return (
    <div>
      {rows.map((row) => (
        <Bar
          key={row.key}
          name={row.name}
          value={taka(row.amount)}
          fraction={Math.abs(row.amount) / max}
          tone={row.tone ?? "alert"}
        />
      ))}
    </div>
  );
}
