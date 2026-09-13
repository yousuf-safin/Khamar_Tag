import { dateShort } from "@/lib/format";

type Entry = { recorded_on: string; quantity: string };

/** The last seven days of milk or eggs. */
export function ProductionBars({
  entries,
  kind,
}: {
  entries: Entry[];
  kind: "milk" | "egg";
}) {
  const recent = [...entries]
    .sort((a, b) => b.recorded_on.localeCompare(a.recorded_on))
    .slice(0, 7)
    .reverse();

  if (recent.length === 0) return null;

  const W = 300;
  const H = 110;
  const pad = { l: 30, r: 6, t: 8, b: 18 };
  const max = Math.max(...recent.map((r) => Number(r.quantity))) * 1.15 || 1;
  const slot = (W - pad.l - pad.r) / recent.length;
  const barWidth = slot - 8;
  const colour = kind === "egg" ? "#E9B93B" : "#2B6C8F";

  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      className="h-auto w-full"
      role="img"
      aria-label={`Last ${recent.length} days of ${kind === "egg" ? "eggs" : "milk"}`}
    >
      {recent.map((entry, i) => {
        const value = Number(entry.quantity);
        const height = (value / max) * (H - pad.t - pad.b);
        const x = pad.l + i * slot + 4;
        return (
          <g key={entry.recorded_on}>
            <rect
              x={x}
              y={H - pad.b - height}
              width={barWidth}
              height={height}
              rx="3"
              fill={colour}
            />
            <text
              x={x + barWidth / 2}
              y={H - pad.b - height - 4}
              textAnchor="middle"
              fontSize="9"
              fill="#5B6F62"
            >
              {Math.round(value * 10) / 10}
            </text>
            <text
              x={x + barWidth / 2}
              y={H - 5}
              textAnchor="middle"
              fontSize="8.5"
              fill="#8C9C8E"
            >
              {dateShort(entry.recorded_on)}
            </text>
          </g>
        );
      })}
      <text x={pad.l - 6} y="14" textAnchor="end" fontSize="9" fill="#8C9C8E">
        {kind === "egg" ? "eggs" : "L"}
      </text>
    </svg>
  );
}
