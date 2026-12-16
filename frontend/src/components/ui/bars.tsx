import { Amount } from "./amount";

/** Comparison bars for a few labelled amounts. Unknown values get no bar (they are not zero). The numbers are always in text. */
export function BreakdownBars({ items }: { items: Array<{ label: string; value: string | number | null | undefined; tone?: "ok" | "warn" | "brand" }> }) {
  const nums = items.map((i) => (i.value === null || i.value === undefined || i.value === "" ? null : Number(i.value)));
  const max = Math.max(1, ...nums.filter((n): n is number => n !== null && Number.isFinite(n) && n > 0));
  const color = { ok: "bg-[var(--node)]", warn: "bg-[var(--warn)]", brand: "bg-[var(--brand)]" } as const;
  return (
    <ul className="grid gap-3">
      {items.map((it, i) => {
        const n = nums[i];
        return (
          <li key={it.label}>
            <div className="mb-1 flex items-baseline justify-between gap-3 text-sm"><span className="font-semibold text-[var(--ink)]">{it.label}</span><Amount value={it.value} size="sm" /></div>
            <div aria-hidden className="h-2.5 overflow-hidden rounded-full bg-[var(--divider)]">
              {n !== null && Number.isFinite(n) ? <div className={`h-full rounded-full transition-[width] duration-500 motion-reduce:transition-none ${color[it.tone ?? "brand"]}`} style={{ width: `${Math.max(2, Math.round((Math.max(n, 0) / max) * 100))}%` }} /> : null}
            </div>
          </li>
        );
      })}
    </ul>
  );
}
