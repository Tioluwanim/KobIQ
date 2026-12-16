"use client";
import { useState } from "react";
import { Button, Card, StatusBadge } from "@/components/ui";
import { saveConsent, useConsent } from "@/lib/consent";

function Row({ title, badge, children }: { title: string; badge: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className="border-b border-[var(--divider)] py-3 last:border-0">
      <div className="flex items-center justify-between gap-3"><h3 className="font-bold text-[var(--ink)]">{title}</h3>{badge}</div>
      <p className="mt-1 text-sm text-[var(--muted)]">{children}</p>
    </div>
  );
}

export function CookiePreferences({ onDone }: { onDone?: () => void }) {
  const consent = useConsent();
  const [functional, setFunctional] = useState(consent?.functional ?? false);
  return (
    <div>
      <Row title="Strictly necessary" badge={<StatusBadge tone="ok">Always on</StatusBadge>}>
        Keeps you signed in and your account secure while you use KobIQ. The app can&apos;t work without it, so there&apos;s no switch.
      </Row>
      <Row title="Functional preferences" badge={
        <label className="flex min-h-11 items-center gap-2 text-sm font-semibold text-[var(--ink)]">
          <input type="checkbox" checked={functional} onChange={(e) => setFunctional(e.target.checked)} className="size-5 accent-[var(--brand)]" aria-label="Allow functional preferences" />
          {functional ? "On" : "Off"}
        </label>}>
        Remembers small interface choices on this device, such as whether you hide amounts. No financial data is stored.
      </Row>
      <Row title="Analytics and marketing" badge={<StatusBadge>Not used</StatusBadge>}>
        KobIQ doesn&apos;t currently use analytics or advertising cookies, so there&apos;s nothing to switch on. If that changes, we&apos;ll ask first.
      </Row>
      <div className="mt-4 flex flex-wrap gap-2">
        <Button onClick={() => { saveConsent(functional); onDone?.(); }}>Save preferences</Button>
      </div>
      {consent ? <p className="mt-3 text-xs text-[var(--muted)]">Last saved {new Date(consent.decidedAt).toLocaleDateString("en-NG", { day: "numeric", month: "long", year: "numeric" })}. You can change this at any time.</p> : null}
    </div>
  );
}

export function CookiePreferencesCard() {
  return <Card><h2 className="mb-1 text-lg font-extrabold text-[var(--ink)]">Cookie preferences</h2><CookiePreferences /></Card>;
}
