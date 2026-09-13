"use client";

import { useState } from "react";

import { Cta } from "@/components/ui/Button";
import { Label, Readout, Row } from "@/components/ui/Field";
import { Sheet } from "@/components/ui/Sheet";
import { useToast } from "@/components/ui/Toast";
import { feedCost } from "@/lib/calc";
import { taka } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useAddFeed, useFeedItems } from "@/lib/queries/entries";

/**
 * Feed is logged every day, so this sheet is the most-used screen in the app.
 * Everything is one tap: pick the feed, the quantity is pre-filled, the cost
 * updates as you type.
 */
export function FeedSheet({
  open,
  onClose,
  animalId,
  animalName,
}: {
  open: boolean;
  onClose: () => void;
  animalId: string;
  animalName: string;
}) {
  const { data: items } = useFeedItems();
  const add = useAddFeed(animalId);
  const { toast } = useToast();

  const [selected, setSelected] = useState<string | null>(null);
  const [quantity, setQuantity] = useState("3");

  const item = items?.find((i) => i.id === selected) ?? items?.[0];
  const cost = item ? feedCost(Number(quantity) || 0, Number(item.price_per_kg)) : 0;

  function save() {
    if (!item) return;
    const kg = Number(quantity);
    if (!kg || kg <= 0) {
      toast("Enter a quantity");
      return;
    }
    add.mutate(
      { feed_item_id: item.id, quantity_kg: quantity },
      {
        onSuccess: () => {
          toast(t("toast.feedSaved"));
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
      title={`${t("sheet.feedTitle")} ${animalName}`}
      hint={t("sheet.feedHint")}
    >
      <div className="mt-1 grid grid-cols-3 gap-[7px]">
        {(items ?? []).map((option) => {
          const active = option.id === item?.id;
          return (
            <button
              key={option.id}
              type="button"
              onClick={() => setSelected(option.id)}
              aria-pressed={active}
              className={`text-ink cursor-pointer rounded-md border px-1.5 py-2.5 text-left text-[11.5px] leading-tight ${
                active ? "border-ink bg-white" : "border-line bg-paper"
              }`}
            >
              <b className="block text-[13px]">{option.name_en}</b>
              {option.name_bn ? <span className="bn text-[11px]">{option.name_bn}</span> : null}
              <small className="text-soft block text-[10px]">
                {taka(option.price_per_kg)}/kg
              </small>
            </button>
          );
        })}
      </div>

      <Row>
        <div>
          <Label htmlFor="fd-kg">{t("sheet.quantity")}</Label>
          <input
            id="fd-kg"
            type="number"
            inputMode="decimal"
            min="0"
            step="0.1"
            value={quantity}
            onChange={(e) => setQuantity(e.target.value)}
            className="border-line bg-card text-ink w-full rounded-md border px-3 py-[11px] text-sm"
          />
        </div>
        <div>
          <Label>{t("sheet.cost")}</Label>
          <Readout>{taka(cost)}</Readout>
        </div>
      </Row>

      <Cta onClick={save} disabled={add.isPending}>
        {add.isPending ? t("common.loading") : t("sheet.saveFeed")}
      </Cta>
    </Sheet>
  );
}
