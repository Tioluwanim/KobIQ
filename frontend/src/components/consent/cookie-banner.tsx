"use client";
import { useState } from "react";
import { Button, Sheet } from "@/components/ui";
import { saveConsent, useConsent } from "@/lib/consent";
import { CookiePreferences } from "./cookie-preferences";
import Link from "next/link";

/** Shown until the user decides. Accept and reject are the same size and one click each. */
export function CookieBanner() {
  const consent = useConsent();
  const [custom, setCustom] = useState(false);
  // undefined = not hydrated yet, an object = already decided: show nothing. null = undecided on this device.
  if (consent !== null) return null;
  return (
    <>
      <section aria-label="Cookie preferences" className="safe-b fixed inset-x-0 bottom-0 z-50 border-t border-[var(--line)] bg-[var(--paper)] shadow-[0_-8px_30px_#10172a1a]">
        <div className="mx-auto flex max-w-5xl flex-col gap-3 p-4 sm:flex-row sm:items-center sm:gap-6">
          <p className="text-sm text-[var(--ink)]">
            KobIQ uses essential storage to keep you signed in and your account secure. With your permission, it can also remember small interface preferences.{" "}
            <Link href="/cookies" className="font-semibold text-[var(--brand)] underline">Details</Link>
          </p>
          <div className="grid shrink-0 grid-cols-3 gap-2 sm:flex">
            <Button variant="alt" onClick={() => saveConsent(false)}>Reject optional</Button>
            <Button variant="alt" onClick={() => setCustom(true)}>Customise</Button>
            <Button variant="alt" onClick={() => saveConsent(true)}>Accept all</Button>
          </div>
        </div>
      </section>
      <Sheet open={custom} onClose={() => setCustom(false)} title="Cookie preferences"><CookiePreferences onDone={() => setCustom(false)} /></Sheet>
    </>
  );
}
