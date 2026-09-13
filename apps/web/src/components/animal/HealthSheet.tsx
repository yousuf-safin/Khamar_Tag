"use client";

import { useState } from "react";

import { Cta } from "@/components/ui/Button";
import { Input, Label, Row, Select } from "@/components/ui/Field";
import { Sheet } from "@/components/ui/Sheet";
import { useToast } from "@/components/ui/Toast";
import { t } from "@/lib/i18n";
import { useAddHealth } from "@/lib/queries/entries";

/** `next_due_on` is the field the herd screen's alert list reads, so it is here. */
export function HealthSheet({
  open,
  onClose,
  animalId,
}: {
  open: boolean;
  onClose: () => void;
  animalId: string;
}) {
  const add = useAddHealth(animalId);
  const { toast } = useToast();

  const [kind, setKind] = useState("vaccine");
  const [title, setTitle] = useState("");
  const [cost, setCost] = useState("");
  const [nextDue, setNextDue] = useState("");

  function save() {
    if (!title.trim()) {
      toast("What was it?");
      return;
    }
    add.mutate(
      {
        kind,
        title: title.trim(),
        cost: cost || undefined,
        next_due_on: nextDue || undefined,
      },
      {
        onSuccess: () => {
          toast(t("toast.saved"));
          setTitle("");
          setCost("");
          setNextDue("");
          onClose();
        },
        onError: (error) => toast(error.message),
      },
    );
  }

  return (
    <Sheet open={open} onClose={onClose} title={t("sheet.healthTitle")}>
      <Label htmlFor="h-kind">{t("sheet.healthKind")}</Label>
      <Select id="h-kind" value={kind} onChange={(e) => setKind(e.target.value)}>
        <option value="vaccine">Vaccine</option>
        <option value="deworming">Deworming</option>
        <option value="treatment">Treatment</option>
        <option value="checkup">Checkup</option>
      </Select>

      <Label htmlFor="h-title">{t("sheet.healthWhat")}</Label>
      <Input
        id="h-title"
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        placeholder="FMD booster"
      />

      <Row>
        <div>
          <Label htmlFor="h-cost">{t("sheet.healthCost")}</Label>
          <Input
            id="h-cost"
            type="number"
            inputMode="numeric"
            min="0"
            value={cost}
            onChange={(e) => setCost(e.target.value)}
            placeholder="450"
          />
        </div>
        <div>
          <Label htmlFor="h-due">{t("sheet.nextDue")}</Label>
          <Input
            id="h-due"
            type="date"
            value={nextDue}
            onChange={(e) => setNextDue(e.target.value)}
          />
        </div>
      </Row>

      <Cta onClick={save} disabled={add.isPending}>
        {add.isPending ? t("common.loading") : t("common.save")}
      </Cta>
    </Sheet>
  );
}
