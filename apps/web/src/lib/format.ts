/**
 * Display formatting. Money is rounded here and only here.
 *
 * Every amount arrives from the API as a decimal string (never a float), so
 * these take `string | number | null` and do the parse themselves.
 */

export type Num = string | number | null | undefined;

function toNumber(value: Num): number | null {
  if (value === null || value === undefined || value === "") return null;
  const n = typeof value === "number" ? value : Number(value);
  return Number.isFinite(n) ? n : null;
}

/** ৳1,68,000 — Indian grouping, which is what a Bangladeshi reader expects. */
export function taka(value: Num): string {
  const n = toNumber(value);
  if (n === null) return "—";
  return "৳" + Math.round(n).toLocaleString("en-IN");
}

/** Signed, for a line that could go either way. */
export function takaSigned(value: Num): string {
  const n = toNumber(value);
  if (n === null) return "—";
  return (n < 0 ? "−" : "+") + taka(Math.abs(n));
}

/** Whole kg above 100, one decimal below — a 22.9 kg goat and a 372 kg bull. */
export function kg(value: Num, suffix = "kg"): string {
  const n = toNumber(value);
  if (n === null) return "—";
  const rounded = Math.abs(n) >= 100 ? Math.round(n) : Math.round(n * 10) / 10;
  return `${rounded}${suffix ? " " + suffix : ""}`;
}

/** Daily gain, where three decimals is the difference between species. */
export function gain(value: Num): string {
  const n = toNumber(value);
  if (n === null) return "—";
  const rounded = Math.round(n * 1000) / 1000;
  return `${rounded > 0 ? "+" : ""}${rounded}`;
}

export function litres(value: Num): string {
  const n = toNumber(value);
  if (n === null) return "—";
  return `${Math.round(n * 10) / 10} L`;
}

export function eggs(value: Num): string {
  const n = toNumber(value);
  if (n === null) return "—";
  return `${Math.round(n)}`;
}

export function count(value: Num): number {
  return Math.round(toNumber(value) ?? 0);
}

export function percent(value: Num): string {
  const n = toNumber(value);
  if (n === null) return "—";
  return `${Math.round(n)}%`;
}

/** "4 Sep" — short enough for a chart axis and a log row. */
export function dateShort(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso + (iso.length === 10 ? "T00:00:00" : ""));
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleDateString("en-GB", { day: "numeric", month: "short" });
}

/** "Sep" from a YYYY-MM month key. */
export function monthShort(monthKey: string): string {
  const d = new Date(`${monthKey}-01T00:00:00`);
  if (Number.isNaN(d.getTime())) return monthKey;
  return d.toLocaleDateString("en-GB", { month: "short" });
}

/** Days, then months, then years — how age is actually said out loud. */
export function age(days: number | null | undefined): string {
  if (days === null || days === undefined) return "age not recorded";
  if (days < 70) return `${Math.round(days)} days`;
  const months = Math.round(days / 30.4);
  if (months < 24) return `${months} months`;
  return `${Math.floor(months / 12)}y ${months % 12}m`;
}

export function today(): string {
  return new Date().toISOString().slice(0, 10);
}
