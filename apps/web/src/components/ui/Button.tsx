import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "ghost" | "tag" | "quiet";

const base =
  "font-sans font-bold cursor-pointer disabled:opacity-60 disabled:cursor-default " +
  "transition-[opacity] active:opacity-80";

const variants: Record<Variant, string> = {
  primary: "bg-ink text-white border border-ink",
  ghost: "bg-transparent text-ink border border-ink",
  tag: "bg-[#3A2C05] text-tag border-none",
  quiet: "bg-[rgba(58,44,5,.13)] text-[#3A2C05] border-none",
};

export function Button({
  variant = "primary",
  full = false,
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; full?: boolean }) {
  return (
    <button
      {...props}
      className={`${base} ${variants[variant]} ${full ? "w-full" : ""} rounded-md px-4 py-3 text-[15px] ${className}`}
    />
  );
}

/** The full-width action at the bottom of a form or a sheet. */
export function Cta(props: ButtonHTMLAttributes<HTMLButtonElement>) {
  return <Button {...props} full variant="primary" className="mt-4" />;
}

/** The quiet green "Add weight" / "Add feed" link inside a block header. */
export function LinkButton({
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      {...props}
      className={`text-grass cursor-pointer border-none bg-transparent p-0 text-[12.5px] font-bold ${className}`}
    />
  );
}
