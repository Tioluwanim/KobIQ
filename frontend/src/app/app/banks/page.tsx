"use client";
import Link from "next/link";
import { ShieldCheck } from "lucide-react";
import { useState } from "react";
import { Amount, Button, Card, EmptyState, ErrorState, Input, SectionHeading, Sheet, Skeleton, StatusBadge } from "@/components/ui";
import { api } from "@/lib/api";
import { dateTimeLabel, humanize } from "@/lib/labels";
import { useBanks, useBankTx, useRefreshAll } from "@/lib/queries";
import { useRun } from "@/lib/use-run";
import type { BankConnection } from "@/lib/types";

type MonoConnectCtor = new (opts: { key: string; onSuccess: (r: { code: string }) => void | Promise<void>; onError: () => void; onClose: () => void }) => { setup: () => void; open: () => void };
declare global { interface Window { MonoConnect?: MonoConnectCtor } }

export default function BanksPage() {
  const { run, busy } = useRun();
  const refresh = useRefreshAll();
  const banks = useBanks();
  const [consent, setConsent] = useState(false);
  const [note, setNote] = useState("");
  const [viewing, setViewing] = useState("");
  const [code, setCode] = useState("");
  const [pending, setPending] = useState("");
  const [disconnecting, setDisconnecting] = useState<BankConnection | null>(null);
  const tx = useBankTx(viewing);

  async function connect() {
    setNote("");
    await run(async () => {
      const start = await api<{ connection_id: string; widget_enabled: boolean; public_key: string | null; message: string }>("/bank-connections/start", { method: "POST", body: { consent_accepted: true, consent_version: "v1" } });
      setPending(""); setCode("");
      if (!start.widget_enabled || !start.public_key) { setNote("Bank connection isn't switched on in this environment. Manual finance still works fully."); return; }
      setPending(start.connection_id);
      if (!window.MonoConnect) {
        await new Promise<void>((ok, bad) => { const s = document.createElement("script"); s.src = "https://connect.mono.co/connect.js"; s.onload = () => ok(); s.onerror = () => bad(new Error("Couldn't load the bank connection window. Check your connection and try again.")); document.body.appendChild(s); });
      }
      const key = start.public_key;
      if (!window.MonoConnect) throw new Error("Mono Connect is unavailable. Please try again.");
      const Mono = window.MonoConnect;
      const result = await new Promise<string | null>((resolve, reject) => {
        const widget = new Mono({
          key,
          onSuccess: (response) => response?.code ? resolve(response.code) : reject(new Error("Mono did not return a connection code.")),
          onClose: () => resolve(null),
          onError: () => reject(new Error("Mono could not connect. Check your bank and try again.")),
        });
        widget.setup();
        widget.open();
      });
      if (!result) { setNote("Bank connection wasn't completed. You can try again any time."); return; }
      setNote("Confirming your connection…");
      try {
        const connection = await api<BankConnection>("/bank-connections/complete", {
          method: "POST", body: { connection_id: start.connection_id, code: result },
        });
        setNote(`Connection status: ${humanize(connection.status)}. Check the last sync before using imported figures.`);
        setPending(""); setConsent(false);
      } catch (error) {
        setNote("Connection not confirmed. Check the account list before trying again.");
        throw error;
      } finally { void refresh("banks", "bank-tx"); }
    });
  }

  return (
    <div className="grid gap-5">
      <header>
        <h1 className="text-2xl font-extrabold text-[var(--ink)] sm:text-3xl">Bank connections</h1>
        <p className="mt-2 text-sm text-[var(--muted)]">Mono imports records from your existing bank. This does not create a receiving account or authorise payments.</p>
        <div className="mt-3 flex flex-wrap gap-4 text-sm font-semibold text-[var(--brand)]"><Link href="/app/activity">Review activity →</Link><Link href="/app/twin">See your Twin →</Link></div>
        <p className="mt-1 text-sm text-[var(--muted)]">Optional. KobIQ works without it. Connecting lets KobIQ read account details and transactions you approve, so your picture is less manual.</p>
      </header>

      <Card>
        <div className="flex items-start gap-3"><ShieldCheck className="mt-0.5 size-5 shrink-0 text-[var(--brand)]" aria-hidden />
          <ul className="grid gap-1.5 text-sm text-[var(--muted)]">
            <li>You sign in to your bank in a window run by the connection provider. KobIQ never sees your bank password, PIN or OTP.</li>
            <li>KobIQ can read account details and transactions. It can&apos;t move money.</li>
            <li>Synced data may be partial, so it isn&apos;t a complete record of your finances.</li>
            <li>You can disconnect at any time.</li>
          </ul></div>
        <label id="bank-consent" className="mt-4 flex min-h-11 items-start gap-3 text-sm text-[var(--ink)]"><input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-0.5 size-5 accent-[var(--brand)]" />I understand this and agree to connect my bank account to KobIQ.</label>
        <Button className="mt-3" disabled={!consent} loading={busy} onClick={() => void connect()}>Connect a bank</Button>
        {note ? <p role="status" className="mt-3 text-sm text-[var(--muted)]">{note}</p> : null}
        {pending && consent && !busy ? (
          <form className="mt-4 flex flex-wrap items-end gap-2" onSubmit={async (e) => { e.preventDefault(); if (await run(() => api("/bank-connections/complete", { method: "POST", body: { connection_id: pending, code } }), "Bank connection completed")) { setCode(""); setPending(""); void refresh("banks"); } }}>
            <Input label="Have a code instead?" value={code} onChange={(e) => setCode(e.target.value)} hint="Only if the window couldn't finish and you were given a code." className="min-w-48 flex-1" />
            <Button type="submit" variant="alt" disabled={!code} loading={busy}>Complete with code</Button>
          </form>
        ) : null}
      </Card>

      <section>
        <SectionHeading title="Connected accounts" />
        {banks.isPending ? <Skeleton className="h-24" /> : banks.isError ? <ErrorState message={banks.error.message} onRetry={() => void banks.refetch()} />
          : banks.data.length ? (
            <ul className="grid gap-3">{banks.data.map((c) => (
              <li key={c.id}><Card as="article">
                <div className="flex flex-wrap items-start justify-between gap-2"><p className="font-extrabold text-[var(--ink)]">{c.institution_name || "Bank connection"}</p><StatusBadge tone={c.status === "CONNECTED" ? "ok" : "warn"}>{humanize(c.status)}</StatusBadge></div>
                <p className="mt-1 text-xs text-[var(--muted)]">Data: {humanize(c.data_status)} · Consent: {humanize(c.consent_status)} · Last sync: {c.last_sync_at ? dateTimeLabel(c.last_sync_at) : "never"}</p>
                {c.failure_reason && <p role="status" className="mt-2 text-sm text-[var(--warn)]">{c.failure_reason}</p>}
                {['EXPIRED','DISCONNECTED'].includes(c.status) && <a href="#bank-consent" className="mt-3 inline-block text-sm font-bold text-[var(--brand)]">Review consent and reconnect ↑</a>}
                {c.accounts?.length ? <ul className="mt-2 grid gap-1 text-sm text-[var(--muted)]">{c.accounts.map((a) => <li key={a.id}>{a.account_name || "Account"} {a.account_number_masked || ""}{a.balance_available ? <> · Imported balance (not live) <Amount value={a.balance_available} size="sm" /></> : null}</li>)}</ul> : null}
                {c.status !== "DISCONNECTED" && <div className="mt-3 flex flex-wrap gap-2">
                  <Button variant="alt" disabled={c.status !== "CONNECTED" || c.consent_status !== "GRANTED"} loading={busy} onClick={() => void run(() => api(`/bank-connections/${c.id}/sync`, { method: "POST" }), "Sync completed. Review imported records in Activity.").then(() => refresh("banks", "bank-tx"))}>Sync now</Button>
                  <Button variant="alt" disabled={c.status !== "CONNECTED" || c.consent_status !== "GRANTED"} onClick={() => setViewing(viewing === c.id ? "" : c.id)}>{viewing === c.id ? "Hide transactions" : "View transactions"}</Button>
                  <Button variant="danger" onClick={() => setDisconnecting(c)}>Disconnect</Button>
                </div>}
                {c.status === "CONNECTED" && c.consent_status === "GRANTED" && viewing === c.id ? (
                  <div className="mt-3 border-t border-[var(--divider)] pt-3">
                    {tx.isPending ? <Skeleton className="h-10" /> : tx.isError ? <ErrorState message={tx.error.message} onRetry={() => void tx.refetch()} /> : tx.data?.length ? (
                      <ul className="grid gap-2">{tx.data.slice(0, 10).map((t) => (
                        <li key={t.id} className="flex items-center justify-between gap-3 text-sm"><div className="min-w-0"><p className="truncate font-medium text-[var(--ink)]">{t.narration || "Transaction"}</p><p className="text-xs text-[var(--muted)]">{dateTimeLabel(t.transaction_at)}</p></div><span className={t.direction === "CREDIT" ? "font-bold text-[var(--ok)]" : "font-bold text-[var(--ink)]"}>{t.direction === "CREDIT" ? "+" : "−"}<Amount value={t.amount} size="sm" /></span></li>
                      ))}</ul>
                    ) : <p className="text-sm text-[var(--muted)]">No transactions synced yet.</p>}
                  </div>
                ) : null}
              </Card></li>
            ))}</ul>
          ) : <EmptyState title="No bank connected" description="That's fine. Manual records work without one." />}
      </section>

      <Sheet open={!!disconnecting} onClose={() => setDisconnecting(null)} title="Disconnect this bank?">
        <p className="text-sm text-[var(--muted)]">KobIQ will stop syncing {disconnecting?.institution_name || "this account"}. Your manual records stay.</p>
        <div className="mt-4 flex gap-2"><Button variant="alt" onClick={() => setDisconnecting(null)}>Keep connected</Button>
          <Button variant="danger" loading={busy} onClick={async () => { if (disconnecting && await run(() => api(`/bank-connections/${disconnecting.id}/disconnect`, { method: "POST" }), "Bank disconnected")) { setViewing(""); setDisconnecting(null); void refresh("banks", "bank-tx"); } }}>Disconnect</Button></div>
      </Sheet>
    </div>
  );
}
