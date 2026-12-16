"use client";
import { LogOut } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { secondaryNav } from "@/components/shell/nav";
import { Button, ButtonLink, Card, SectionHeading, Sheet } from "@/components/ui";
import { api, clearSession } from "@/lib/api";
import { signOut } from "@/lib/auth/auth-service";
import { CookiePreferencesCard } from "@/components/consent/cookie-preferences";
import { useMe } from "@/lib/queries";
import { useRun } from "@/lib/use-run";

export default function SettingsPage() {
  const me = useMe().data;
  const { run, busy } = useRun();
  const [confirmAll, setConfirmAll] = useState(false);
  const leave = () => window.location.assign("/login"); // full reload also drops in-memory cached data

  return (
    <div className="grid gap-5">
      <h1 className="text-2xl font-extrabold text-[var(--ink)] sm:text-3xl">Settings</h1>

      <Card>
        <SectionHeading title="Profile" />
        <p className="font-extrabold text-[var(--ink)]">{me?.first_name} {me?.last_name}</p>
        <p className="text-sm text-[var(--muted)]">{me?.email}</p>
        <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-2">
          <div><dt className="text-[var(--muted)]">Institution</dt><dd className="font-semibold text-[var(--ink)]">{me?.institution || "Not set"}</dd></div>
          <div><dt className="text-[var(--muted)]">Study level</dt><dd className="font-semibold text-[var(--ink)]">{me?.study_level || "Not set"}</dd></div>
          <div className="sm:col-span-2"><dt className="text-[var(--muted)]">Financial aim</dt><dd className="font-semibold text-[var(--ink)]">{me?.financial_aim || "Not set"}</dd></div>
        </dl>
        <ButtonLink href="/onboarding" variant="alt" className="mt-4">Edit student details</ButtonLink>
      </Card>

      <Card className="lg:hidden">
        <SectionHeading title="More tools" />
        <ul className="grid gap-1">{secondaryNav.filter((i) => i.href !== "/app/settings").map((i) => (
          <li key={i.href}><Link href={i.href} className="flex min-h-12 items-center gap-3 rounded-xl px-2 text-sm font-semibold text-[var(--ink)] hover:bg-[var(--soft)]"><i.icon className="size-5 text-[var(--brand)]" aria-hidden />{i.label}</Link></li>
        ))}</ul>
      </Card>

      <CookiePreferencesCard />

      <Card>
        <SectionHeading title="Sign out" />
        <div className="flex flex-wrap gap-2">
          <Button variant="alt" loading={busy} onClick={() => void run(() => signOut().finally(leave))}><LogOut className="size-4" aria-hidden />Sign out</Button>
          <Button variant="danger" onClick={() => setConfirmAll(true)}>Sign out of all devices</Button>
        </div>
      </Card>

      <Sheet open={confirmAll} onClose={() => setConfirmAll(false)} title="Sign out everywhere?">
        <p className="text-sm text-[var(--muted)]">This ends every KobIQ session on every device, including this one. You&apos;ll need to sign in again.</p>
        <div className="mt-4 flex gap-2"><Button variant="alt" onClick={() => setConfirmAll(false)}>Cancel</Button>
          <Button variant="danger" loading={busy} onClick={() => void run(async () => { await api("/auth/logout-all", { method: "POST" }); clearSession(); await signOut().catch(() => undefined); leave(); })}>Sign out everywhere</Button></div>
      </Sheet>
    </div>
  );
}
