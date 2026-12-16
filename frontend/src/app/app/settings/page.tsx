"use client";
import { LogOut } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { secondaryNav } from "@/components/shell/nav";
import { Input, Button, ButtonLink, Card, SectionHeading, Sheet } from "@/components/ui";
import { api, clearSession } from "@/lib/api";
import { signOut } from "@/lib/auth/auth-service";
import { CookiePreferencesCard } from "@/components/consent/cookie-preferences";
import { useMe } from "@/lib/queries";
import { useRun } from "@/lib/use-run";

export default function SettingsPage() {
  const profile = useMe();
  const me = profile.data;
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
      {me && <Card>
        <SectionHeading title="Personal details" />
        <form className="grid gap-3 sm:grid-cols-2" onSubmit={async e => {
          e.preventDefault();
          const body = Object.fromEntries(new FormData(e.currentTarget));
          if (await run(() => api('/users/me', {method: 'PATCH', body}), 'Profile updated')) void profile.refetch();
        }}>
          <Input required label="First name" name="first_name" defaultValue={me.first_name} autoComplete="given-name" />
          <Input required label="Last name" name="last_name" defaultValue={me.last_name} autoComplete="family-name" />
          <Input required label="Phone number" name="phone_number" defaultValue={me.phone_number} type="tel" autoComplete="tel" />
          <Button type="submit" loading={busy}>Save profile</Button>
        </form>
      </Card>}
      <Card>
        <SectionHeading title="Change password" description="For password accounts. Sign in again after changing your password." />
        <form className="grid gap-3" onSubmit={async e => {
          e.preventDefault();
          const data = new FormData(e.currentTarget);
          await run(async () => {
            const new_password = data.get('new_password');
            if (new_password !== data.get('confirm')) throw new Error('New passwords do not match.');
            await api('/auth/password/change', {current_password: data.get('current_password'), new_password});
            clearSession();
            leave();
          });
        }}>
          <Input required label="Current password" name="current_password" type="password" autoComplete="current-password" />
          <Input required minLength={10} maxLength={128} label="New password (10–128 characters)" name="new_password" type="password" autoComplete="new-password" />
          <Input required label="Confirm new password" name="confirm" type="password" autoComplete="new-password" />
          <Button type="submit" loading={busy}>Change password</Button>
        </form>
      </Card>
      <nav aria-label="Account links" className="flex flex-wrap gap-4 text-sm font-semibold text-[var(--brand)]">
        <Link href="/app/banks">Manage bank connections</Link>
        <Link href="/privacy">Privacy (draft)</Link><Link href="/terms">Terms (draft)</Link>
      </nav>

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
