"use client";

import Link from "next/link";
import { useState } from "react";

import { AnimalRow } from "@/components/animal/AnimalRow";
import { Screen, Title } from "@/components/layout/Phone";
import { AccountButton, TopBar } from "@/components/layout/TopBar";
import { Alert, Empty, Skeleton } from "@/components/ui/Block";
import { Chip, ChipRow } from "@/components/ui/Chip";
import { StatStrip, StatTile } from "@/components/ui/StatTile";
import { eggs, litres, taka } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useAnimals, type HerdFilter } from "@/lib/queries/animals";
import { useAlerts, useHerdStats } from "@/lib/queries/reports";

type FilterKey = "all" | "cow" | "goat" | "hen" | "female" | "sale";

const FILTERS: { key: FilterKey; query: HerdFilter }[] = [
  { key: "all", query: {} },
  { key: "cow", query: { species: "cow" } },
  { key: "goat", query: { species: "goat" } },
  { key: "hen", query: { species: "hen" } },
  { key: "female", query: { sex: "female" } },
  { key: "sale", query: { for_sale: "true" } },
];

/**
 * The farm screen. It is opened every morning, so it answers three questions
 * before anything else: how much feed today, what is due, and is anything
 * falling behind.
 */
export default function HerdPage() {
  const [filter, setFilter] = useState<FilterKey>("all");
  const active = FILTERS.find((f) => f.key === filter) ?? FILTERS[0]!;

  const stats = useHerdStats();
  const alerts = useAlerts();
  const animals = useAnimals(active.query);

  return (
    <>
      <TopBar action={<AccountButton />} />
      <Screen>
        <Title sub={t("herd.sub")}>{t("herd.title")}</Title>

        <StatStrip>
          {stats.data ? (
            <>
              <StatTile value={stats.data.animal_count} label={t("herd.animals")} />
              <StatTile value={taka(stats.data.feed_cost_today)} label={t("herd.feedToday")} />
              <StatTile value={litres(stats.data.milk_litres_today)} label={t("herd.milkToday")} />
              <StatTile value={eggs(stats.data.egg_count_today)} label={t("herd.eggsToday")} />
            </>
          ) : (
            // Placeholder tiles, not a spinner: the layout never jumps.
            [0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-[58px] flex-1" />)
          )}
        </StatStrip>

        {alerts.data ? (
          alerts.data.count > 0 ? (
            <Alert>
              <b>
                {alerts.data.count} thing{alerts.data.count > 1 ? "s" : ""} {t("herd.toCheck")}.
              </b>
              <br />
              {alerts.data.alerts.slice(0, 3).map((a) => (
                <span key={`${a.animal_id}-${a.kind}-${a.message}`}>
                  {a.name} ({a.tag}) — {a.message}.
                  <br />
                </span>
              ))}
            </Alert>
          ) : (
            <Alert tone="good">{t("herd.nothingDue")}</Alert>
          )
        ) : null}

        <ChipRow>
          {FILTERS.map((f) => (
            <Chip
              key={f.key}
              label={t(`herd.filters.${f.key}`)}
              pressed={filter === f.key}
              onClick={() => setFilter(f.key)}
            />
          ))}
        </ChipRow>

        {animals.isError ? (
          <Alert>{animals.error.message}</Alert>
        ) : animals.data ? (
          animals.data.length > 0 ? (
            animals.data.map((animal) => <AnimalRow key={animal.id} animal={animal} />)
          ) : (
            <Empty title={t("herd.empty")}>{t("herd.emptyBody")}</Empty>
          )
        ) : (
          [0, 1, 2].map((i) => <Skeleton key={i} className="mb-2.5 h-[74px] w-full" />)
        )}
      </Screen>

      <Link
        href="/animals/new"
        aria-label={t("nav.add")}
        className="bg-tag shadow-fab absolute right-4 bottom-[76px] grid size-[54px] place-items-center rounded-full text-[29px] text-[#3A2C05] no-underline"
      >
        +
      </Link>
    </>
  );
}
