"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { Screen, Title } from "@/components/layout/Phone";
import { Alert } from "@/components/ui/Block";
import { Cta } from "@/components/ui/Button";
import { Input, Label, Row, Select } from "@/components/ui/Field";
import { Segment } from "@/components/ui/Segment";
import { useToast } from "@/components/ui/Toast";
import type { Species } from "@/lib/calc";
import { bn, t } from "@/lib/i18n";
import { useCreateAnimal } from "@/lib/queries/animals";

/**
 * Four fields are required and the rest can wait. The tag and its QR are
 * generated on save, which is the moment the animal becomes a record.
 */
export default function AddAnimalPage() {
  const router = useRouter();
  const create = useCreateAnimal();
  const { toast } = useToast();

  const [species, setSpecies] = useState<Species>("cow");
  const [form, setForm] = useState({
    name: "",
    sex: "female",
    weight_kg: "",
    breed: "",
    date_of_birth: "",
    head_count: "",
    purchase_price: "",
  });

  function set(key: keyof typeof form) {
    return (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
      setForm((prev) => ({ ...prev, [key]: e.target.value }));
  }

  const isFlock = species === "hen";

  function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!form.name.trim()) {
      toast("Give it a name");
      return;
    }
    create.mutate(
      {
        name: form.name.trim(),
        species,
        sex: form.sex as "male" | "female",
        breed: form.breed.trim() || null,
        date_of_birth: form.date_of_birth || null,
        head_count: isFlock ? Number(form.head_count) || 1 : 1,
        weight_kg: form.weight_kg || null,
        purchase_price: form.purchase_price || null,
        purchase_date: form.purchase_price ? new Date().toISOString().slice(0, 10) : null,
      },
      {
        onSuccess: (animal) => {
          toast(`${animal.tag} created with QR`);
          router.replace(`/animals/${animal.id}`);
        },
        onError: (error) => toast(error.message),
      },
    );
  }

  return (
    <Screen>
      <form onSubmit={submit}>
        <Title sub={t("add.sub")}>{t("add.title")}</Title>

        {create.isError ? <Alert>{create.error.message}</Alert> : null}

        <button
          type="button"
          onClick={() => toast(t("toast.cameraSoon"))}
          className="border-line bg-card text-soft w-full cursor-pointer rounded-md border border-dashed p-4 text-center text-[13px]"
        >
          <b className="mb-1 block text-[26px] font-normal">+</b>
          {t("add.photo")}
        </button>

        <Label htmlFor="n-name">
          {t("add.name")} <span className="bn font-normal">({bn("add.name")})</span>
        </Label>
        <Input id="n-name" required value={form.name} onChange={set("name")} placeholder="Lalu" />

        <Label>{t("add.type")}</Label>
        <Segment
          label={t("add.type")}
          value={species}
          onChange={setSpecies}
          options={[
            { value: "cow", label: "🐄 Cattle" },
            { value: "goat", label: "🐐 Goat" },
            { value: "hen", label: "🐔 Poultry" },
          ]}
        />

        <Row>
          <div>
            <Label htmlFor="n-sex">{t("add.sex")}</Label>
            <Select id="n-sex" value={form.sex} onChange={set("sex")}>
              <option value="female">{t("add.female")}</option>
              <option value="male">{t("add.male")}</option>
            </Select>
          </div>
          <div>
            <Label htmlFor="n-kg">{t("add.weightNow")}</Label>
            <Input
              id="n-kg"
              type="number"
              inputMode="decimal"
              min="0"
              step="0.1"
              value={form.weight_kg}
              onChange={set("weight_kg")}
              placeholder="42"
            />
          </div>
        </Row>

        <Row>
          <div>
            <Label htmlFor="n-breed">{t("add.breed")}</Label>
            <Input id="n-breed" value={form.breed} onChange={set("breed")} placeholder="Sahiwal" />
          </div>
          <div>
            <Label htmlFor="n-dob">{t("add.bornOn")}</Label>
            <Input
              id="n-dob"
              type="date"
              value={form.date_of_birth}
              onChange={set("date_of_birth")}
            />
          </div>
        </Row>

        {isFlock ? (
          <>
            <Label htmlFor="n-head">{t("add.headCount")}</Label>
            <Input
              id="n-head"
              type="number"
              inputMode="numeric"
              min="1"
              value={form.head_count}
              onChange={set("head_count")}
              placeholder="60"
            />
          </>
        ) : null}

        <Label htmlFor="n-buy">
          {t("add.buyPrice")} <span className="bn font-normal">({bn("add.buyPrice")})</span>
        </Label>
        <Input
          id="n-buy"
          type="number"
          inputMode="numeric"
          min="0"
          value={form.purchase_price}
          onChange={set("purchase_price")}
          placeholder="৳ 85000"
        />

        <Cta type="submit" disabled={create.isPending}>
          {create.isPending ? t("common.loading") : t("add.save")}
        </Cta>
      </form>
    </Screen>
  );
}
