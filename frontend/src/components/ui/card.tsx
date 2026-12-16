import type { ReactNode } from "react";
import { AlertTriangle, Inbox } from "lucide-react";
import { cn } from "./cn";
import { Button } from "./button";

export function Card({ children, className, as: Tag = "section", ...rest }: { children: ReactNode; className?: string; as?: "section" | "div" | "article" } & React.HTMLAttributes<HTMLElement>) {
  return <Tag className={cn("rounded-[var(--radius-card)] border border-[var(--line)] bg-[var(--paper)] p-4 shadow-[var(--shadow-sm)] sm:p-5", className)} {...rest}>{children}</Tag>;
}

export function SectionHeading({ title, description, action, level = 2 }: { title: string; description?: string; action?: ReactNode; level?: 2 | 3 }) {
  const H = level === 2 ? "h2" : "h3";
  return (
    <div className="mb-3 flex items-end justify-between gap-3">
      <div className="min-w-0">
        <H className="text-base font-extrabold text-[var(--ink)] sm:text-lg">{title}</H>
        {description ? <p className="mt-0.5 text-sm text-[var(--muted)]">{description}</p> : null}
      </div>
      {action}
    </div>
  );
}

export type Tone = "neutral" | "ok" | "warn" | "danger" | "info";
const tones: Record<Tone, string> = {
  neutral: "bg-[var(--divider)] text-[var(--ink)]",
  ok: "bg-[var(--ok-soft)] text-[var(--ok)]",
  warn: "bg-[var(--warn-soft)] text-[var(--warn)]",
  danger: "bg-[var(--danger-soft)] text-[var(--danger)]",
  info: "bg-[var(--info-soft)] text-[var(--info)]",
};
/** Text is always present, so colour is never the only signal. */
export function StatusBadge({ tone = "neutral", children }: { tone?: Tone; children: ReactNode }) {
  return <span className={cn("inline-flex items-center rounded-full px-2.5 py-1 text-xs font-bold", tones[tone])}>{children}</span>;
}

export function ProgressBar({ value, label }: { value: number; label: string }) {
  const pct = Math.max(0, Math.min(100, Math.round(value)));
  return (
    <div role="progressbar" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct} className="h-2 overflow-hidden rounded-full bg-[var(--divider)]">
      <div className="h-full rounded-full bg-[var(--brand)] transition-[width] duration-500 motion-reduce:transition-none" style={{ width: `${pct}%` }} />
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden className={cn("skeleton h-5", className)} />;
}

export function EmptyState({ title, description, action, icon }: { title: string; description: string; action?: ReactNode; icon?: ReactNode }) {
  return (
    <div className="rounded-[var(--radius-card)] border border-dashed border-[var(--line)] p-6 text-center">
      <div className="mx-auto mb-3 grid size-11 place-items-center rounded-full bg-[var(--soft)] text-[var(--brand)]">{icon ?? <Inbox className="size-5" aria-hidden />}</div>
      <p className="font-extrabold text-[var(--ink)]">{title}</p>
      <p className="mx-auto mt-1 max-w-sm text-sm text-[var(--muted)]">{description}</p>
      {action ? <div className="mt-4 flex justify-center">{action}</div> : null}
    </div>
  );
}

export function ErrorState({ message, onRetry, title = "Couldn't load this" }: { message?: string; onRetry?: () => void; title?: string }) {
  return (
    <div role="alert" className="rounded-[var(--radius-card)] border border-[var(--danger)]/30 bg-[var(--danger-soft)] p-5">
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 size-5 shrink-0 text-[var(--danger)]" aria-hidden />
        <div>
          <p className="font-extrabold text-[var(--ink)]">{title}</p>
          <p className="mt-1 text-sm text-[var(--muted)]">{message || "Something went wrong. Try again in a moment."}</p>
          {onRetry ? <Button variant="alt" className="mt-3" onClick={onRetry}>Try again</Button> : null}
        </div>
      </div>
    </div>
  );
}
