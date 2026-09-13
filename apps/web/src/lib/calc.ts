/**
 * Client-side mirrors of `apps/api/app/services/`.
 *
 * These exist for one reason: when a farmer saves a feed entry, the number on
 * screen should change before the request comes back. The server's answer is
 * authoritative and overwrites this the moment it arrives.
 *
 * Do not add a calculation here that does not already exist and is not already
 * tested in `services/`. If the two ever disagree, the server is right.
 */

export type Species = "cow" | "goat" | "hen";

/** Mirrors NORMAL_DAILY_GAIN in app/core/constants.py. */
export const NORMAL_DAILY_GAIN: Record<Species, [number, number]> = {
  cow: [0.45, 0.75],
  goat: [0.08, 0.14],
  hen: [0.012, 0.022],
};

/** Mirrors GESTATION_DAYS. Poultry is absent on purpose. */
export const GESTATION_DAYS: Partial<Record<Species, number>> = {
  cow: 283,
  goat: 150,
};

export const DEFAULT_MILK_PRICE = 72;
export const DEFAULT_EGG_PRICE = 12;

export type Point = { on: string; kg: number };

function days(from: string, to: string): number {
  return (new Date(to).getTime() - new Date(from).getTime()) / 86_400_000;
}

/** (latest − previous) / days between. Mirrors services/growth.average_daily_gain. */
export function averageDailyGain(points: Point[]): number | null {
  if (points.length < 2) return null;
  const sorted = [...points].sort((a, b) => a.on.localeCompare(b.on));
  const prev = sorted[sorted.length - 2];
  const last = sorted[sorted.length - 1];
  if (!prev || !last) return null;
  const span = days(prev.on, last.on);
  if (span <= 0) return null;
  return (last.kg - prev.kg) / span;
}

export function isBelowNormal(species: Species, adg: number | null): boolean {
  if (adg === null) return false;
  return adg < NORMAL_DAILY_GAIN[species][0];
}

/** The shaded band on the weight chart. Mirrors services/growth.band_projection. */
export function bandProjection(
  species: Species,
  startKg: number,
  spanDays: number,
): [number, number] {
  const [low, high] = NORMAL_DAILY_GAIN[species];
  return [startKg + low * spanDays, startKg + high * spanDays];
}

/** mated_on + gestation. Mirrors services/breeding.expected_delivery. */
export function expectedDelivery(species: Species, matedOn: string | null): string | null {
  if (!matedOn) return null;
  const gestation = GESTATION_DAYS[species];
  if (gestation === undefined) return null;
  const due = new Date(matedOn + "T00:00:00");
  due.setDate(due.getDate() + gestation);
  return due.toISOString().slice(0, 10);
}

/** Mirrors services/breeding.lay_rate. */
export function layRate(eggsPerDay: number, headCount: number): number | null {
  if (headCount <= 0) return null;
  return (eggsPerDay / headCount) * 100;
}

/** What a feed entry will cost, shown before the server confirms it. */
export function feedCost(quantityKg: number, pricePerKg: number): number {
  return Math.round(quantityKg * pricePerKg * 100) / 100;
}

export function productionValue(quantity: number, unitPrice: number): number {
  return Math.round(quantity * unitPrice * 100) / 100;
}

export function speciesGlyph(species: Species): string {
  return species === "cow" ? "🐄" : species === "goat" ? "🐐" : "🐔";
}

export function offspringWord(species: Species): string {
  return species === "cow" ? "calves" : species === "goat" ? "kids" : "chicks";
}
