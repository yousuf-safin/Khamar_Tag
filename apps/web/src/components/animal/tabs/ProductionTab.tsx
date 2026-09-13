"use client";

import { ProductionBars } from "@/components/charts/ProductionBars";
import { Block, Empty } from "@/components/ui/Block";
import { LinkButton } from "@/components/ui/Button";
import { Log, LogRow } from "@/components/ui/Log";
import { Gain, GainRow } from "@/components/ui/StatTile";
import { DEFAULT_EGG_PRICE, DEFAULT_MILK_PRICE, offspringWord, type Species } from "@/lib/calc";
import { dateShort, eggs, litres, taka } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useProduction } from "@/lib/queries/entries";
import type { AnimalDetail } from "@/lib/types";

export function ProductionTab({
  animal,
  onAddProduction,
  onUpdateBreeding,
}: {
  animal: AnimalDetail;
  onAddProduction: () => void;
  onUpdateBreeding: () => void;
}) {
  const entries = useProduction(animal.id);
  const isFlock = animal.species === "hen";
  const kind = isFlock ? "egg" : "milk";
  const unitPrice = isFlock ? DEFAULT_EGG_PRICE : DEFAULT_MILK_PRICE;

  const perDay = Number(animal.production_per_day) || 0;
  const feedPerDay = Number(animal.feed_cost_per_day) || 0;
  const breeding = animal.breeding;

  return (
    <>
      <Block
        title={isFlock ? t("animal.eggsCollected") : t("animal.milkCollected")}
        action={<LinkButton onClick={onAddProduction}>{t("animal.addToday")}</LinkButton>}
      >
        {perDay > 0 ? (
          <>
            <ProductionBars entries={entries.data ?? []} kind={kind} />
            <GainRow>
              <Gain
                value={isFlock ? `${eggs(perDay)} eggs` : litres(perDay)}
                label="per day average"
              />
              <Gain
                value={taka(perDay * unitPrice)}
                label={`income per day at ${taka(unitPrice)}/${isFlock ? "egg" : "L"}`}
              />
              <Gain
                value={taka(feedPerDay / perDay)}
                label={`feed cost per ${isFlock ? "egg" : "litre"}`}
              />
            </GainRow>
          </>
        ) : (
          <Empty title="Nothing recorded yet">
            Add today&apos;s {isFlock ? "eggs" : "milk"} and the chart starts from tomorrow.
          </Empty>
        )}
      </Block>

      <Block
        title={t("animal.breeding")}
        action={<LinkButton onClick={onUpdateBreeding}>{t("animal.updateStatus")}</LinkButton>}
      >
        <div className="text-[13.5px] leading-relaxed">
          {breeding?.state === "pregnant" && breeding.expected_delivery_on ? (
            <>
              <b>Pregnant.</b> Mated {dateShort(breeding.mated_on)}, expected to deliver{" "}
              <b>{dateShort(breeding.expected_delivery_on)}</b>
              {breeding.days_to_delivery !== null && breeding.days_to_delivery !== undefined
                ? ` — ${breeding.days_to_delivery} days away`
                : ""}
              .
              <br />
              <span className="text-soft">
                Increase concentrate in the last month and keep her separate before delivery.
              </span>
            </>
          ) : breeding?.state === "lactating" ? (
            <>
              <b>In milk.</b>{" "}
              {breeding.delivered_on ? `Delivered ${dateShort(breeding.delivered_on)}.` : ""}{" "}
              {breeding.mated_on ? `Mated again ${dateShort(breeding.mated_on)}.` : ""}
            </>
          ) : breeding?.state === "laying" ? (
            <>
              <b>Laying.</b> {animal.head_count} birds, {eggs(perDay)} eggs a day
              {breeding.lay_rate_percent !== null && breeding.lay_rate_percent !== undefined
                ? `, which is ${Math.round(Number(breeding.lay_rate_percent))} percent lay rate`
                : ""}
              .
            </>
          ) : (
            <>
              <b>Not pregnant.</b> Record the mating date and the delivery date is calculated for
              you.
            </>
          )}
        </div>

        {animal.offspring.length > 0 ? (
          <div className="mt-2.5">
            <Log>
              {animal.offspring.map((young) => (
                <LogRow
                  key={young.id}
                  when={dateShort(young.date_of_birth)}
                  title={
                    <>
                      {young.name}{" "}
                      <span className="bg-tag rounded-[4px] px-1.5 py-px text-[10.5px] font-bold text-[#3A2C05]">
                        {young.tag}
                      </span>
                    </>
                  }
                  note={`born here, own record · ${offspringWord(animal.species as Species)}`}
                />
              ))}
            </Log>
          </div>
        ) : (
          <p className="text-soft mt-2.5 text-[12.5px] leading-snug">{t("animal.noOffspring")}</p>
        )}
      </Block>
    </>
  );
}
