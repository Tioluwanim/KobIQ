export function Ring({ value, max }: { value: number; max: number }) {
  const pct = max > 0 ? Math.min(100, Math.round((value / max) * 100)) : 0;
  return (
    <div
      role="img"
      aria-label={`${pct}% of target`}
      className="grid size-16 shrink-0 place-items-center rounded-full"
      style={{ background: `conic-gradient(var(--green, #087568) ${pct}%, var(--mint, #e1f7f2) 0)` }}
    >
      <span className="grid size-12 place-items-center rounded-full bg-[var(--paper,#fff)] text-sm font-extrabold text-[var(--ink,#10172a)]">
        {pct}%
      </span>
    </div>
  );
}
