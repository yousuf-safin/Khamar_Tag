"use client";

import { API_URL } from "@/lib/api-client";
import { Sheet } from "@/components/ui/Sheet";
import { useToast } from "@/components/ui/Toast";
import { kg, taka } from "@/lib/format";
import { t } from "@/lib/i18n";

/** Sharing is how the record reaches a buyer before they ever stand next to the animal. */
export function ShareSheet({
  open,
  onClose,
  tag,
  name,
  breed,
  weightKg,
  askingPrice,
  publicUrl,
}: {
  open: boolean;
  onClose: () => void;
  tag: string;
  name: string;
  breed?: string | null;
  weightKg?: string | null;
  askingPrice?: string | null;
  publicUrl: string;
}) {
  const { toast } = useToast();
  const message = `${name} (${tag}) — ${publicUrl}`;

  async function copy() {
    try {
      await navigator.clipboard.writeText(publicUrl);
      toast(t("toast.linkCopied"));
    } catch {
      toast(publicUrl);
    }
  }

  return (
    <Sheet open={open} onClose={onClose} title={`${t("sheet.shareTitle")} ${tag}`} hint={publicUrl}>
      <div className="border-line flex items-center gap-3.5 rounded-lg border bg-white p-3.5">
        <div className="border-line size-[92px] shrink-0 rounded-lg border p-1.5">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={`${API_URL}/public/animals/${tag}/qr.png`}
            alt={`QR code for ${tag}`}
            width={92}
            height={92}
            className="block size-full"
          />
        </div>
        <div>
          <div className="font-bold">{name}</div>
          <div className="text-soft text-xs">
            {breed ?? "—"} · {kg(weightKg)}
            {askingPrice ? ` · ${taka(askingPrice)}` : ""}
          </div>
        </div>
      </div>

      <div className="mt-3 grid grid-cols-3 gap-2.5">
        <a
          href={`https://wa.me/?text=${encodeURIComponent(message)}`}
          target="_blank"
          rel="noreferrer"
          className="bg-card border-line text-ink rounded-md border px-1 py-2.5 text-center text-[10.5px] no-underline"
        >
          <b className="mb-1 block text-lg font-normal" aria-hidden>
            ✆
          </b>
          {t("sheet.whatsapp")}
        </a>
        <button
          type="button"
          onClick={copy}
          className="bg-card border-line text-ink cursor-pointer rounded-md border px-1 py-2.5 text-[10.5px]"
        >
          <b className="mb-1 block text-lg font-normal" aria-hidden>
            ⧉
          </b>
          {t("sheet.copyLink")}
        </button>
        <a
          href={`${API_URL}/public/animals/${tag}/qr.png`}
          target="_blank"
          rel="noreferrer"
          className="bg-card border-line text-ink rounded-md border px-1 py-2.5 text-center text-[10.5px] no-underline"
        >
          <b className="mb-1 block text-lg font-normal" aria-hidden>
            ↓
          </b>
          {t("sheet.saveQr")}
        </a>
      </div>
    </Sheet>
  );
}
