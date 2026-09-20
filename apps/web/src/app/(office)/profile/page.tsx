"use client";

import { useRef, useState } from "react";

import { OfficeCard, OfficePage } from "@/components/layout/Office";
import { Alert, Skeleton } from "@/components/ui/Block";
import { Button, Cta } from "@/components/ui/Button";
import { Input, Label } from "@/components/ui/Field";
import { Segment } from "@/components/ui/Segment";
import { useToast } from "@/components/ui/Toast";
import { ApiError } from "@/lib/api-client";
import { bn, t } from "@/lib/i18n";
import {
  useChangePassword,
  useMyFarms,
  useProfile,
  useSwitchFarm,
  useUpdateProfile,
  useUploadProfilePhoto,
} from "@/lib/queries/me";

export default function ProfilePage() {
  const profile = useProfile();
  const farms = useMyFarms();
  const updateProfile = useUpdateProfile();
  const uploadPhoto = useUploadProfilePhoto();
  const changePassword = useChangePassword();
  const switchFarm = useSwitchFarm();
  const { toast } = useToast();
  const fileInput = useRef<HTMLInputElement>(null);

  const [form, setForm] = useState({
    name: "",
    display_name: "",
    district: "",
    upazila: "",
    language: "bn" as "bn" | "en",
  });
  const [loaded, setLoaded] = useState(false);
  if (profile.data && !loaded) {
    setForm({
      name: profile.data.name,
      display_name: profile.data.display_name ?? "",
      district: profile.data.district ?? "",
      upazila: profile.data.upazila ?? "",
      language: profile.data.language,
    });
    setLoaded(true);
  }

  const [passwordForm, setPasswordForm] = useState({ current: "", next: "" });

  function set(key: keyof typeof form) {
    return (e: React.ChangeEvent<HTMLInputElement>) =>
      setForm((prev) => ({ ...prev, [key]: e.target.value }));
  }

  function saveProfile(event: React.FormEvent) {
    event.preventDefault();
    updateProfile.mutate(
      {
        name: form.name.trim(),
        display_name: form.display_name.trim() || null,
        district: form.district.trim() || null,
        upazila: form.upazila.trim() || null,
        language: form.language,
      },
      { onSuccess: () => toast(t("profile.saved")) },
    );
  }

  function pickPhoto() {
    fileInput.current?.click();
  }

  function onPhotoChosen(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    uploadPhoto.mutate(file, {
      onError: (err) => toast(err instanceof ApiError ? err.detail : "Could not upload photo"),
    });
  }

  function savePassword(event: React.FormEvent) {
    event.preventDefault();
    changePassword.mutate(
      { current_password: passwordForm.current, new_password: passwordForm.next },
      {
        onSuccess: () => {
          toast(t("profile.passwordChanged"));
          setPasswordForm({ current: "", next: "" });
        },
        onError: (err) => toast(err instanceof ApiError ? err.detail : "Could not change it"),
      },
    );
  }

  if (!profile.data) {
    return (
      <OfficePage title={t("profile.title")}>
        <Skeleton className="h-40 w-full" />
      </OfficePage>
    );
  }

  return (
    <OfficePage title={t("profile.title")} sub={t("profile.sub")}>
      <OfficeCard>
        <div className="flex items-center gap-4">
          <button
            type="button"
            onClick={pickPhoto}
            aria-label={t("profile.changePhoto")}
            className="bg-avatar border-line size-16 shrink-0 cursor-pointer overflow-hidden rounded-full border bg-cover bg-center p-0"
            style={
              profile.data.photo_url ? { backgroundImage: `url(${profile.data.photo_url})` } : undefined
            }
          >
            {profile.data.photo_url ? null : (
              <span className="text-soft flex size-full items-center justify-center text-xl font-bold">
                {(profile.data.display_name || profile.data.name).slice(0, 1).toUpperCase()}
              </span>
            )}
          </button>
          <div>
            <div className="text-[14.5px] font-bold">{profile.data.phone}</div>
            <button
              type="button"
              onClick={pickPhoto}
              disabled={uploadPhoto.isPending}
              className="text-grass cursor-pointer border-none bg-transparent p-0 text-[12.5px] font-bold"
            >
              {uploadPhoto.isPending ? t("common.loading") : t("profile.changePhoto")}
            </button>
          </div>
          <input
            ref={fileInput}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            className="hidden"
            onChange={onPhotoChosen}
          />
        </div>

        <form onSubmit={saveProfile}>
          <Label htmlFor="p-name">{t("profile.name")}</Label>
          <Input id="p-name" value={form.name} onChange={set("name")} required />

          <Label htmlFor="p-display">{t("profile.displayName")}</Label>
          <Input id="p-display" value={form.display_name} onChange={set("display_name")} />
          <p className="text-soft mt-1 text-[11.5px] leading-snug">{t("profile.displayNameHint")}</p>

          <Label htmlFor="p-district">{t("profile.district")}</Label>
          <Input id="p-district" value={form.district} onChange={set("district")} />

          <Label htmlFor="p-upazila">{t("profile.upazila")}</Label>
          <Input id="p-upazila" value={form.upazila} onChange={set("upazila")} />

          <Label>{t("profile.language")}</Label>
          <Segment
            value={form.language}
            onChange={(next) => setForm((prev) => ({ ...prev, language: next }))}
            options={[
              { value: "bn", label: <span className="bn">{t("profile.languageBn")}</span> },
              { value: "en", label: t("profile.languageEn") },
            ]}
          />

          <Cta type="submit" disabled={updateProfile.isPending}>
            {updateProfile.isPending ? t("common.loading") : t("common.save")}
          </Cta>
        </form>
      </OfficeCard>

      <OfficeCard title={t("profile.password")}>
        <form onSubmit={savePassword}>
          <Label htmlFor="p-current">{t("profile.currentPassword")}</Label>
          <Input
            id="p-current"
            type="password"
            value={passwordForm.current}
            onChange={(e) => setPasswordForm((p) => ({ ...p, current: e.target.value }))}
            required
          />
          <Label htmlFor="p-new">{t("profile.newPassword")}</Label>
          <Input
            id="p-new"
            type="password"
            minLength={6}
            value={passwordForm.next}
            onChange={(e) => setPasswordForm((p) => ({ ...p, next: e.target.value }))}
            required
          />
          <Cta type="submit" disabled={changePassword.isPending}>
            {changePassword.isPending ? t("common.loading") : t("profile.changePassword")}
          </Cta>
        </form>
      </OfficeCard>

      <OfficeCard title={t("profile.myFarms")}>
        {farms.data ? (
          <div className="flex flex-col gap-2.5">
            {farms.data.map((farm) => (
              <div
                key={farm.id}
                className="border-line flex items-center justify-between gap-2 rounded-md border p-3"
              >
                <div className="min-w-0">
                  <div className="truncate text-[13.5px] font-bold">{farm.name}</div>
                  <div className="text-soft text-[11.5px]">
                    {t("profile.role")}: {bn(`roles.${farm.role}`) ? (
                      <>
                        {t(`roles.${farm.role}`)}{" "}
                        <span className="bn">({bn(`roles.${farm.role}`)})</span>
                      </>
                    ) : (
                      t(`roles.${farm.role}`)
                    )}
                  </div>
                </div>
                {farms.data.length > 1 ? (
                  <Button
                    variant="ghost"
                    onClick={() =>
                      switchFarm.mutate(farm.id, { onSuccess: () => toast(t("common.save")) })
                    }
                    disabled={switchFarm.isPending}
                  >
                    {t("profile.switchFarm")}
                  </Button>
                ) : null}
              </div>
            ))}
          </div>
        ) : (
          <Skeleton className="h-12 w-full" />
        )}
      </OfficeCard>

      {updateProfile.isError ? (
        <Alert>
          {updateProfile.error instanceof ApiError
            ? updateProfile.error.detail
            : "Could not save"}
        </Alert>
      ) : null}
    </OfficePage>
  );
}
