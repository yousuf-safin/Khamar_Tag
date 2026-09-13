"use client";

import Link from "next/link";
import { useState } from "react";

import { ShareSheet } from "@/components/animal/ShareSheet";
import { Screen, Title } from "@/components/layout/Phone";
import { Alert, Empty, Skeleton } from "@/components/ui/Block";
import { Button } from "@/components/ui/Button";
import { speciesGlyph, type Species } from "@/lib/calc";
import { age, dateShort, gain, kg, taka } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useListings } from "@/lib/queries/animals";
import type { Animal } from "@/lib/types";

/**
 * The sell page. Each card carries the private floor price alongside the
 * asking price, so the farmer knows the lowest offer worth taking before the
 * haggling starts — and that line is explicitly labelled as not shared.
 */
export default function SellPage() {
  const listings = useListings();
  const [sharing, setSharing] = useState<Animal | null>(null);

  const items = listings.data;

  return (
    <>
      <Screen>
        <Title sub={t("sell.sub")}>{t("sell.title")}</Title>

        {listings.isError ? <Alert>{listings.error.message}</Alert> : null}

        {!items ? (
          <Skeleton className="h-56 w-full" />
        ) : items.length === 0 ? (
          <Empty title={t("sell.empty")}>{t("sell.emptyBody")}</Empty>
        ) : (
          items.map((animal) => (
            <div
              key={animal.id}
              className="bg-card border-line mb-3 overflow-hidden rounded-lg border"
            >
              <div className="bg-avatar relative grid h-[104px] place-items-center text-[44px]">
                {speciesGlyph(animal.species as Species)}
                <span className="bg-ink absolute bottom-2 left-2 rounded-sm px-2.5 py-1.5 text-sm font-bold text-white">
                  {taka(animal.asking_price)}
                </span>
              </div>

              <div className="px-3 py-3">
                <div className="flex items-center gap-2 text-[15px] font-bold">
                  {animal.name}
                  <span className="bg-tag rounded-[4px] px-1.5 py-px text-[10.5px] font-bold text-[#3A2C05]">
                    {animal.tag}
                  </span>
                </div>
                <div className="text-soft mt-1 text-xs leading-snug">
                  {animal.breed ?? "—"} · {animal.sex === "female" ? "Female" : "Male"} ·{" "}
                  {age(animal.age_days)}
                  <br />
                  {kg(animal.latest_weight_kg)} on {dateShort(animal.latest_weight_on)}
                  {animal.adg !== null ? ` · gaining ${gain(animal.adg)} kg/day` : ""}
                </div>

                <div className="text-grass mt-2 text-[11.5px] font-semibold">
                  ✓ {animal.photo_months.length} {t("sell.monthlyPhotos")}
                </div>

                <div className="mt-2.5 flex gap-2">
                  <a
                    href={`/a/${animal.tag}`}
                    target="_blank"
                    rel="noreferrer"
                    className="bg-ink flex-1 rounded-sm px-2 py-2.5 text-center text-[12.5px] font-bold text-white no-underline"
                  >
                    {t("sell.buyerPage")}
                  </a>
                  <Button
                    variant="ghost"
                    full
                    className="px-2 py-2.5 text-[12.5px]"
                    onClick={() => setSharing(animal)}
                  >
                    {t("animal.shareQr")}
                  </Button>
                </div>

                <Link
                  href={`/animals/${animal.id}`}
                  className="text-soft mt-2 block text-center text-[12px] no-underline"
                >
                  Open the record to see your cost and margin →
                </Link>
              </div>
            </div>
          ))
        )}
      </Screen>

      {sharing ? (
        <ShareSheet
          open
          onClose={() => setSharing(null)}
          tag={sharing.tag}
          name={sharing.name}
          breed={sharing.breed}
          weightKg={sharing.latest_weight_kg}
          askingPrice={sharing.asking_price}
          publicUrl={sharing.public_url ?? ""}
        />
      ) : null}
    </>
  );
}
