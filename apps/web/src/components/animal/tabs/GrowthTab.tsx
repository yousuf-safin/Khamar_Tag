"use client";

import { useQuery } from "@tanstack/react-query";

import { ChartLegend, WeightChart } from "@/components/charts/WeightChart";
import { Alert, Block, Empty } from "@/components/ui/Block";
import { LinkButton } from "@/components/ui/Button";
import { Gain, GainRow } from "@/components/ui/StatTile";
import { useToast } from "@/components/ui/Toast";
import { api } from "@/lib/api-client";
import { speciesGlyph, type Species } from "@/lib/calc";
import { dateShort, gain, kg } from "@/lib/format";
import { t } from "@/lib/i18n";
import { keys } from "@/lib/queries/keys";
import type { AnimalDetail, WeightEntry } from "@/lib/types";

export function GrowthTab({
  animal,
  onAddWeight,
}: {
  animal: AnimalDetail;
  onAddWeight: () => void;
}) {
  const { toast } = useToast();
  const weights = useQuery({
    queryKey: keys.weights(animal.id),
    queryFn: () => api<WeightEntry[]>(`/animals/${animal.id}/weights`),
  });

  const points = weights.data ?? [];
  const g = animal.growth;

  return (
    <>
      <Block
        title={t("animal.weight")}
        action={<LinkButton onClick={onAddWeight}>{t("animal.addWeight")}</LinkButton>}
      >
        {points.length >= 2 ? (
          <>
            <WeightChart points={points} species={animal.species as Species} />
            <ChartLegend />
          </>
        ) : (
          <Empty title="Not enough weigh-ins yet">
            Two weights and the line starts. One a month is enough.
          </Empty>
        )}

        <GainRow>
          <Gain value={kg(g.latest_kg)} label={`on ${dateShort(g.latest_on)}`} />
          <Gain
            value={g.adg === null ? "—" : `${gain(g.adg)} kg`}
            label={t("animal.perDay")}
            tone={g.below_normal ? "alert" : "grass"}
          />
          <Gain
            value={`+${kg(g.total_gain_kg, "kg")}`}
            label={`${t("animal.since")} ${dateShort(g.first_on)}`}
          />
        </GainRow>

        {g.below_normal ? (
          <div className="mt-3">
            <Alert icon="↓">{t("animal.belowNormal")}</Alert>
          </div>
        ) : null}
      </Block>

      <Block
        title={t("animal.photoMonth")}
        action={
          <LinkButton onClick={() => toast(t("toast.cameraSoon"))}>
            {t("animal.addPhoto")}
          </LinkButton>
        }
      >
        <div className="grid grid-cols-4 gap-[7px]">
          {animal.photo_months.slice(-7).map((month) => (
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
          <button
            type="button"
            onClick={() => toast(t("toast.cameraSoon"))}
            className="border-line grid aspect-square cursor-pointer place-items-center rounded-sm border border-dashed bg-transparent text-[17px] text-[#9DAA9F]"
            aria-label={t("animal.addPhoto")}
          >
            ＋
          </button>
        </div>
      </Block>
    </>
  );
}
