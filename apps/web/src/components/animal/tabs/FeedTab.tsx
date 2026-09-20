"use client";

import { Block } from "@/components/ui/Block";
import { LinkButton } from "@/components/ui/Button";
import { CostBars } from "@/components/charts/CostBars";
import { Log, LogRow } from "@/components/ui/Log";
import { Gain, GainRow } from "@/components/ui/StatTile";
import { dateShort, kg, taka } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useFeedEntries } from "@/lib/queries/entries";
import type { AnimalDetail } from "@/lib/types";

/** The benchmark for the species, read against this animal's actual number. */
const BENCHMARK: Record<string, { ceiling: number; note: string }> = {
  cow: { ceiling: 260, note: "where fattening stops paying at current beef rates" },
  goat: { ceiling: 220, note: "where Black Bengal goats on grass and bran usually sit" },
};

function guidance(species: string, costPerKg: string | null | undefined): string {
  const benchmark = BENCHMARK[species];
  if (!benchmark) return "Layer flocks are judged on feed cost per egg, shown in the Eggs tab.";
  const value = Number(costPerKg);
  if (!Number.isFinite(value)) return "";
  // Say which side of the line this animal is on, rather than stating the line.
  return value > benchmark.ceiling
    ? `That is above ৳${benchmark.ceiling} per kg of gain, ${benchmark.note}. Worth selling sooner.`
    : `That is under ৳${benchmark.ceiling} per kg of gain, ${benchmark.note}. This one is still paying.`;
}

export function FeedTab({
  animal,
  onAddFeed,
}: {
  animal: AnimalDetail;
  onAddFeed: () => void;
}) {
  const entries = useFeedEntries(animal.id);
  const rows = entries.data ?? [];

  // Feed spend grouped by what it was, over the window the API already scoped.
  const byItem = new Map<string, { name: string; bn: string | null; amount: number }>();
  for (const row of rows) {
    const key = row.feed_item_id ?? row.feed_name_en ?? "other";
    const existing = byItem.get(key);
    const amount = Number(row.cost);
    if (existing) existing.amount += amount;
    else
      byItem.set(key, {
        name: row.feed_name_en ?? "Other",
        bn: row.feed_name_bn ?? null,
        amount,
      });
  }

  return (
    <>
      <Block
        title={t("animal.feedGiven")}
        action={<LinkButton onClick={onAddFeed}>{t("animal.addFeed")}</LinkButton>}
      >
        {animal.feed_cost_per_day !== null && animal.pnl ? (
          <GainRow>
            <Gain value={taka(animal.feed_cost_per_day)} label={t("animal.perDay")} />
            <Gain value={taka(animal.pnl.feed_cost)} label={t("animal.last30")} />
            <Gain
              value={animal.cost_per_kg_gain === null ? "—" : taka(animal.cost_per_kg_gain)}
              label={t("animal.costPerKg")}
            />
          </GainRow>
        ) : null}

        {byItem.size > 0 ? (
          <div className="mt-3">
            <CostBars
              rows={[...byItem.entries()].map(([key, item]) => ({
                key,
                amount: item.amount,
                name: (
                  <>
                    {item.name}
                    {item.bn ? (
                      <>
                        <br />
                        <span className="bn text-[10.5px]">{item.bn}</span>
                      </>
                    ) : null}
                  </>
                ),
              }))}
            />
          </div>
        ) : null}

        {animal.cost_per_kg_gain !== null ? (
          <p className="text-soft mt-2.5 text-[12.5px] leading-snug">
            {guidance(animal.species, animal.cost_per_kg_gain)}
          </p>
        ) : (
          <p className="text-soft mt-2.5 text-[12.5px] leading-snug">
            Two weigh-ins and some feed logged, and the cost of each kg gained appears here.
          </p>
        )}
      </Block>

      <Block title={t("animal.recentEntries")}>
        <Log>
          {rows.slice(0, 8).map((row) => (
            <LogRow
              key={row.id}
              when={dateShort(row.fed_on)}
              title={
                <>
                  {row.feed_name_en}{" "}
                  {row.feed_name_bn ? (
                    <span className="bn text-soft font-normal">{row.feed_name_bn}</span>
                  ) : null}
                </>
              }
              note={kg(row.quantity_kg)}
              amount={`−${taka(row.cost)}`}
              tone="out"
            />
          ))}
        </Log>
      </Block>
    </>
  );
}
