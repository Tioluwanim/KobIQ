"use client";
import { FlaskConical } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Amount, Button, Card, Input, SectionHeading, StatusBadge } from "@/components/ui";
import { api } from "@/lib/api";
import { dateTimeLabel } from "@/lib/labels";
import { useSimulationHistory } from "@/lib/queries";
import { useQueryClient } from "@tanstack/react-query";
import { useRun } from "@/lib/use-run";
import type { Simulation } from "@/lib/types";

export default function SimulatePage() {
  const { run, busy } = useRun();
  const hist = useSimulationHistory();
  const qc = useQueryClient();
  const [res, setRes] = useState<Simulation | null>(null);
  async function go(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const amount = String(f.get("amount") || "").trim(); const name = String(f.get("name") || "Simulation");
    await run(async () => {
      setRes(await api<Simulation>("/intelligence/simulation/run", { method: "POST", body: { name, horizon_days: 30, changes: amount ? [{ type: "one_off_expense", name, amount, date: new Date().toISOString().slice(0, 10) }] : [] } }));
      void qc.invalidateQueries({ queryKey: ["simulation-history"] });
    });
  }
  return (
    <div className="grid gap-5">
      <header>
        <h1 className="text-2xl font-extrabold text-[var(--ink)] sm:text-3xl">Simulation</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">Try a what-if on a copy of your records. Nothing real changes, and the result is an estimate, not a forecast or a promise.</p>
      </header>
      <Card>
        <SectionHeading title="What if I spend…" />
        <form onSubmit={go} className="grid gap-3 sm:grid-cols-2">
          <Input label="Scenario name" name="name" defaultValue="One-off expense impact" />
          <Input label="One-off expense (NGN)" name="amount" type="number" inputMode="decimal" min="1" step="0.01" hint="Leave empty to see your baseline." />
          <Button type="submit" loading={busy} className="sm:col-span-2">Run simulation</Button>
        </form>
      </Card>
      {res ? (
        <Card aria-live="polite">
          <div className="flex items-center gap-2"><FlaskConical className="size-5 text-[var(--brand)]" aria-hidden /><h2 className="font-extrabold text-[var(--ink)]">{res.name}</h2><StatusBadge tone="info">Hypothetical</StatusBadge></div>
          <dl className="mt-3 grid gap-2 text-sm">
            <div className="flex justify-between"><dt className="text-[var(--muted)]">Baseline monthly net</dt><dd><Amount value={res.baseline.monthly_projection.net} size="sm" /></dd></div>
            <div className="flex justify-between"><dt className="text-[var(--muted)]">Simulated monthly net</dt><dd><Amount value={res.simulated.monthly_projection.net} size="sm" /></dd></div>
            <div className="flex justify-between"><dt className="text-[var(--muted)]">Difference</dt><dd><Amount value={res.comparison.monthly_net_delta} size="sm" /></dd></div>
          </dl>
          {res.assumptions?.length ? <><h3 className="mt-4 text-sm font-bold text-[var(--ink)]">Assumptions</h3><ul className="mt-1 list-disc pl-5 text-sm text-[var(--muted)]">{res.assumptions.map((a) => <li key={a}>{a}</li>)}</ul></> : null}
          {res.notes?.length ? <ul className="mt-3 list-disc pl-5 text-sm text-[var(--muted)]">{res.notes.map((a) => <li key={a}>{a}</li>)}</ul> : null}
          <p className="mt-3 text-xs text-[var(--muted)]">No real records were modified.</p>
        </Card>
      ) : null}
      {hist.data?.items.length ? (
        <Card>
          <SectionHeading title="Earlier simulations" />
          <ul className="divide-y divide-[var(--divider)] text-sm">{hist.data.items.map((h) => <li key={h.simulation_id} className="flex justify-between gap-3 py-2"><span className="truncate font-semibold text-[var(--ink)]">{h.name}</span><span className="shrink-0 text-[var(--muted)]">{dateTimeLabel(h.created_at)}</span></li>)}</ul>
        </Card>
      ) : null}
    </div>
  );
}
