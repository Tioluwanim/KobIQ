"use client";
import { ShieldCheck } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Amount, Button, Card, EmptyState, Input, SectionHeading, Skeleton, StatusBadge } from "@/components/ui";
import { api, errorStatus } from "@/lib/api";
import { dateTimeLabel, humanize } from "@/lib/labels";
import { useGuardianHistory } from "@/lib/queries";
import { useQueryClient } from "@tanstack/react-query";
import { useRun } from "@/lib/use-run";
import type { Affordability, Guardian } from "@/lib/types";

export default function ProtectPage() {
  const { run, busy } = useRun();
  const history = useGuardianHistory();
  const qc = useQueryClient();
  const act = (id: string, verb: "acknowledge" | "resolve") => run(() => api(`/intelligence/guardian/assessments/${id}/${verb}`, { method: "POST" }), verb === "resolve" ? "Marked as resolved" : "Acknowledged").then((ok) => { if (ok) void qc.invalidateQueries({ queryKey: ["guardian-history"] }); });
  const [result, setResult] = useState<Affordability | null>(null);

  async function check(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setResult(null);
    const body = { amount: f.get("amount"), purchase_date: f.get("purchase_date") || undefined };
    await run(async () => {
      try {
        const g = await api<Guardian>("/intelligence/guardian/assess", { method: "POST", body });
        setResult({ verdict: g.decision, checked_until: "", lowest_balance: g.projected?.lowest_balance ?? null, lowest_on: g.projected?.lowest_on ?? null, buffer: g.projected?.buffer ?? null, missing: g.missing_information || [], warnings: [...(g.reasons || []), ...(g.warnings || [])] });
      } catch (error) {
        if (errorStatus(error) !== 404) throw error;
        setResult(await api<Affordability>("/finance/affordability", { method: "POST", body }));
      }
    });
  }

  return (
    <div className="grid gap-5">
      <header>
        <h1 className="text-2xl font-extrabold text-[var(--ink)] sm:text-3xl">Protect</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">Think before you spend. Guardian checks a purchase against your reported balance and upcoming commitments.</p>
      </header>

      <Card>
        <SectionHeading title="Can I afford this?" description="Assessment only. No money moves." />
        <form onSubmit={check} className="grid gap-3 sm:grid-cols-2">
          <Input label="Amount (NGN)" name="amount" type="number" inputMode="decimal" min="1" step="0.01" required />
          <Input label="Purchase date" name="purchase_date" type="date" hint="Optional. Defaults to today." />
          <Button type="submit" loading={busy} className="sm:col-span-2">Check this purchase</Button>
        </form>
      </Card>

      {result ? (
        <Card aria-live="polite">
          <div className="flex items-center gap-2"><ShieldCheck className="size-5 text-[var(--brand)]" aria-hidden /><h2 className="font-extrabold text-[var(--ink)]">Result</h2><StatusBadge tone="info">{humanize(result.verdict)}</StatusBadge></div>
          <dl className="mt-3 grid gap-2 text-sm">
            <div className="flex justify-between gap-3"><dt className="text-[var(--muted)]">Lowest projected balance</dt><dd><Amount value={result.lowest_balance} size="sm" /></dd></div>
            {result.lowest_on ? <div className="flex justify-between gap-3"><dt className="text-[var(--muted)]">On</dt><dd className="font-semibold">{result.lowest_on}</dd></div> : null}
            <div className="flex justify-between gap-3"><dt className="text-[var(--muted)]">Safety buffer</dt><dd><Amount value={result.buffer} size="sm" /></dd></div>
          </dl>
          {result.warnings?.length ? <ul className="mt-3 grid gap-2 text-sm">{result.warnings.map((w) => <li key={w} className="rounded-lg bg-[var(--warn-soft)] px-3 py-2 text-[var(--warn)]">{w}</li>)}</ul> : null}
          {result.missing?.length ? <p className="mt-3 text-sm text-[var(--muted)]">This result is limited because KobIQ doesn&apos;t have: {result.missing.join(", ")}.</p> : null}
        </Card>
      ) : null}
      <section>
        <SectionHeading title="Alerts and past assessments" description="Guardian flags unusual activity for review. It doesn't confirm fraud." />
        {history.isPending ? <Skeleton className="h-20" /> : history.isError ? <p className="text-sm text-[var(--muted)]">Couldn&apos;t load history: {history.error.message}</p>
          : history.data.items.length ? (
            <ul className="grid gap-3">{history.data.items.map((a) => {
              const label = ({ HIGH_RISK: "Unusual activity", MEDIUM_RISK: "Worth reviewing", NORMAL: "Looks typical", UNKNOWN: "Not enough data to judge" } as Record<string, string>)[a.classification] ?? humanize(a.classification);
              const tone = a.classification === "HIGH_RISK" ? "danger" : a.classification === "MEDIUM_RISK" ? "warn" : a.classification === "NORMAL" ? "ok" : "neutral";
              return (
                <li key={a.id}><Card as="article">
                  <div className="flex flex-wrap items-center justify-between gap-2"><StatusBadge tone={tone}>{label}</StatusBadge><span className="text-xs text-[var(--muted)]">{dateTimeLabel(a.assessed_at)}</span></div>
                  {a.result.explanation ? <p className="mt-2 text-sm text-[var(--ink)]">{a.result.explanation}</p> : null}
                  {a.result.suggested_next_step ? <p className="mt-1 text-sm text-[var(--muted)]"><span className="font-semibold text-[var(--ink)]">Next step:</span> {a.result.suggested_next_step}</p> : null}
                  {a.result.limitations?.length ? <ul className="mt-2 list-disc pl-5 text-xs text-[var(--muted)]">{a.result.limitations.map((l) => <li key={l}>{l}</li>)}</ul> : null}
                  <div className="mt-3 flex flex-wrap gap-2">
                    {!a.acknowledged_at ? <Button variant="alt" onClick={() => void act(a.id, "acknowledge")}>Acknowledge</Button> : <StatusBadge tone="info">Acknowledged</StatusBadge>}
                    {!a.resolved_at ? <Button variant="alt" onClick={() => void act(a.id, "resolve")}>Mark resolved</Button> : <StatusBadge tone="ok">Resolved</StatusBadge>}
                  </div>
                </Card></li>
              );
            })}</ul>
          ) : <EmptyState title="Nothing flagged" description="When Guardian assesses an event or a purchase check, it's listed here." />}
      </section>
    </div>
  );
}
