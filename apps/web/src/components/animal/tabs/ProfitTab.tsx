"use client";

import { CostBars } from "@/components/charts/CostBars";
import { Block } from "@/components/ui/Block";
import { Button } from "@/components/ui/Button";
import { Log, LogRow } from "@/components/ui/Log";
import { Gain, GainRow } from "@/components/ui/StatTile";
import { useToast } from "@/components/ui/Toast";
import { dateShort, kg, taka, takaSigned } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useDelist } from "@/lib/queries/animals";
import type { AnimalDetail } from "@/lib/types";

/**
 * Every private number in the product is on this tab, and none of it reaches
 * the buyer page — see the public schema on the API side.
 */
export function ProfitTab({
  animal,
  onSetPrice,
}: {
  animal: AnimalDetail;
  onSetPrice: () => void;
}) {
  const delist = useDelist(animal.id);
  const { toast } = useToast();

  const pnl = animal.pnl;
  if (!pnl) {
    // finance.view is off for this member — the API never sends cost/margin
    // data at all (see AnimalDetail on the backend), not just hides it here.
    return (
      <Block title={t("animal.tabs.profit")}>
        <p className="text-soft text-[13px] leading-snug">
          You don&apos;t have permission to see costs and profit for this farm.
        </p>
      </Block>
    );
  }
  const net = Number(pnl.net);
  const isFlock = animal.species === "hen";
  const margin = animal.profit_at_asking_price;
  // Guaranteed alongside pnl by the backend (api/v1/presenters.py) — either
  // the whole profit tab is populated, or none of it is.
  const lifetimeDays = animal.lifetime_days ?? 0;
  const feedCostPerDay = animal.feed_cost_per_day ?? 0;
  const lifetimeFeedCost = animal.lifetime_feed_cost ?? 0;
  const lifetimeMedicineCost = animal.lifetime_medicine_cost ?? 0;
  const lifetimeCost = animal.lifetime_cost ?? 0;

  return (
    <>
      <Block title={t("animal.thisMonth")}>
        <CostBars
          rows={[
            { key: "feed", name: "Feed", amount: Number(pnl.feed_cost), tone: "alert" },
            { key: "med", name: "Medicine", amount: Number(pnl.medicine_cost), tone: "alert" },
            {
              key: "income",
              name: isFlock ? "Eggs" : "Milk",
              amount: Number(pnl.income),
              tone: "grass",
            },
          ]}
        />
        <GainRow>
          <Gain
            value={takaSigned(net)}
            label={t("animal.netMonth")}
            tone={net >= 0 ? "grass" : "alert"}
          />
          <Gain
            value={`${lifetimeDays} ${t("common.days")}`}
            label={animal.purchase_date ? "since you bought" : "on record"}
          />
        </GainRow>

        {pnl.is_fattening ? (
          // Rule 4: a fattening animal is negative every month by design.
          <p className="text-soft mt-2.5 text-[12.5px] leading-snug">
            No milk or eggs yet, so this animal is being grown and pays back once, at sale. A
            negative month here is normal.
          </p>
        ) : null}
      </Block>

      <Block title={t("animal.ifYouSell")}>
        <Log>
          {animal.purchase_price ? (
            <LogRow
              when={dateShort(animal.purchase_date)}
              title="Buying price"
              note="paid at purchase"
              amount={`−${taka(animal.purchase_price)}`}
              tone="out"
            />
          ) : (
            <LogRow when="—" title="Born on the farm" note="no buying cost" amount="৳0" />
          )}
          <LogRow
            when={`${lifetimeDays}d`}
            title="Feed so far"
            note={`${taka(feedCostPerDay)} per day`}
            amount={`−${taka(lifetimeFeedCost)}`}
            tone="out"
          />
          <LogRow
            when="—"
            title="Medicine and vaccine"
            amount={`−${taka(lifetimeMedicineCost)}`}
            tone="out"
          />
        </Log>

        <GainRow>
          <Gain value={taka(lifetimeCost)} label={t("animal.totalCost")} />
          <Gain
            value={animal.cost_per_kg_live === null ? "—" : taka(animal.cost_per_kg_live)}
            label={`${t("animal.perKgLive")} (${kg(animal.latest_weight_kg)})`}
          />
        </GainRow>

        {animal.for_sale && margin !== null && margin !== undefined ? (
          <>
            <p className="text-soft mt-2.5 text-[12.5px] leading-snug">
              Listed at <b className="text-ink">{taka(animal.asking_price)}</b>. That leaves{" "}
              <b className={Number(margin) >= 0 ? "text-grass" : "text-alert"}>{taka(margin)}</b>{" "}
              after everything you have put in.
            </p>
            <div className="mt-2.5 flex gap-2">
              <Button variant="ghost" full onClick={onSetPrice}>
                {t("animal.changePrice")}
              </Button>
              <Button
                variant="ghost"
                full
                disabled={delist.isPending}
                onClick={() =>
                  delist.mutate(undefined, { onSuccess: () => toast(t("toast.delisted")) })
                }
              >
                {t("animal.removeListing")}
              </Button>
            </div>
          </>
        ) : (
          <div className="mt-2.5">
            <Button full onClick={onSetPrice}>
              {t("animal.listForSale")}
            </Button>
          </div>
        )}
      </Block>
    </>
  );
}
