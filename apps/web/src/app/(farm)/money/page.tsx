"use client";

import Link from "next/link";

import { CostBars } from "@/components/charts/CostBars";
import { Screen, Title } from "@/components/layout/Phone";
import { Alert, Block, Skeleton } from "@/components/ui/Block";
import { Log, LogRow } from "@/components/ui/Log";
import { eggs, litres, taka, takaSigned } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useSummary } from "@/lib/queries/reports";

/**
 * The farm's last 30 days. The line that matters most is "which animals earn":
 * a milking cow should be positive every month, a fattening bull should not.
 */
export default function MoneyPage() {
  const { data, isError, error } = useSummary(30);

  if (isError) {
    return (
      <Screen>
        <Title>{t("money.title")}</Title>
        <Alert>{error.message}</Alert>
      </Screen>
    );
  }

  if (!data) {
    return (
      <Screen>
        <Title sub={t("money.sub")}>{t("money.title")}</Title>
        <Skeleton className="h-[168px] w-full" />
        <Skeleton className="mt-3 h-48 w-full" />
      </Screen>
    );
  }

  const net = Number(data.net);
  const earners = [...data.per_animal].sort((a, b) => Number(b.net) - Number(a.net));

  return (
    <Screen>
      <Title sub={t("money.sub")}>{t("money.title")}</Title>

      <div className="bg-ink mb-3 rounded-lg p-4 text-white">
        <div className="text-[11.5px] text-[#A9BCAE]">{t("money.last30")}</div>
        <div
          className="my-1 text-[30px] leading-tight font-bold tracking-tight"
          style={{ color: net >= 0 ? "#9BD3AE" : "#F0A896" }}
        >
          {takaSigned(net)}
        </div>
        <div className="text-[11.5px] text-[#A9BCAE]">
          income {taka(data.income)} minus costs{" "}
          {taka(Number(data.feed_cost) + Number(data.medicine_cost))}
        </div>
        <div className="mt-3 flex gap-2">
          {[
            { label: t("money.feed"), value: taka(data.feed_cost) },
            { label: t("money.medicine"), value: taka(data.medicine_cost) },
            { label: t("money.milkSold"), value: litres(data.milk_litres) },
            { label: t("money.eggs"), value: eggs(data.egg_count) },
          ].map((item) => (
            <div key={item.label} className="flex-1 rounded-sm bg-white/10 px-2.5 py-2">
              <b className="block text-[15px]">{item.value}</b>
              <span className="text-[10px] text-[#A9BCAE]">{item.label}</span>
            </div>
          ))}
        </div>
      </div>

      <Block title={t("money.feedPerAnimal")}>
        <CostBars
          rows={[...data.per_animal]
            .sort((a, b) => Number(b.feed_cost) - Number(a.feed_cost))
            .map((line) => ({
              key: line.animal_id,
              name: line.name,
              amount: Number(line.feed_cost),
            }))}
        />
        <p className="text-soft mt-2 text-[12.5px] leading-snug">
          Feed is {data.feed_share_percent} percent of what the farm spent this month.
        </p>
      </Block>

      <Block title={t("money.whichEarn")}>
        <Log>
          {earners.map((line) => (
            <LogRow
              key={line.animal_id}
              when={line.tag.slice(0, 2)}
              title={<Link href={`/animals/${line.animal_id}`} className="text-ink no-underline">{line.name}</Link>}
              note={
                line.is_fattening
                  ? t("animal.growingForMeat")
                  : line.production_kind === "egg"
                    ? `${eggs(line.production_per_day)} eggs/day`
                    : `${litres(line.production_per_day)}/day`
              }
              amount={takaSigned(line.net)}
              tone={Number(line.net) >= 0 ? "in" : "out"}
            />
          ))}
        </Log>
        <p className="text-soft mt-2 text-[12.5px] leading-snug">{t("money.earnNote")}</p>
      </Block>

      <Block title={t("money.feedPrices")}>
        <Log>
          {data.feed_prices.map((price) => (
            <LogRow
              key={price.id}
              title={
                <>
                  {price.name_en}{" "}
                  {price.name_bn ? (
                    <span className="bn text-soft font-normal">{price.name_bn}</span>
                  ) : null}
                </>
              }
              amount={`${taka(price.price_per_kg)}/kg`}
            />
          ))}
        </Log>
        <p className="text-soft mt-1.5 text-[12.5px] leading-snug">{t("money.pricesNote")}</p>
      </Block>
    </Screen>
  );
}
