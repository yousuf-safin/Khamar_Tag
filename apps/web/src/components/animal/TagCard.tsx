import { API_URL } from "@/lib/api-client";
import { speciesGlyph, type Species } from "@/lib/calc";
import { age, dateShort, kg } from "@/lib/format";

/**
 * The ear-tag card: yellow, with the QR on it. The app's identity.
 *
 * The QR image comes from the API rather than a client-side library, which
 * keeps a QR encoder out of the bundle and means the printed tag and the
 * screen always agree.
 */
export function TagCard({
  tag,
  name,
  species,
  breed,
  sex,
  ageDays,
  weightKg,
  extra,
  actions,
}: {
  tag: string;
  name: string;
  species: Species;
  breed?: string | null;
  sex: string;
  ageDays?: number | null;
  weightKg?: string | null;
  extra?: React.ReactNode;
  actions?: React.ReactNode;
}) {
  return (
    <div className="bg-tag relative mt-1 mb-3.5 rounded-xl p-4 shadow-[inset_0_-3px_0_rgba(0,0,0,.1)]">
      {/* The slot a real ear tag hangs from. */}
      <span
        aria-hidden
        className="absolute top-[11px] left-1/2 h-2 w-[42px] -translate-x-1/2 rounded-[20px] bg-black/15"
      />
      <div className="mt-4 flex items-center gap-3.5">
        <div className="size-24 shrink-0 rounded-lg bg-white p-1.5">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={`${API_URL}/public/animals/${tag}/qr.png`}
            alt={`QR code for ${tag}`}
            width={96}
            height={96}
            className="block size-full"
            loading="lazy"
          />
        </div>
        <div className="min-w-0">
          <div className="text-2xl leading-none font-bold text-[#3A2C05]">{tag}</div>
          <div className="mt-1.5 text-[13.5px] font-semibold text-[#5B4708]">
            {name} · {speciesGlyph(species)} {breed ?? "—"}
          </div>
          <div className="mt-1.5 text-[11.5px] leading-relaxed text-[#6B550C]">
            {sex === "female" ? "Female" : "Male"} · {age(ageDays)} · {kg(weightKg)}
            {extra}
          </div>
        </div>
      </div>
      {actions ? <div className="mt-3 flex gap-2">{actions}</div> : null}
    </div>
  );
}

export function PregnancyNote({ due }: { due: string | null | undefined }) {
  if (!due) return null;
  return (
    <>
      <br />
      Pregnant, due {dateShort(due)}
    </>
  );
}
