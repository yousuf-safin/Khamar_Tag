"use client";

import Link from "next/link";
import { useState } from "react";

import { Alert } from "@/components/ui/Block";
import { Cta } from "@/components/ui/Button";
import { Input, Label, Row } from "@/components/ui/Field";
import { Title } from "@/components/layout/Phone";
import { bn, t } from "@/lib/i18n";
import { useRegister } from "@/lib/queries/auth";

export default function RegisterPage() {
  const register = useRegister();
  const [form, setForm] = useState({
    phone: "",
    password: "",
    name: "",
    farm_name: "",
    district: "",
    upazila: "",
  });

  function set(key: keyof typeof form) {
    return (e: React.ChangeEvent<HTMLInputElement>) =>
      setForm((prev) => ({ ...prev, [key]: e.target.value }));
  }

  function submit(event: React.FormEvent) {
    event.preventDefault();
    register.mutate({
      phone: form.phone,
      password: form.password,
      name: form.name,
      farm_name: form.farm_name || undefined,
      district: form.district || undefined,
      upazila: form.upazila || undefined,
    });
  }

  return (
    <form onSubmit={submit}>
      <Title sub={t("auth.registerSub")}>{t("auth.register")}</Title>

      {register.isError ? <Alert>{register.error.message}</Alert> : null}

      <Label htmlFor="name">
        {t("auth.name")} <span className="bn font-normal">({bn("auth.name")})</span>
      </Label>
      <Input id="name" required value={form.name} onChange={set("name")} placeholder="Rahima Khatun" />

      <Label htmlFor="phone">
        {t("auth.phone")} <span className="bn font-normal">({bn("auth.phone")})</span>
      </Label>
      <Input
        id="phone"
        type="tel"
        inputMode="numeric"
        autoComplete="username"
        required
        value={form.phone}
        onChange={set("phone")}
        placeholder="01712345678"
      />

      <Label htmlFor="password">{t("auth.password")}</Label>
      <Input
        id="password"
        type="password"
        autoComplete="new-password"
        minLength={6}
        required
        value={form.password}
        onChange={set("password")}
      />

      <Label htmlFor="farm">{t("auth.farmName")}</Label>
      <Input id="farm" value={form.farm_name} onChange={set("farm_name")} placeholder="Trishal Khamar" />

      <Row>
        <div>
          <Label htmlFor="district">{t("auth.district")}</Label>
          <Input id="district" value={form.district} onChange={set("district")} placeholder="Mymensingh" />
        </div>
        <div>
          <Label htmlFor="upazila">{t("auth.upazila")}</Label>
          <Input id="upazila" value={form.upazila} onChange={set("upazila")} placeholder="Trishal" />
        </div>
      </Row>

      <Cta type="submit" disabled={register.isPending}>
        {register.isPending ? t("common.loading") : t("auth.register")}
      </Cta>

      <p className="text-soft mt-4 text-center text-[13px]">
        {t("auth.haveAccount")}{" "}
        <Link href="/login" className="text-grass font-bold no-underline">
          {t("auth.signIn")}
        </Link>
      </p>
    </form>
  );
}
