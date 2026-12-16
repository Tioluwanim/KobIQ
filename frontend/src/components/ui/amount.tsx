"use client";
import { Eye, EyeOff } from "lucide-react";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { naira } from "@/lib/finance";
import { canStoreFunctional, useConsent } from "@/lib/consent";
import { IconButton } from "./button";
import { cn } from "./cn";

/** Missing is shown as "Unknown", never as zero. */
export function formatMoney(v: string | number | null | undefined) {
  if (v === null || v === undefined || v === "") return "Unknown";
  const n = Number(v);
  return Number.isFinite(n) ? naira(n) : String(v);
}

const Ctx = createContext<{ hidden: boolean; toggle: () => void }>({ hidden: false, toggle: () => {} });
const KEY = "kobiq_hide_amounts"; // UI preference only; contains no financial data

export function BalanceVisibilityProvider({ children }: { children: ReactNode }) {
  const consent = useConsent();
  const [hidden, setHidden] = useState(false);
  // The preference is only read from / written to the device when the user allowed functional storage.
  useEffect(() => { if (consent?.functional) { try { setHidden(localStorage.getItem(KEY) === "1"); } catch { /* storage unavailable */ } } }, [consent?.functional]);
  const toggle = () => setHidden((h) => { const n = !h; if (canStoreFunctional()) { try { localStorage.setItem(KEY, n ? "1" : "0"); } catch { /* ignore */ } } return n; });
  return <Ctx.Provider value={{ hidden, toggle }}>{children}</Ctx.Provider>;
}

export function BalanceToggle({ className }: { className?: string }) {
  const { hidden, toggle } = useContext(Ctx);
  return (
    <IconButton label={hidden ? "Show amounts" : "Hide amounts"} aria-pressed={hidden} onClick={toggle} className={className}>
      {hidden ? <EyeOff className="size-5" aria-hidden /> : <Eye className="size-5" aria-hidden />}
    </IconButton>
  );
}

export function Amount({ value, size = "md", className, sensitive = true }: { value: string | number | null | undefined; size?: "sm" | "md" | "lg" | "xl"; className?: string; sensitive?: boolean }) {
  const { hidden } = useContext(Ctx);
  const unknown = value === null || value === undefined || value === "";
  const text = sensitive && hidden && !unknown ? "₦ ••••••" : formatMoney(value);
  const sizes = { sm: "text-sm", md: "text-lg", lg: "text-2xl", xl: "text-4xl" };
  return <span className={cn("num font-extrabold", sizes[size], unknown && "text-[var(--muted)] font-bold", className)}>{text}</span>;
}
