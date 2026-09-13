"use client";

type ChipProps = {
  label: string;
  pressed: boolean;
  onClick: () => void;
};

/** The horizontal filter row above the herd list. */
export function Chip({ label, pressed, onClick }: ChipProps) {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      onClick={onClick}
      className={`shrink-0 cursor-pointer rounded-full px-3 py-1.5 text-[12.5px] whitespace-nowrap ${
        pressed
          ? "bg-ink border-ink border font-semibold text-white"
          : "bg-card border-line text-soft border"
      }`}
    >
      {label}
    </button>
  );
}

export function ChipRow({ children }: { children: React.ReactNode }) {
  return (
    <div className="no-scrollbar mb-3 flex gap-[7px] overflow-x-auto pb-[3px]">{children}</div>
  );
}
