"use client";

import { useState } from "react";

import { OfficeCard, OfficePage } from "@/components/layout/Office";
import { Alert, Empty, Skeleton } from "@/components/ui/Block";
import { Button, Cta, LinkButton } from "@/components/ui/Button";
import { Chip, ChipRow } from "@/components/ui/Chip";
import { Input, Label } from "@/components/ui/Field";
import { useToast } from "@/components/ui/Toast";
import { ApiError } from "@/lib/api-client";
import { bn, t } from "@/lib/i18n";
import { useMe } from "@/lib/queries/auth";
import { useInviteMember, useMembers, useRemoveMember, useUpdateMember } from "@/lib/queries/team";
import type { Member } from "@/lib/types";

// Matches app/core/constants.py:STAFF_PERMISSIONS on the backend.
const STAFF_PERMISSIONS = [
  "animal.create",
  "animal.edit",
  "animal.archive",
  "weight.log",
  "feed.log",
  "production.log",
  "health.log",
  "photo.upload",
  "listing.manage",
  "feed_price.edit",
  "finance.view",
  "team.manage",
  "farm.settings",
] as const;

function permissionLabel(key: string): React.ReactNode {
  const banglaLabel = bn(`permissions.${key}`);
  return (
    <>
      {t(`permissions.${key}`)}
      {banglaLabel ? <span className="bn text-soft"> ({banglaLabel})</span> : null}
    </>
  );
}

export default function TeamPage() {
  const me = useMe();
  const farmId = me.data?.farm?.id;
  return farmId ? <TeamContent farmId={farmId} /> : <TeamSkeleton />;
}

function TeamSkeleton() {
  return (
    <OfficePage title={t("team.title")}>
      <Skeleton className="h-72 w-full" />
    </OfficePage>
  );
}

function TeamContent({ farmId }: { farmId: string }) {
  const members = useMembers(farmId);
  const invite = useInviteMember(farmId);
  const { toast } = useToast();

  const [phone, setPhone] = useState("");
  const [permissions, setPermissions] = useState<string[]>([]);
  const [invited, setInvited] = useState<{ invite_url: string } | null>(null);

  function togglePermission(key: string) {
    setPermissions((prev) => (prev.includes(key) ? prev.filter((p) => p !== key) : [...prev, key]));
  }

  function sendInvite(event: React.FormEvent) {
    event.preventDefault();
    invite.mutate(
      { phone: phone.trim(), role: "staff", permissions },
      {
        onSuccess: (result) => {
          setInvited(result);
          setPhone("");
          setPermissions([]);
          toast(t("team.inviteSent"));
        },
        onError: (err) => toast(err instanceof ApiError ? err.detail : "Could not send invite"),
      },
    );
  }

  async function copyLink(url: string) {
    try {
      await navigator.clipboard.writeText(url);
      toast(t("toast.linkCopied"));
    } catch {
      /* clipboard may be unavailable — nothing to do about it here */
    }
  }

  if (members.isError) {
    return (
      <OfficePage title={t("team.title")}>
        <Alert>{members.error instanceof ApiError ? members.error.detail : "Could not load"}</Alert>
      </OfficePage>
    );
  }

  return (
    <OfficePage title={t("team.title")} sub={t("team.sub")}>
      {members.data ? (
        <div className="flex flex-col gap-3">
          {members.data.map((member) => (
            <MemberRow key={member.id} farmId={farmId} member={member} />
          ))}
          {members.data.length <= 1 ? (
            <OfficeCard>
              <Empty title={t("team.empty")}>{t("team.emptyBody")}</Empty>
            </OfficeCard>
          ) : null}
        </div>
      ) : (
        <Skeleton className="h-40 w-full" />
      )}

      <OfficeCard title={t("team.invite")}>
        <form onSubmit={sendInvite}>
          <Label htmlFor="t-phone">{t("team.invitePhone")}</Label>
          <Input
            id="t-phone"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="01XXXXXXXXX"
            required
          />

          <Label>{t("team.invitePermissions")}</Label>
          <ChipRow>
            {STAFF_PERMISSIONS.map((key) => (
              <Chip
                key={key}
                label={t(`permissions.${key}`)}
                pressed={permissions.includes(key)}
                onClick={() => togglePermission(key)}
              />
            ))}
          </ChipRow>

          <Cta type="submit" disabled={invite.isPending}>
            {invite.isPending ? t("common.loading") : t("team.sendInvite")}
          </Cta>
        </form>

        {invited ? (
          <div className="border-line mt-3 rounded-md border p-3">
            <p className="text-soft mb-2 text-[12.5px] leading-snug">{t("team.inviteLinkHint")}</p>
            <div className="flex items-center gap-2">
              <code className="border-line flex-1 truncate rounded border bg-white px-2 py-1.5 text-[11.5px]">
                {invited.invite_url}
              </code>
              <Button variant="ghost" onClick={() => copyLink(invited.invite_url)}>
                {t("team.copyLink")}
              </Button>
            </div>
          </div>
        ) : null}
      </OfficeCard>
    </OfficePage>
  );
}

function MemberRow({ farmId, member }: { farmId: string; member: Member }) {
  const update = useUpdateMember(farmId);
  const remove = useRemoveMember(farmId);
  const { toast } = useToast();
  const [editing, setEditing] = useState(false);
  const [draftPermissions, setDraftPermissions] = useState(member.permissions);

  const isOwner = member.role === "owner";

  function toggleDraft(key: string) {
    setDraftPermissions((prev) =>
      prev.includes(key) ? prev.filter((p) => p !== key) : [...prev, key],
    );
  }

  function savePermissions() {
    update.mutate(
      { memberId: member.id, body: { permissions: draftPermissions } },
      {
        onSuccess: () => {
          setEditing(false);
          toast(t("team.savePermissions"));
        },
        onError: (err) => toast(err instanceof ApiError ? err.detail : "Could not save"),
      },
    );
  }

  function toggleSuspend() {
    const nextStatus = member.status === "suspended" ? "active" : "suspended";
    update.mutate(
      { memberId: member.id, body: { status: nextStatus } },
      { onError: (err) => toast(err instanceof ApiError ? err.detail : "Could not update") },
    );
  }

  function confirmRemove() {
    if (!window.confirm(t("team.removeConfirm").replace("{name}", member.name))) return;
    remove.mutate(member.id, {
      onError: (err) => toast(err instanceof ApiError ? err.detail : "Could not remove"),
    });
  }

  return (
    <OfficeCard>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="min-w-0">
          <div className="text-[13.5px] font-bold">
            {member.name} <span className="text-soft font-normal">· {member.phone}</span>
          </div>
          <div className="text-soft mt-0.5 text-[11.5px]">
            {isOwner ? t("roles.owner") : t("roles.staff")}
            {" · "}
            {member.status === "invited"
              ? t("team.pending")
              : member.status === "suspended"
                ? t("team.suspended")
                : t("team.active")}
          </div>
        </div>
        {!isOwner ? (
          <div className="flex shrink-0 gap-2">
            <Button variant="ghost" onClick={toggleSuspend} disabled={update.isPending}>
              {member.status === "suspended" ? t("team.reactivate") : t("team.suspend")}
            </Button>
            <Button variant="ghost" onClick={confirmRemove} disabled={remove.isPending}>
              {t("team.remove")}
            </Button>
          </div>
        ) : null}
      </div>

      {isOwner ? null : editing ? (
        <div className="mt-3">
          <ChipRow>
            {STAFF_PERMISSIONS.map((key) => (
              <Chip
                key={key}
                label={t(`permissions.${key}`)}
                pressed={draftPermissions.includes(key)}
                onClick={() => toggleDraft(key)}
              />
            ))}
          </ChipRow>
          <div className="mt-1 flex gap-2">
            <LinkButton onClick={savePermissions}>{t("team.savePermissions")}</LinkButton>
            <LinkButton
              onClick={() => {
                setDraftPermissions(member.permissions);
                setEditing(false);
              }}
            >
              {t("common.cancel")}
            </LinkButton>
          </div>
        </div>
      ) : (
        <div className="mt-2.5">
          {member.permissions.length > 0 ? (
            <ul className="text-soft flex flex-col gap-0.5 text-[12px] leading-snug">
              {member.permissions.map((key) => (
                <li key={key}>{permissionLabel(key)}</li>
              ))}
            </ul>
          ) : (
            <p className="text-soft text-[12px]">—</p>
          )}
          <LinkButton
            className="mt-1"
            onClick={() => {
              setDraftPermissions(member.permissions);
              setEditing(true);
            }}
          >
            {t("team.editPermissions")}
          </LinkButton>
        </div>
      )}
    </OfficeCard>
  );
}
