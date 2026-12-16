"use client";
import { useState, type FormEvent } from "react";
import { Amount, BreakdownBars, Button, Card, EmptyState, ErrorState, Input, SectionHeading, Select, Sheet, Skeleton, StatusBadge } from "@/components/ui";
import { api } from "@/lib/api";
import { dateLabel, frequencyLabel, humanize, verificationLabel } from "@/lib/labels";
import { useBalance, usePreferences, useRecords, useRefreshAll, useSummary } from "@/lib/queries";
import { useRun } from "@/lib/use-run";
import type { FinanceRecord } from "@/lib/types";

export default function MoneyPage() {
  const { run, busy } = useRun();
  const refresh = useRefreshAll();
  const balance = useBalance(); const prefs = usePreferences(); const records = useRecords(); const summary = useSummary();
  const [editing, setEditing] = useState<FinanceRecord | null>(null);
  const [deleting, setDeleting] = useState<FinanceRecord | null>(null);
  const [amount, setAmount] = useState("");
  const s = summary.data?.summary;

  const submit = (path: string, body: (f: FormData) => unknown, ok: string, method?: "PUT") => async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget; const f = new FormData(form);
    if (await run(() => api(path, method ? { method, body: body(f) } : body(f)), ok)) { if (!method) form.reset(); void refresh(); }
  };

  return (
    <div className="grid gap-5">
      <header>
        <h1 className="text-2xl font-extrabold text-[var(--ink)] sm:text-3xl">Money</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">What you tell KobIQ lives here. Everything below is reported by you unless it says otherwise, and KobIQ doesn&apos;t treat it as bank-verified.</p>
      </header>

      <Card>
        <SectionHeading title="This month" description={summary.data?.month} />
        {summary.isPending ? <Skeleton className="h-16" /> : summary.isError ? <ErrorState message={summary.error.message} onRetry={() => void summary.refetch()} /> : (
          <>
            <BreakdownBars items={[{ label: "Income", value: s?.income.amount, tone: "ok" }, { label: "Expenses", value: s?.expenses.amount, tone: "warn" }, { label: "Commitments", value: s?.commitments.amount, tone: "brand" }]} />
            <p className="mt-4 flex items-baseline justify-between border-t border-[var(--divider)] pt-3 text-sm"><span className="font-semibold text-[var(--ink)]">Net this month</span><Amount value={s?.net} /></p>
            {s?.missing?.length ? <p className="mt-3 rounded-lg bg-[var(--warn-soft)] px-3 py-2 text-sm text-[var(--warn)]">Missing: {s.missing.join(", ")}. Unknown stays unknown; it isn&apos;t counted as zero.</p> : null}
          </>
        )}
      </Card>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <SectionHeading title="Balance" description="Used by affordability checks." />
          <form onSubmit={submit("/finance/balance", (f) => ({ amount: f.get("amount"), as_of: f.get("as_of") || undefined, verification_status: "USER_REPORTED" }), "Balance saved")} className="grid gap-3">
            <Input label="Current balance (NGN)" name="amount" type="number" inputMode="decimal" min="0" step="0.01" required />
            <Input label="As of" name="as_of" type="date" hint="Optional. Defaults to today." />
            <Button type="submit" loading={busy}>Save balance</Button>
          </form>
          <p className="mt-3 text-sm text-[var(--muted)]">{balance.data ? `Currently ${balance.data.amount} as of ${dateLabel(balance.data.as_of)} (${verificationLabel(balance.data.verification_status)}).` : "No balance recorded yet."}</p>
        </Card>

        <Card>
          <SectionHeading title="Preferences" description="A safety buffer, and categories you truly have none of." />
          <form key={prefs.dataUpdatedAt} onSubmit={submit("/finance/preferences", (f) => ({ minimum_buffer: String(f.get("minimum_buffer") || "").trim() || null, declared_none: ["income", "expense", "commitment"].filter((k) => f.get(`none_${k}`) === "on") }), "Preferences saved", "PUT")} className="grid gap-3">
            <Input label="Minimum buffer (NGN)" name="minimum_buffer" type="number" inputMode="decimal" min="0" step="0.01" defaultValue={prefs.data?.minimum_buffer ?? ""} />
            <fieldset className="grid gap-2 text-sm">
              <legend className="mb-1 font-semibold text-[var(--ink)]">I have no…</legend>
              {(["income", "expense", "commitment"] as const).map((k) => (
                <label key={k} className="flex min-h-11 items-center gap-3"><input type="checkbox" name={`none_${k}`} defaultChecked={prefs.data?.declared_none?.includes(k) || false} className="size-5 accent-[var(--brand)]" />{humanize(k)} records</label>
              ))}
            </fieldset>
            <Button type="submit" variant="alt" loading={busy}>Save preferences</Button>
          </form>
        </Card>
      </div>

      <Card>
        <SectionHeading title="Add a record" />
        <form onSubmit={submit("/finance/records", (f) => ({ kind: f.get("kind"), name: f.get("name"), category: f.get("category"), amount: f.get("amount"), frequency: f.get("frequency"), start_date: f.get("start_date"), verification_status: "USER_REPORTED" }), "Record saved")} className="grid gap-3 sm:grid-cols-2">
          <Select label="Type" name="kind" required><option value="income">Income</option><option value="expense">Expense</option><option value="commitment">Commitment</option></Select>
          <Input label="Name" name="name" required />
          <Input label="Category" name="category" required pattern="[A-Za-z][A-Za-z _\-]{0,31}" hint="Letters only, e.g. allowance, transport." />
          <Input label="Amount (NGN)" name="amount" type="number" inputMode="decimal" min="0.01" step="0.01" required />
          <Select label="How often" name="frequency" required><option value="one_off">One-off</option><option value="daily">Daily</option><option value="weekly">Weekly</option><option value="monthly">Monthly</option><option value="yearly">Yearly</option></Select>
          <Input label="Start date" name="start_date" type="date" required />
          <Button type="submit" loading={busy} className="sm:col-span-2">Save record</Button>
        </form>
      </Card>

      <section>
        <SectionHeading title="Your records" />
        {records.isPending ? <Skeleton className="h-24" /> : records.isError ? <ErrorState message={records.error.message} onRetry={() => void records.refetch()} />
          : records.data.items.length ? (
            <ul className="grid gap-3">{records.data.items.map((r) => (
              <li key={r.id}><Card as="article">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0"><p className="font-extrabold text-[var(--ink)]">{r.name}</p><p className="text-sm text-[var(--muted)]">{humanize(r.kind)} · {humanize(r.category)} · {frequencyLabel(r.frequency)}</p>
                    <div className="mt-1.5 flex flex-wrap gap-2"><StatusBadge>{verificationLabel(r.verification_status)}</StatusBadge><span className="text-xs text-[var(--muted)]">Confirmed {dateLabel(r.confirmed_at)}</span></div></div>
                  <Amount value={r.amount} />
                </div>
                <div className="mt-3 flex flex-wrap gap-2">
                  <Button variant="alt" onClick={() => run(() => api(`/finance/records/${r.id}/confirm`, { method: "POST" }), "Marked as still accurate").then((ok) => { if (ok) void refresh(); })}>Still accurate</Button>
                  <Button variant="alt" onClick={() => { setAmount(r.amount); setEditing(r); }}>Edit amount</Button>
                  <Button variant="danger" onClick={() => setDeleting(r)}>Delete</Button>
                </div>
              </Card></li>
            ))}</ul>
          ) : <EmptyState title="No records yet" description="Add income, expenses and commitments to power your summary and affordability checks." />}
      </section>

      <Sheet open={!!editing} onClose={() => setEditing(null)} title="Edit amount">
        <form className="grid gap-3" onSubmit={async (e) => { e.preventDefault(); if (editing && await run(() => api(`/finance/records/${editing.id}`, { method: "PATCH", body: { amount } }), "Amount updated")) { setEditing(null); void refresh(); } }}>
          <p className="text-sm text-[var(--muted)]">{editing?.name}</p>
          <Input label="New amount (NGN)" type="number" inputMode="decimal" min="0.01" step="0.01" required value={amount} onChange={(e) => setAmount(e.target.value)} />
          <Button type="submit" loading={busy}>Save amount</Button>
        </form>
      </Sheet>
      <Sheet open={!!deleting} onClose={() => setDeleting(null)} title="Delete this record?">
        <p className="text-sm text-[var(--muted)]">&ldquo;{deleting?.name}&rdquo; will be removed from your summary and checks.</p>
        <div className="mt-4 flex gap-2"><Button variant="alt" onClick={() => setDeleting(null)}>Keep it</Button>
          <Button variant="danger" loading={busy} onClick={async () => { if (deleting && await run(() => api(`/finance/records/${deleting.id}`, { method: "DELETE" }), "Record deleted")) { setDeleting(null); void refresh(); } }}>Delete record</Button></div>
      </Sheet>
    </div>
  );
}
