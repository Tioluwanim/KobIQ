"use client";
import Link from "next/link";
import { GoalDetails } from "./goal-details";
import { useRef, useState, type FormEvent } from "react";
import { Amount, Button, Card, EmptyState, ErrorState, Input, ProgressBar, Select, SectionHeading, Sheet, Skeleton, StatusBadge } from "@/components/ui";
import { api } from "@/lib/api";
import { dateLabel, humanize } from "@/lib/labels";
import { usePlans, useRefreshAll } from "@/lib/queries";
import { useRun } from "@/lib/use-run";

export default function PlansPage() {
  const { run, busy } = useRun();
  const refresh = useRefreshAll();
  const plans = usePlans();
  const retries = useRef(new Map<string, { amount: FormDataEntryValue | null; key: string }>());
  const [cancelling, setCancelling] = useState("");
  const act = (id: string, verb: "pause" | "resume" | "complete" | "cancel", ok: string) =>
    run(() => api(`/savings/plans/${id}/${verb}`, { method: "POST" }), ok).then((done) => { if (done) void refresh("plans", "activity"); });

  async function create(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget; const f = new FormData(form);
    const ok = await run(() => api("/savings/plans", { name: f.get("name"), target_amount: f.get("target_amount"), target_date: f.get("target_date"), ...(f.get("planned_amount") ? { planned_amount: f.get("planned_amount"), cadence: f.get("cadence") } : {}) }), "Savings goal created");
    if (ok) { form.reset(); void refresh("plans"); }
  }
  async function contribute(id: string, e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget; const amount = new FormData(form).get("amount");
    const last = retries.current.get(id);
    const key = last && last.amount === amount ? last.key : crypto.randomUUID();
    retries.current.set(id, {amount, key});
    const ok = await run(() => api(`/savings/plans/${id}/contributions`, { method: "POST", body: { amount }, headers: { "Idempotency-Key": key } }), "Saving recorded");
    if (ok) { retries.current.delete(id); form.reset(); void refresh("plans", "activity"); }
  }

  return (
    <div className="grid gap-5">
      <header>
        <h1 className="text-2xl font-extrabold text-[var(--ink)] sm:text-3xl">Savings</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">Track what you&apos;ve set aside toward a goal. KobIQ doesn&apos;t hold or move your money. You record what you saved elsewhere.</p>
      </header>
      <Card>
        <SectionHeading title="New savings goal" />
        <form onSubmit={create} className="grid gap-3 sm:grid-cols-2">
          <Input label="Goal name" name="name" required className="sm:col-span-2" />
          <Input label="Target amount (NGN)" name="target_amount" type="number" inputMode="decimal" min="1" step="0.01" required />
          <Input label="Target date" name="target_date" type="date" required />
          <Input label="Amount you plan to save (optional)" name="planned_amount" type="number" inputMode="decimal" min="1" step="0.01" />
          <Select label="How often" name="cadence" defaultValue="monthly"><option value="daily">Daily</option><option value="weekly">Weekly</option><option value="monthly">Monthly</option></Select>
          <Button type="submit" loading={busy} className="sm:col-span-2">Create goal</Button>
        </form>
      </Card>
      {plans.isPending ? <Skeleton className="h-28" /> : plans.isError ? <ErrorState message={plans.error.message} onRetry={() => void plans.refetch()} />
        : plans.data.items.length ? (
          <ul className="grid gap-3">{plans.data.items.map((p) => (
            <li key={p.id}><Card as="article">
              <div className="flex items-start justify-between gap-3"><div><p className="font-extrabold text-[var(--ink)]">{p.name}</p><p className="text-sm text-[var(--muted)]">Target <Amount value={p.target_amount} size="sm" /> by {dateLabel(p.target_date)}</p></div><StatusBadge>{humanize(p.status)}</StatusBadge></div>
              <div className="mt-3"><ProgressBar label={`${p.name} progress`} value={Number(p.progress.percent_recorded)} /></div>
              <p className="mt-2 text-sm text-[var(--muted)]"><Amount value={p.progress.total_recorded} size="sm" /> recorded by you ({p.progress.percent_recorded}%). Remaining <Amount value={p.progress.remaining} size="sm" />. <Amount value={p.progress.payment_confirmed} size="sm" /> of that was confirmed through KobIQ payments.</p>
              <p className="mt-1 text-xs text-[var(--muted)]">{p.progress.days_left} days left{p.progress.needed_per_week ? <> · about <Amount value={p.progress.needed_per_week} size="sm" /> a week to stay on track</> : null}{p.progress.behind_by ? <> · behind by <Amount value={p.progress.behind_by} size="sm" /></> : null}</p>
              {["ACTIVE", "PAUSED"].includes(p.status.toUpperCase()) ? (
                <div className="mt-3 flex flex-wrap gap-2">
                  {p.status.toUpperCase() === "ACTIVE" ? <Button variant="alt" onClick={() => void act(p.id, "pause", "Goal paused")}>Pause</Button> : <Button variant="alt" onClick={() => void act(p.id, "resume", "Goal resumed")}>Resume</Button>}
                  <Button variant="alt" onClick={() => void act(p.id, "complete", "Goal marked complete")}>Mark complete</Button>
                  <Button variant="danger" onClick={() => setCancelling(p.id)}>Cancel goal</Button>
                </div>
              ) : null}
              <GoalDetails plan={p} />
              {p.status === 'ACTIVE' && <Link href="/app/opportunities" className="mt-3 inline-block text-sm font-semibold text-[var(--brand)]">Explore work and grants for your goals →</Link>}
              {p.status === "ACTIVE" && <form onSubmit={(e) => void contribute(p.id, e)} className="mt-3 flex flex-wrap items-end gap-2">
                <Input label="Amount you saved (NGN)" name="amount" type="number" inputMode="decimal" min="1" step="0.01" required className="min-w-40 flex-1" />
                <Button type="submit" variant="alt" loading={busy}>Record saving</Button>
              </form>}
            </Card></li>
          ))}</ul>
        ) : <EmptyState title="No savings goals yet" description="Create one above to start tracking progress." />}
      <Sheet open={!!cancelling} onClose={() => setCancelling("")} title="Cancel this goal?">
        <p className="text-sm text-[var(--muted)]">The goal stops being tracked. Savings you recorded stay in your history.</p>
        <div className="mt-4 flex gap-2"><Button variant="alt" onClick={() => setCancelling("")}>Keep goal</Button>
          <Button variant="danger" loading={busy} onClick={async () => { await act(cancelling, "cancel", "Goal cancelled"); setCancelling(""); }}>Cancel goal</Button></div>
      </Sheet>
    </div>
  );
}
