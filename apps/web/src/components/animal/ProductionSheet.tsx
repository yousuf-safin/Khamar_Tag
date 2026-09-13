"use client";

import { useState } from "react";

import { Cta } from "@/components/ui/Button";
import { Input, Label } from "@/components/ui/Field";
import { Sheet } from "@/components/ui/Sheet";
import { useToast } from "@/components/ui/Toast";
import { taka } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useAddProduction } from "@/lib/queries/entries";

export function ProductionSheet({
  open,
  onClose,
  animalId,
  kind,
  averagePerDay,
  unitPrice,
}: {
  open: boolean;
  onClose: () => void;
  animalId: string;
  kind: "milk" | "egg";
  averagePerDay: string;
  unitPrice: number;
}) {
  const add = useAddProduction(animalId);
  const { toast } = useToast();
  const [value, setValue] = useState("");

  const average = Number(averagePerDay) || 0;
  const isEggs = kind === "egg";

  function save() {
    if (value === "") {
      toast("Enter a number");
      return;
    }
    const quantity = Number(value);
    if (!Number.isFinite(quantity) || quantity < 0) {
      toast("Enter a number");
      return;
    }
    add.mutate(
      { quantity: value },
      {
        onSuccess: () => {
          toast(t("toast.saved"));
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
      title={isEggs ? t("sheet.eggsTitle") : t("sheet.milkTitle")}
      hint={
        average > 0
          ? `Average this week is ${Math.round(average * 10) / 10} ${
              isEggs ? "eggs" : "litres"
            } a day, worth ${taka(average * unitPrice)}.`
          : undefined
      }
    >
      <Label htmlFor="pr-v">{isEggs ? t("sheet.numberOfEggs") : t("sheet.litres")}</Label>
      <Input
        id="pr-v"
        type="number"
        inputMode="decimal"
        min="0"
        step={isEggs ? "1" : "0.1"}
        value={value}
        onChange={(e) => setValue(e.target.value)}
        placeholder={average > 0 ? String(Math.round(average * 10) / 10) : undefined}
      />
      <Cta onClick={save} disabled={add.isPending}>
        {add.isPending ? t("common.loading") : t("common.save")}
      </Cta>
    </Sheet>
  );
}
