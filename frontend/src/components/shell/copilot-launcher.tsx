"use client";
import { Sparkles } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Sheet } from "@/components/ui";

/**
 * Copilot has no backend endpoint yet (see docs/frontend-api-integration.md), so the launcher is hidden
 * unless NEXT_PUBLIC_COPILOT_ENABLED=true. When enabled without a backend it shows an honest unavailable
 * state; it never fabricates replies. Phase 6 wires it to a real endpoint once one exists.
 */
export function CopilotLauncher() {
  const [open, setOpen] = useState(false);
  if (process.env.NEXT_PUBLIC_COPILOT_ENABLED !== "true") return null;
  return (
    <>
      <button
        onClick={() => setOpen(true)}
        aria-label="Open KobIQ Copilot"
        className="fixed bottom-[calc(var(--nav-h)+env(safe-area-inset-bottom)+1rem)] right-4 z-30 grid size-14 place-items-center rounded-full bg-[var(--ink)] text-[var(--paper)] shadow-lg transition active:scale-95 lg:bottom-8 lg:right-8"
      >
        <Sparkles className="size-6" aria-hidden />
        <span aria-hidden className="absolute right-1 top-1 size-2.5 rounded-full bg-[var(--node)]" />
      </button>
      <Sheet open={open} onClose={() => setOpen(false)} title="KobIQ Copilot">
        <p className="text-sm text-[var(--muted)]">Copilot isn&apos;t connected to this environment yet, so it can&apos;t answer questions. Nothing here is simulated.</p>
        <p className="mt-3 text-sm text-[var(--muted)]">Meanwhile, you can <Link href="/app/protect" className="font-semibold text-[var(--brand)] underline" onClick={() => setOpen(false)}>check whether you can afford a purchase</Link> or <Link href="/app/simulate" className="font-semibold text-[var(--brand)] underline" onClick={() => setOpen(false)}>run a what-if scenario</Link>.</p>
      </Sheet>
    </>
  );
}
