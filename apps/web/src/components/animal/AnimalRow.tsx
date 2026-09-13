import Link from "next/link";

import { speciesGlyph, type Species } from "@/lib/calc";
import { age, eggs, gain, kg, litres, taka } from "@/lib/format";
import type { Animal } from "@/lib/types";

function Badge({ tone, children }: { tone: string; children: React.ReactNode }) {
  return (
    <span className={`rounded-[4px] px-1.5 py-px text-[10px] font-bold ${tone}`}>{children}</span>
  );
}

/** One line in the herd list: who it is, how it is doing, what it costs a day. */
export function AnimalRow({ animal }: { animal: Animal }) {
  const belowNormal = animal.below_normal;
  const state = animal.breeding_state;

  return (
    <Link
      href={`/animals/${animal.id}`}
      className="bg-card border-line text-ink mb-2.5 flex w-full items-center gap-3 rounded-lg border p-[11px] text-left no-underline"
    >
      <div
        aria-hidden
        className="bg-avatar border-line grid size-[50px] shrink-0 place-items-center rounded-sm border text-[25px]"
      >
        {speciesGlyph(animal.species as Species)}
      </div>

      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-[15px] font-bold">
          {animal.name}
          <span className="rounded-[4px] bg-tag px-1.5 py-px text-[10.5px] font-bold text-[#3A2C05]">
            {animal.tag}
          </span>
          {state === "pregnant" ? (
            <Badge tone="bg-[#E8EEF4] text-[#1F4E68]">pregnant</Badge>
          ) : state === "lactating" ? (
            <Badge tone="bg-[#E2EEF3] text-milk">{litres(animal.production_per_day)}/day</Badge>
          ) : state === "laying" ? (
            <Badge tone="bg-[#FBF0D8] text-[#7A5E0B]">
              {eggs(animal.production_per_day)} eggs/day
            </Badge>
          ) : null}
          {animal.for_sale ? (
            <Badge tone="bg-ink text-white">{taka(animal.asking_price)}</Badge>
          ) : null}
        </div>
        <div className="text-soft mt-1 text-xs leading-snug">
          {animal.breed ?? "—"} · {age(animal.age_days)} · feed {taka(animal.feed_cost_per_day)}
          /day
        </div>
      </div>

      <div className="shrink-0 text-right">
        <b className="block text-base">{kg(animal.latest_weight_kg)}</b>
        <span
          className={`text-[10.5px] font-semibold ${belowNormal ? "text-soft" : "text-grass"}`}
        >
          {animal.adg === null ? "no gain yet" : `${gain(animal.adg)}/day`}
        </span>
      </div>
    </Link>
  );
}
