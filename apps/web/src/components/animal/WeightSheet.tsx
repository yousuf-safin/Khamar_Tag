"use client";

import { useState } from "react";

import { Cta } from "@/components/ui/Button";
import { Input, Label } from "@/components/ui/Field";
import { Sheet } from "@/components/ui/Sheet";
import { useToast } from "@/components/ui/Toast";
import { dateShort, kg } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useAddWeight } from "@/lib/queries/entries";

export function WeightSheet({
  open,
  onClose,
  animalId,
  animalName,
  lastKg,
  lastOn,
}: {
  open: boolean;
  onClose: () => void;
  animalId: string;
  animalName: string;
  lastKg?: string | null;
  lastOn?: string | null;
}) {
  const add = useAddWeight(animalId);
  const { toast } = useToast();
  const [value, setValue] = useState("");

  function save() {
    const weight = Number(value);
    if (!weight || weight <= 0) {
      toast("Enter a weight");
      return;
    }
    add.mutate(
      { weight_kg: value },
      {
        onSuccess: () => {
          toast(t("toast.weightSaved"));
          setValue("");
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
      title={`${t("sheet.weightTitle")} ${animalName}`}
      hint={lastKg ? `Last was ${kg(lastKg)} on ${dateShort(lastOn)}.` : undefined}
    >
      <Label htmlFor="w-kg">{t("sheet.weightKg")}</Label>
      <Input
        id="w-kg"
        type="number"
        inputMode="decimal"
        min="0"
        step="0.1"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        placeholder={lastKg ? String(Math.round(Number(lastKg) * 1.05 * 10) / 10) : undefined}
      />
      <Cta onClick={save} disabled={add.isPending}>
        {add.isPending ? t("common.loading") : t("sheet.saveWeight")}
      </Cta>
    </Sheet>
  );
}
