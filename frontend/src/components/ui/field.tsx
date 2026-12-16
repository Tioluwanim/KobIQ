"use client";
import { Search } from "lucide-react";
import { useId, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes } from "react";
import { cn } from "./cn";

type FieldShell = { label: string; hint?: string; error?: string; className?: string };

function Shell({ label, hint, error, className, id, children }: FieldShell & { id: string; children: ReactNode }) {
  return (
    <div className={cn("grid gap-1.5", className)}>
      <label htmlFor={id} className="text-sm font-semibold text-[var(--ink)]">{label}</label>
      {children}
      {hint && !error ? <p id={`${id}-hint`} className="text-xs text-[var(--muted)]">{hint}</p> : null}
      {error ? <p id={`${id}-err`} role="alert" className="text-xs font-medium text-[var(--danger)]">{error}</p> : null}
    </div>
  );
}
const describedBy = (id: string, hint?: string, error?: string) =>
  error ? `${id}-err` : hint ? `${id}-hint` : undefined;

export function Input({ label, hint, error, className, ...rest }: FieldShell & InputHTMLAttributes<HTMLInputElement>) {
  const id = useId();
  return (
    <Shell id={id} label={label} hint={hint} error={error} className={className}>
      <input id={id} className="field" aria-invalid={!!error || undefined} aria-describedby={describedBy(id, hint, error)} {...rest} />
    </Shell>
  );
}

export function Select({ label, hint, error, className, children, ...rest }: FieldShell & SelectHTMLAttributes<HTMLSelectElement>) {
  const id = useId();
  return (
    <Shell id={id} label={label} hint={hint} error={error} className={className}>
      <select id={id} className="field" aria-invalid={!!error || undefined} aria-describedby={describedBy(id, hint, error)} {...rest}>{children}</select>
    </Shell>
  );
}

export function SearchField({ label, className, ...rest }: { label: string; className?: string } & InputHTMLAttributes<HTMLInputElement>) {
  return (
    <div className={cn("relative", className)} role="search">
      <Search className="pointer-events-none absolute left-3.5 top-1/2 size-4 -translate-y-1/2 text-[var(--muted)]" aria-hidden />
      <input type="search" aria-label={label} className="field pl-10" {...rest} />
    </div>
  );
}
