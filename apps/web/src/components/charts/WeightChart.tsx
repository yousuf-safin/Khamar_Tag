import { bandProjection, type Species } from "@/lib/calc";
import { dateShort, kg } from "@/lib/format";

type Point = { recorded_on: string; weight_kg: string };

/**
 * Weight over time, with the species' normal range shaded behind it.
 *
 * Hand-drawn SVG rather than a chart library: it is forty lines, and a chart
 * library is tens of kilobytes the farmer would pay for on 3G.
 */
export function WeightChart({
  points,
  species,
  className = "",
}: {
  points: Point[];
  species: Species;
  className?: string;
}) {
  const sorted = [...points].sort((a, b) => a.recorded_on.localeCompare(b.recorded_on));
  if (sorted.length === 0) return null;

  const W = 300;
  const H = 140;
  const pad = { l: 32, r: 8, t: 10, b: 20 };

  const first = sorted[0]!;
  const start = new Date(first.recorded_on).getTime();
  const xs = sorted.map((p) => (new Date(p.recorded_on).getTime() - start) / 86_400_000);
  const ys = sorted.map((p) => Number(p.weight_kg));
  const spanDays = Math.max(...xs, 1);

  const [bandLow, bandHigh] = bandProjection(species, ys[0]!, spanDays);
  const maxY = Math.max(...ys, bandHigh) * 1.08;

  const X = (v: number) => pad.l + (v / spanDays) * (W - pad.l - pad.r);
  const Y = (v: number) => H - pad.b - (v / maxY) * (H - pad.t - pad.b);

  const line = sorted
    .map((_, i) => `${i ? "L" : "M"}${X(xs[i]!).toFixed(1)} ${Y(ys[i]!).toFixed(1)}`)
    .join(" ");

  const gridlines = [0, 1, 2, 3].map((i) => (maxY * i) / 3);

  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      className={`h-auto w-full ${className}`}
      role="img"
      aria-label={`Weight history: ${sorted.length} weigh-ins, latest ${kg(ys[ys.length - 1])}`}
    >
      {gridlines.map((v) => (
        <g key={v}>
          <line x1={pad.l} y1={Y(v)} x2={W - pad.r} y2={Y(v)} stroke="#E3E9E1" />
          <text x={pad.l - 6} y={Y(v) + 3.5} textAnchor="end" fontSize="9" fill="#8C9C8E">
            {Math.round(v)}
          </text>
        </g>
      ))}

      {/* The band a normal animal of this species would be inside by now. */}
      <path
        d={`M${X(0)} ${Y(ys[0]!)} L${X(spanDays)} ${Y(bandHigh)} L${X(spanDays)} ${Y(bandLow)} Z`}
        fill="#2E7D52"
        opacity="0.1"
      />

      <path d={line} fill="none" stroke="#2E7D52" strokeWidth="2.2" strokeLinejoin="round" />

      {sorted.map((p, i) => {
        const isLast = i === sorted.length - 1;
        return (
          <circle
            key={p.recorded_on + i}
            cx={X(xs[i]!)}
            cy={Y(ys[i]!)}
            r={isLast ? 4 : 2.5}
            fill={isLast ? "#E9B93B" : "#2E7D52"}
            stroke="#fff"
            strokeWidth="1.4"
          />
        );
      })}

      {sorted.map((p, i) =>
        i % 2 === 0 || i === sorted.length - 1 ? (
          <text
            key={`x${i}`}
            x={X(xs[i]!)}
            y={H - 6}
            textAnchor="middle"
            fontSize="9"
            fill="#8C9C8E"
          >
            {dateShort(p.recorded_on)}
          </text>
        ) : null,
      )}
    </svg>
  );
}

export function ChartLegend() {
  return (
    <div className="text-soft mt-2 flex gap-3.5 text-[11px]">
      <span>
        <i className="bg-grass mr-1.5 inline-block h-0.5 w-3.5 align-[3px]" />
        Your animal
      </span>
      <span>
        <i className="mr-1.5 inline-block h-2 w-3.5 rounded-[2px] bg-[#A9C7B4] align-[-1px]" />
        Normal range
      </span>
    </div>
  );
}
