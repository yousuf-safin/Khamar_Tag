"use client";

import Link from "next/link";
import { useState } from "react";

import { Cta } from "@/components/ui/Button";
import { Alert } from "@/components/ui/Block";
import { Input, Label } from "@/components/ui/Field";
import { Title } from "@/components/layout/Phone";
import { bn, t } from "@/lib/i18n";
import { useLogin } from "@/lib/queries/auth";

export default function LoginPage() {
  const login = useLogin();
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");

  function submit(event: React.FormEvent) {
    event.preventDefault();
    login.mutate({ phone, password });
  }

  return (
    <form onSubmit={submit}>
      <div className="pt-8">
        <div className="text-2xl font-bold tracking-tight">Khamar Tag</div>
        <p className="bn text-soft mt-1 text-sm">{bn("app.tagline_bn")}</p>
      </div>

      <Title sub={t("auth.signInSub")}>{t("auth.signIn")}</Title>

      {login.isError ? <Alert>{login.error.message}</Alert> : null}

      <Label htmlFor="phone">
        {t("auth.phone")} <span className="bn font-normal">({bn("auth.phone")})</span>
      </Label>
      <Input
        id="phone"
        name="phone"
        type="tel"
        inputMode="numeric"
        autoComplete="username"
        required
        value={phone}
        onChange={(e) => setPhone(e.target.value)}
        placeholder="01712345678"
      />

      <Label htmlFor="password">
        {t("auth.password")} <span className="bn font-normal">({bn("auth.password")})</span>
      </Label>
      <Input
        id="password"
        name="password"
        type="password"
        autoComplete="current-password"
        required
        value={password}
        onChange={(e) => setPassword(e.target.value)}
      />

      <Cta type="submit" disabled={login.isPending}>
        {login.isPending ? t("common.loading") : t("auth.signIn")}
      </Cta>

      <p className="text-soft mt-4 text-center text-[13px]">
        {t("auth.noAccount")}{" "}
        <Link href="/register" className="text-grass font-bold no-underline">
          {t("auth.register")}
        </Link>
      </p>
    </form>
  );
}
