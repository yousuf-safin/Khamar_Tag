"use client";

type Option<T extends string> = { value: T; label: React.ReactNode };

/** The two-or-three-way picker: species on the Add screen, state on Breeding. */
export function Segment<T extends string>({
  options,
  value,
  onChange,
  label,
}: {
  options: Option<T>[];
  value: T;
  onChange: (next: T) => void;
  label?: string;
}) {
  return (
    <div role="group" aria-label={label} className="flex gap-1.5">
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          aria-pressed={value === option.value}
          onClick={() => onChange(option.value)}
          className={`flex-1 cursor-pointer rounded-md px-1 py-2.5 text-[12.5px] ${
            value === option.value
              ? "bg-ink border-ink border font-bold text-white"
              : "bg-card border-line text-soft border"
          }`}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
