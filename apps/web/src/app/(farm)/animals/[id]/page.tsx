"use client";

import { use, useState } from "react";

import { BreedingSheet } from "@/components/animal/BreedingSheet";
import { FeedSheet } from "@/components/animal/FeedSheet";
import { HealthSheet } from "@/components/animal/HealthSheet";
import { PriceSheet } from "@/components/animal/PriceSheet";
import { ProductionSheet } from "@/components/animal/ProductionSheet";
import { ShareSheet } from "@/components/animal/ShareSheet";
import { PregnancyNote, TagCard } from "@/components/animal/TagCard";
import { WeightSheet } from "@/components/animal/WeightSheet";
import { FeedTab } from "@/components/animal/tabs/FeedTab";
import { GrowthTab } from "@/components/animal/tabs/GrowthTab";
import { HealthTab } from "@/components/animal/tabs/HealthTab";
import { ProductionTab } from "@/components/animal/tabs/ProductionTab";
import { ProfitTab } from "@/components/animal/tabs/ProfitTab";
import { Screen } from "@/components/layout/Phone";
import { BackLink } from "@/components/layout/TopBar";
import { Alert, Skeleton } from "@/components/ui/Block";
import { Button } from "@/components/ui/Button";
import { useToast } from "@/components/ui/Toast";
import { DEFAULT_EGG_PRICE, DEFAULT_MILK_PRICE, type Species } from "@/lib/calc";
import { t } from "@/lib/i18n";
import { useAnimal } from "@/lib/queries/animals";

type Tab = "growth" | "feed" | "production" | "health" | "profit";
type SheetName =
  | "feed"
  | "weight"
  | "production"
  | "breeding"
  | "health"
  | "price"
  | "share"
  | null;

/**
 * One animal, five tabs, and the sheets that write to it.
 *
 * The whole record arrives in a single `/animals/{id}` response so switching
 * tabs costs nothing; only the entry *lists* (feed, production, health) are
 * fetched per tab, and only when that tab is opened.
 */
export default function AnimalPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { data: animal, isError, error } = useAnimal(id);
  const { toast } = useToast();

  const [tab, setTab] = useState<Tab>("growth");
  const [sheet, setSheet] = useState<SheetName>(null);
  const close = () => setSheet(null);

  if (isError) {
    return (
      <Screen>
        <BackLink href="/" />
        <Alert>{error.message}</Alert>
      </Screen>
    );
  }

  if (!animal) {
    return (
      <Screen>
        <BackLink href="/" />
        <Skeleton className="h-[150px] w-full" />
        <Skeleton className="mt-3 h-10 w-full" />
        <Skeleton className="mt-3 h-64 w-full" />
      </Screen>
    );
  }

  const isFemale = animal.sex === "female";
  const isFlock = animal.species === "hen";

  const tabs: { key: Tab; label: string }[] = [
    { key: "growth", label: t("animal.tabs.growth") },
    { key: "feed", label: t("animal.tabs.feed") },
    ...(isFemale
      ? [
          {
            key: "production" as const,
            label: isFlock ? t("animal.tabs.eggs") : t("animal.tabs.milk"),
          },
        ]
      : []),
    { key: "health", label: t("animal.tabs.health") },
    { key: "profit", label: t("animal.tabs.profit") },
  ];

  return (
    <>
      <Screen>
        <BackLink href="/" />

        <TagCard
          tag={animal.tag}
          name={animal.name}
          species={animal.species as Species}
          breed={animal.breed}
          sex={animal.sex}
          ageDays={animal.age_days}
          weightKg={animal.latest_weight_kg}
          extra={
            animal.breeding?.state === "pregnant" ? (
              <PregnancyNote due={animal.breeding.expected_delivery_on} />
            ) : null
          }
          actions={
            <>
              <Button variant="tag" full className="py-2.5 text-xs" onClick={() => setSheet("share")}>
                {t("animal.shareQr")}
              </Button>
              <Button
                variant="quiet"
                full
                className="py-2.5 text-xs"
                onClick={() => toast(t("toast.printing"))}
              >
                {t("animal.print")}
              </Button>
              <a
                href={`/a/${animal.tag}`}
                target="_blank"
                rel="noreferrer"
                className="flex-1 rounded-md bg-[rgba(58,44,5,.13)] px-2 py-2.5 text-center text-xs font-bold text-[#3A2C05] no-underline"
              >
                {t("animal.buyerView")}
              </a>
            </>
          }
        />

        <div className="no-scrollbar mb-3 flex gap-1.5 overflow-x-auto">
          {tabs.map((entry) => (
            <button
              key={entry.key}
              type="button"
              aria-pressed={tab === entry.key}
              onClick={() => setTab(entry.key)}
              className={`shrink-0 cursor-pointer rounded-sm px-3 py-2 text-[12.5px] whitespace-nowrap ${
                tab === entry.key
                  ? "bg-ink border-ink border font-bold text-white"
                  : "bg-card border-line text-soft border"
              }`}
            >
              {entry.label}
            </button>
          ))}
        </div>

        {tab === "growth" ? (
          <GrowthTab animal={animal} onAddWeight={() => setSheet("weight")} />
        ) : tab === "feed" ? (
          <FeedTab animal={animal} onAddFeed={() => setSheet("feed")} />
        ) : tab === "production" ? (
          <ProductionTab
            animal={animal}
            onAddProduction={() => setSheet("production")}
            onUpdateBreeding={() => setSheet("breeding")}
          />
        ) : tab === "health" ? (
          <HealthTab animal={animal} onAddHealth={() => setSheet("health")} />
        ) : (
          <ProfitTab animal={animal} onSetPrice={() => setSheet("price")} />
        )}
      </Screen>

      <FeedSheet
        open={sheet === "feed"}
        onClose={close}
        animalId={animal.id}
        animalName={animal.name}
      />
      <WeightSheet
        open={sheet === "weight"}
        onClose={close}
        animalId={animal.id}
        animalName={animal.name}
        lastKg={animal.latest_weight_kg}
        lastOn={animal.latest_weight_on}
      />
      <ProductionSheet
        open={sheet === "production"}
        onClose={close}
        animalId={animal.id}
        kind={isFlock ? "egg" : "milk"}
        averagePerDay={animal.production_per_day}
        unitPrice={isFlock ? DEFAULT_EGG_PRICE : DEFAULT_MILK_PRICE}
      />
      <BreedingSheet
        open={sheet === "breeding"}
        onClose={close}
        animalId={animal.id}
        species={animal.species as Species}
        currentState={animal.breeding?.state}
        matedOn={animal.breeding?.mated_on}
      />
      <HealthSheet open={sheet === "health"} onClose={close} animalId={animal.id} />
      <PriceSheet
        open={sheet === "price"}
        onClose={close}
        animalId={animal.id}
        animalName={animal.name}
        species={animal.species}
        currentPrice={animal.asking_price}
      />
      <ShareSheet
        open={sheet === "share"}
        onClose={close}
        tag={animal.tag}
        name={animal.name}
        breed={animal.breed}
        weightKg={animal.latest_weight_kg}
        askingPrice={animal.asking_price}
        publicUrl={animal.public_url ?? ""}
      />
    </>
  );
}
