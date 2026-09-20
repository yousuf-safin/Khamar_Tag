"use client";

import Link from "next/link";
import { useState } from "react";

import { OfficeCard, OfficePage } from "@/components/layout/Office";
import { Alert, Skeleton } from "@/components/ui/Block";
import { Button, Cta } from "@/components/ui/Button";
import { Input, Label } from "@/components/ui/Field";
import { useToast } from "@/components/ui/Toast";
import { ApiError } from "@/lib/api-client";
import { t } from "@/lib/i18n";
import { useMe } from "@/lib/queries/auth";
import { useFarmSettings, useUpdateFarmSettings } from "@/lib/queries/farmSettings";

export default function FarmSettingsPage() {
  const me = useMe();
  const farmId = me.data?.farm?.id;
  return farmId ? <FarmSettingsForm farmId={farmId} /> : <FarmSettingsSkeleton />;
}

function FarmSettingsSkeleton() {
  return (
    <OfficePage title={t("farmSettings.title")}>
      <Skeleton className="h-64 w-full" />
    </OfficePage>
  );
}

function FarmSettingsForm({ farmId }: { farmId: string }) {
  const settings = useFarmSettings(farmId);
  const update = useUpdateFarmSettings(farmId);
  const { toast } = useToast();

  const [form, setForm] = useState({ name: "", district: "", upazila: "", tag_prefix: "" });
  const [loaded, setLoaded] = useState(false);
  if (settings.data && !loaded) {
    setForm({
      name: settings.data.name,
      district: settings.data.district ?? "",
      upazila: settings.data.upazila ?? "",
      tag_prefix: settings.data.tag_prefix,
    });
    setLoaded(true);
  }

  function set(key: keyof typeof form) {
    return (e: React.ChangeEvent<HTMLInputElement>) =>
      setForm((prev) => ({ ...prev, [key]: e.target.value }));
  }

  function submit(event: React.FormEvent) {
    event.preventDefault();
    update.mutate(
      {
        name: form.name.trim(),
        district: form.district.trim() || null,
        upazila: form.upazila.trim() || null,
        tag_prefix: form.tag_prefix.trim(),
      },
      {
        onSuccess: () => toast(t("farmSettings.saved")),
        onError: (err) => toast(err instanceof ApiError ? err.detail : "Could not save"),
      },
    );
  }

  if (!settings.data) return <FarmSettingsSkeleton />;
  const s = settings.data;

  return (
    <OfficePage title={t("farmSettings.title")} sub={t("farmSettings.sub")}>
      <OfficeCard>
        <form onSubmit={submit}>
          <Label htmlFor="f-name">{t("farmSettings.name")}</Label>
          <Input id="f-name" value={form.name} onChange={set("name")} required />

          <Label htmlFor="f-district">{t("farmSettings.district")}</Label>
          <Input id="f-district" value={form.district} onChange={set("district")} />

          <Label htmlFor="f-upazila">{t("farmSettings.upazila")}</Label>
          <Input id="f-upazila" value={form.upazila} onChange={set("upazila")} />

          <Label htmlFor="f-tag">{t("farmSettings.tagPrefix")}</Label>
          <Input
            id="f-tag"
            value={form.tag_prefix}
            onChange={(e) =>
              setForm((prev) => ({ ...prev, tag_prefix: e.target.value.toUpperCase() }))
            }
            maxLength={10}
            required
          />
          <p className="text-soft mt-1 text-[11.5px] leading-snug">
            {t("farmSettings.tagPrefixHint").replace("{prefix}", form.tag_prefix || s.tag_prefix)}
          </p>

          <Cta type="submit" disabled={update.isPending}>
            {update.isPending ? t("common.loading") : t("common.save")}
          </Cta>
        </form>
      </OfficeCard>

      <OfficeCard title={t("farmSettings.plan")}>
        <div className="flex flex-col gap-2 text-[13px]">
          <div className="flex items-center justify-between">
            <span className="text-soft">{t("farmSettings.plan")}</span>
            <span className="font-bold">{s.plan_name}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-soft">
              {t("farmSettings.seatsUsed")
                .replace("{used}", String(s.member_count))
                .replace("{max}", String(s.max_members))}
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-soft">
              {t("farmSettings.animalsUsed")
                .replace("{used}", String(s.animal_count))
                .replace(
                  "{max}",
                  s.max_animals === null ? t("farmSettings.unlimited") : String(s.max_animals),
                )}
            </span>
          </div>
        </div>
        <Link href="/farm/team" className="mt-3 block">
          <Button variant="ghost" full>
            {t("farmSettings.manageTeam")}
          </Button>
        </Link>
      </OfficeCard>

      {update.isError ? (
        <Alert>{update.error instanceof ApiError ? update.error.detail : "Could not save"}</Alert>
      ) : null}
    </OfficePage>
  );
}
