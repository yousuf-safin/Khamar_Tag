"use client";

import { Block } from "@/components/ui/Block";
import { LinkButton } from "@/components/ui/Button";
import { Log, LogRow } from "@/components/ui/Log";
import { Gain, GainRow } from "@/components/ui/StatTile";
import { dateShort, taka, today } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useHealth } from "@/lib/queries/entries";
import type { AnimalDetail } from "@/lib/types";

const DUE_SOON_DAYS = 10;

export function HealthTab({
  animal,
  onAddHealth,
}: {
  animal: AnimalDetail;
  onAddHealth: () => void;
}) {
  const health = useHealth(animal.id);
  const records = health.data ?? [];

  const thisYear = new Date().getFullYear();
  const spentThisYear = records
    .filter((r) => new Date(r.occurred_on).getFullYear() === thisYear)
    .reduce((sum, r) => sum + Number(r.cost ?? 0), 0);
  const vaccines = records.filter((r) => r.kind === "vaccine").length;

  return (
    <Block
      title={t("animal.vaccines")}
      action={<LinkButton onClick={onAddHealth}>{t("animal.addRecord")}</LinkButton>}
    >
      <Log>
        {records.map((record) => {
          const due = record.next_due_on;
          const daysAway = due
            ? Math.round(
                (new Date(due).getTime() - new Date(today()).getTime()) / 86_400_000,
              )
            : null;
          const soon = daysAway !== null && daysAway <= DUE_SOON_DAYS;
          return (
            <LogRow
              key={record.id}
              when={dateShort(record.occurred_on)}
              title={`${record.kind}: ${record.title}`}
              note={
                due ? (
                  <span className={soon ? "text-alert font-bold" : undefined}>
                    {daysAway !== null && daysAway < 0 ? "Was due " : "Next due "}
                    {dateShort(due)}
                  </span>
                ) : (
                  record.notes ?? undefined
                )
              }
              amount={record.cost ? `−${taka(record.cost)}` : undefined}
              tone="out"
            />
          );
        })}
      </Log>

      <GainRow>
        <Gain value={taka(spentThisYear)} label={t("animal.medicineYear")} />
        <Gain value={vaccines} label={t("animal.vaccinesGiven")} />
      </GainRow>
    </Block>
  );
}
