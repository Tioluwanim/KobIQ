import Link from "next/link";
import { Loader2 } from "lucide-react";
import type { ButtonHTMLAttributes, ReactNode } from "react";
import { cn } from "./cn";

type Variant = "main" | "brand" | "alt" | "ghost" | "danger";
const variants: Record<Variant, string> = {
  main: "btn btn-main",
  brand: "btn btn-brand",
  alt: "btn btn-alt",
  ghost: "btn text-[var(--ink)] hover:bg-[var(--soft)]",
  danger: "btn border border-[var(--danger)] text-[var(--danger)] bg-[var(--paper)] hover:bg-[var(--danger-soft)]",
};

type Common = { variant?: Variant; loading?: boolean; className?: string; children: ReactNode; block?: boolean };

export function Button({
  variant = "main", loading, disabled, className, children, block, type = "button", ...rest
}: Common & ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={cn(variants[variant], block && "w-full", className)}
      {...rest}
    >
      {loading ? <Loader2 className="size-4 animate-spin motion-reduce:animate-none" aria-hidden /> : null}
      {children}
    </button>
  );
}

export function ButtonLink({ href, variant = "main", className, children, block }: Common & { href: string }) {
  return (
    <Link href={href} className={cn(variants[variant], block && "w-full", className)}>
      {children}
    </Link>
  );
}

export function IconButton({
  label, children, className, ...rest
}: { label: string; children: ReactNode; className?: string } & ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      className={cn("inline-grid size-11 place-items-center rounded-xl text-[var(--ink)] transition hover:bg-[var(--soft)] active:scale-95 motion-reduce:active:scale-100", className)}
      {...rest}
    >
      {children}
    </button>
  );
}
