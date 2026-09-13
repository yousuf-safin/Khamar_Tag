import type { Metadata } from "next";

import { Phone, Screen } from "@/components/layout/Phone";
import { ChartLegend, WeightChart } from "@/components/charts/WeightChart";
import { Block, Empty } from "@/components/ui/Block";
import { Gain, GainRow } from "@/components/ui/StatTile";
import { Log, LogRow } from "@/components/ui/Log";
import { API_URL, apiPublic } from "@/lib/api-client";
import { offspringWord, speciesGlyph, type Species } from "@/lib/calc";
import { age, dateShort, eggs, kg, litres, taka } from "@/lib/format";
import { t } from "@/lib/i18n";
import type { PublicAnimal } from "@/lib/types";

/**
 * The buyer page. No auth, no account, no app — someone scans the ear tag at a
 * haat and this is what opens.
 *
 * Server-rendered so it is one HTML response on a phone that may be on 2G, and
 * so it works with JavaScript disabled. Every number here comes from
 * `/public/animals/{tag}`, whose schema has no field for any of the farmer's
 * costs; there is nothing on this page to leak.
 */

export const revalidate = 60;

type Props = { params: Promise<{ tag: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { tag } = await params;
  const animal = await apiPublic<PublicAnimal>(`/public/animals/${tag}`);
  if (!animal) return { title: `${tag} — Khamar Tag` };
  return {
    title: `${animal.name} (${animal.tag}) — Khamar Tag`,
    description: `${animal.breed ?? animal.species}, ${age(animal.age_days)}, ${kg(
      animal.latest_weight_kg,
    )}. Weight history, vaccines and photos, recorded month by month.`,
  };
}

export default async function BuyerPage({ params }: Props) {
  const { tag } = await params;
  const animal = await apiPublic<PublicAnimal>(`/public/animals/${tag}`);

  if (!animal) {
    return (
      <Phone>
        <Screen>
          <Empty title={t("buyer.notFound")}>{t("buyer.notFoundBody")}</Empty>
        </Screen>
      </Phone>
    );
  }

  const isFlock = animal.species === "hen";

  return (
    <Phone>
      <Screen>
        <div className="bg-tag relative mt-4 mb-3.5 rounded-xl p-4">
          <span
            aria-hidden
            className="absolute top-[11px] left-1/2 h-2 w-[42px] -translate-x-1/2 rounded-[20px] bg-black/15"
          />
          <div className="mt-4 flex items-center gap-3.5">
            <div className="size-24 shrink-0 rounded-lg bg-white p-1.5">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={`${API_URL}/public/animals/${animal.tag}/qr.png`}
                alt={`QR code for ${animal.tag}`}
                width={96}
                height={96}
                className="block size-full"
              />
            </div>
            <div className="min-w-0">
              <div className="text-2xl leading-none font-bold text-[#3A2C05]">{animal.tag}</div>
              <div className="mt-1.5 text-[13.5px] font-semibold text-[#5B4708]">
                {animal.name} · {speciesGlyph(animal.species as Species)} {animal.breed ?? "—"}
              </div>
              <div className="mt-1.5 text-[11.5px] leading-relaxed text-[#6B550C]">
                {animal.sex === "female" ? "Female" : "Male"} · {age(animal.age_days)} ·{" "}
                {kg(animal.latest_weight_kg)}
                {animal.for_sale && animal.asking_price ? (
                  <>
                    <br />
                    {t("buyer.asking")} {taka(animal.asking_price)}
                  </>
                ) : null}
              </div>
            </div>
          </div>
        </div>

        <Block title={t("buyer.weightHistory")}>
          {animal.weight_history.length >= 2 ? (
            <>
              <WeightChart points={animal.weight_history} species={animal.species as Species} />
              <ChartLegend />
            </>
          ) : (
            <Empty title="Only one weigh-in so far" />
          )}
          <GainRow>
            <Gain
              value={kg(animal.latest_weight_kg)}
              label={`weighed ${dateShort(animal.latest_weight_on)}`}
            />
            <Gain value={animal.weigh_in_count} label={t("buyer.weighIns")} />
            <Gain value={age(animal.age_days)} label={t("buyer.age")} />
          </GainRow>
        </Block>

        {animal.production_per_day || animal.offspring_count ? (
          <Block title={t("buyer.production")}>
            <GainRow>
              {animal.production_per_day ? (
                <Gain
                  value={
                    isFlock
                      ? `${eggs(animal.production_per_day)} eggs`
                      : litres(animal.production_per_day)
                  }
                  label={t("buyer.perDayLastWeek")}
                />
              ) : null}
              {animal.offspring_count ? (
                <Gain
                  value={animal.offspring_count}
                  label={`${offspringWord(animal.species as Species)} ${t("buyer.bornHere")}`}
                />
              ) : null}
              {animal.expected_delivery_on ? (
                <Gain
                  value={dateShort(animal.expected_delivery_on)}
                  label={t("buyer.expectedDelivery")}
                />
              ) : null}
            </GainRow>
          </Block>
        ) : null}

        {animal.photo_months.length > 0 ? (
          <Block title={t("buyer.photosByMonth")}>
            <div className="grid grid-cols-4 gap-[7px]">
              {animal.photo_months.map((month) => (
                <div
                  key={month}
                  className="bg-avatar border-line relative grid aspect-square place-items-center overflow-hidden rounded-sm border text-[21px]"
                >
                  {speciesGlyph(animal.species as Species)}
                  <span className="absolute inset-x-0 bottom-0 bg-[rgba(20,38,28,.62)] py-0.5 text-center text-[9px] font-semibold text-white">
                    {month.slice(5)}
                  </span>
                </div>
              ))}
            </div>
          </Block>
        ) : null}

        {animal.vaccinations.length > 0 ? (
          <Block title={t("animal.vaccines")}>
            <Log>
              {animal.vaccinations.map((record, i) => (
                <LogRow
                  key={`${record.occurred_on}-${i}`}
                  when={dateShort(record.occurred_on)}
                  title={`${record.kind}: ${record.title}`}
                />
              ))}
            </Log>
          </Block>
        ) : null}

        <Block title={t("buyer.seller")}>
          <div className="text-soft text-[13px] leading-relaxed">
            {animal.seller.name}
            {animal.seller.district ? ` · ${animal.seller.district}` : ""}
            <br />
            {animal.seller.animals_on_record} {t("buyer.onRecord")}{" "}
            {dateShort(animal.seller.keeping_records_since)}
          </div>
          <p className="text-soft mt-2.5 text-[12px] leading-snug">{t("buyer.noCosts")}</p>
        </Block>
      </Screen>
    </Phone>
  );
}
