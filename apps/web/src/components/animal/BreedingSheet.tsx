"use client";

import { useState } from "react";

import { Cta } from "@/components/ui/Button";
import { Input, Label } from "@/components/ui/Field";
import { Segment } from "@/components/ui/Segment";
import { Sheet } from "@/components/ui/Sheet";
import { useToast } from "@/components/ui/Toast";
import { expectedDelivery, GESTATION_DAYS, type Species } from "@/lib/calc";
import { dateShort } from "@/lib/format";
import { bn, t } from "@/lib/i18n";
import { useSetBreeding } from "@/lib/queries/entries";

type State = "dry" | "pregnant" | "lactating";

/**
 * The delivery date is never typed — it is worked out from the mating date, and
 * shown here as soon as one is picked so the farmer can check it against what
 * they expected.
 */
export function BreedingSheet({
  open,
  onClose,
  animalId,
  species,
  currentState,
  matedOn,
}: {
  open: boolean;
  onClose: () => void;
  animalId: string;
  species: Species;
  currentState: string | null | undefined;
  matedOn: string | null | undefined;
}) {
  const save = useSetBreeding(animalId);
  const { toast } = useToast();

  const isFlock = species === "hen";
  const [state, setState] = useState<State>(
    currentState === "pregnant" || currentState === "lactating" ? currentState : "dry",
  );
  const [mated, setMated] = useState(matedOn ?? "");

  const due = expectedDelivery(species, mated || null);
  const gestation = GESTATION_DAYS[species];

  function submit() {
    save.mutate(
      { state, mated_on: mated || null },
      {
        onSuccess: () => {
          toast(t("toast.statusUpdated"));
          onClose();
        },
        onError: (error) => toast(error.message),
      },
    );
  }

  return (
    <Sheet
      open={open}
      onClose={onClose}
      title={t("sheet.breedingTitle")}
      hint={
        gestation
          ? `Delivery date is calculated automatically — ${gestation} days for ${
              species === "cow" ? "cattle" : "goats"
            }.`
          : "A laying flock is measured by eggs per bird, not by a delivery date."
      }
    >
      <Label>{t("sheet.statusNow")}</Label>
      <Segment
        label={t("sheet.statusNow")}
        value={state}
        onChange={setState}
        options={[
          { value: "dry", label: t("sheet.notPregnant") },
          { value: "pregnant", label: t("sheet.pregnant") },
          { value: "lactating", label: isFlock ? t("sheet.laying") : t("sheet.inMilk") },
        ]}
      />

      {!isFlock ? (
        <>
          <Label htmlFor="rp-date">
            {t("sheet.matingDate")} <span className="bn font-normal">({bn("sheet.matingDate")})</span>
          </Label>
          <Input
            id="rp-date"
            type="date"
            value={mated}
            onChange={(e) => setMated(e.target.value)}
          />
          <p className="text-soft mt-2 text-[12.5px]">
            {due ? `${t("sheet.expectedDelivery")} ${dateShort(due)}` : t("sheet.pickDate")}
          </p>
        </>
      ) : null}

      <Cta onClick={submit} disabled={save.isPending}>
        {save.isPending ? t("common.loading") : t("sheet.saveStatus")}
      </Cta>
    </Sheet>
  );
}
