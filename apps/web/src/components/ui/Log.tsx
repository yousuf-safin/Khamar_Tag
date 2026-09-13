/** The dated list used for feed entries, health records and money lines. */
export function Log({ children }: { children: React.ReactNode }) {
  return <ul className="m-0 list-none p-0">{children}</ul>;
}

export function LogRow({
  when,
  title,
  note,
  amount,
  tone,
}: {
  when?: React.ReactNode;
  title: React.ReactNode;
  note?: React.ReactNode;
  amount?: React.ReactNode;
  tone?: "in" | "out";
}) {
  const colour = tone === "in" ? "text-grass" : tone === "out" ? "text-alert" : "";
  return (
    <li className="border-line flex gap-2.5 border-t py-2.5 text-[13px] first:border-t-0">
      {when !== undefined ? (
        <time className="text-soft w-14 shrink-0 pt-0.5 text-[11.5px]">{when}</time>
      ) : null}
      <div className="min-w-0 flex-1">
        <b className="block">{title}</b>
        {note ? <em className="text-soft text-xs not-italic">{note}</em> : null}
      </div>
      {amount !== undefined ? (
        <span className={`ml-auto text-[13px] font-bold whitespace-nowrap ${colour}`}>
          {amount}
        </span>
      ) : null}
    </li>
  );
}
