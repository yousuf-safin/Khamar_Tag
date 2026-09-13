"use client";

import { useState } from "react";

import { Cta } from "@/components/ui/Button";
import { Input, Label } from "@/components/ui/Field";
import { Sheet } from "@/components/ui/Sheet";
import { useToast } from "@/components/ui/Toast";
import { bn, t } from "@/lib/i18n";
import { useListForSale } from "@/lib/queries/animals";

export function PriceSheet({
  open,
  onClose,
  animalId,
  animalName,
  species,
  currentPrice,
}: {
  open: boolean;
  onClose: () => void;
  animalId: string;
  animalName: string;
  species: string;
  currentPrice?: string | null;
}) {
  const list = useListForSale(animalId);
  const { toast } = useToast();
  const [price, setPrice] = useState(currentPrice ?? "");

  function save() {
    const value = Number(price);
    if (!value || value <= 0) {
      toast("Enter a price");
      return;
    }
    list.mutate(price, {
      onSuccess: () => {
        toast(t("toast.listed"));
        onClose();
      },
      onError: (error) => toast(error.message),
    });
  }

  return (
    <Sheet
      open={open}
      onClose={onClose}
      title={currentPrice ? t("animal.changePrice") : `${t("animal.listForSale")} — ${animalName}`}
      hint={t("sheet.priceHint")}
    >
      <Label htmlFor="p-v">
        {t("sheet.priceTitle")} <span className="bn font-normal">({bn("sheet.priceTitle")})</span>
      </Label>
      <Input
        id="p-v"
        type="number"
        inputMode="numeric"
        min="0"
        value={price}
        onChange={(e) => setPrice(e.target.value)}
        placeholder={species === "cow" ? "150000" : "18000"}
      />
      <Cta onClick={save} disabled={list.isPending}>
        {currentPrice ? t("sheet.updatePrice") : t("sheet.putOnSell")}
      </Cta>
    </Sheet>
  );
}
