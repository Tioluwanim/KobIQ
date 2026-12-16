"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { useQueryClient } from "@tanstack/react-query";
import { Amount, Button } from "@/components/ui";
import { api } from "@/lib/api";
import { useRun } from "@/lib/use-run";
import type { RefreshJob } from "@/lib/types";
import { Card, EmptyState, ErrorState, ProgressBar, SectionHeading, Skeleton, StatusBadge } from "@/components/ui";
import { dateTimeLabel, humanize } from "@/lib/labels";
import { useForecast, useTwin, useTwinHistory } from "@/lib/queries";

export default function TwinPage() {
  const twin = useTwin();
  const forecast = useForecast();
  const history = useTwinHistory();
  const qc = useQueryClient();
  const { run, busy } = useRun();
  const [job, setJob] = useState<RefreshJob | null>(null);
  const [polls, setPolls] = useState(0);
  const t = twin.data;

  // Poll the refresh job until it finishes; stop on any terminal status.
  useEffect(() => {
    if (!job || ["SUCCEEDED", "FAILED", "COMPLETED", "DONE"].includes(job.status.toUpperCase()) || polls >= 20) return;
    const timer = setTimeout(async () => {
      setPolls((n) => n + 1);
      try { setJob(await api<RefreshJob>(`/intelligence/twin/refresh/${job.job_id}`)); } catch { /* retried on next tick */ }
    }, 1500);
    return () => clearTimeout(timer);
  }, [job, polls]);
  useEffect(() => {
    if (job && ["SUCCEEDED", "COMPLETED", "DONE"].includes(job.status.toUpperCase())) {
      void Promise.all(["twin", "twin-history", "forecast"].map((k) => qc.invalidateQueries({ queryKey: [k] })));
    }
  }, [job, qc]);
  const stalled = polls >= 20;
  const refreshing = !!job && !stalled && !["SUCCEEDED", "FAILED", "COMPLETED", "DONE"].includes(job.status.toUpperCase());
  const conf = t?.uncertainty?.confidence;
  return (
    <div className="grid gap-5">
      <header>
        <h1 className="text-2xl font-extrabold text-[var(--ink)] sm:text-3xl">Your financial twin</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">A picture of your finances built from what you and your connected sources have told KobIQ. It uses fixed calculations on your records, not a trained model.</p>
        <Button variant="alt" className="mt-3" loading={busy || refreshing} onClick={() => void run(async () => { setPolls(0); setJob(await api<RefreshJob>("/intelligence/twin/refresh", { method: "POST" })); })}><RefreshCw className="size-4" aria-hidden />{refreshing ? "Refreshing…" : "Refresh twin"}</Button>
        {stalled ? <p role="status" className="mt-2 text-sm text-[var(--muted)]">The refresh is still queued. It will finish in the background; reload this page in a minute.</p> : null}
        {job?.status.toUpperCase() === "FAILED" ? <p role="alert" className="mt-2 text-sm text-[var(--danger)]">The refresh didn&apos;t finish. Try again in a moment.</p> : null}
      </header>

      {twin.isPending ? <div className="grid gap-3"><Skeleton className="h-28" /><Skeleton className="h-40" /></div>
        : twin.isError ? <ErrorState message={twin.error.message} onRetry={() => void twin.refetch()} />
        : !t?.data_quality?.has_any_data ? (
          <EmptyState title="Nothing to model yet" description="Add a balance and a few income, expense or commitment records. The twin only reflects data it can trace." action={<Link href="/app/money" className="btn btn-main">Add your records</Link>} />
        ) : (
          <>
            <Card>
              <SectionHeading title="How complete is this picture?" description={`Calculated ${dateTimeLabel(t.generated_at)}`} />
              <div className="grid gap-4">
                {([["Overall", conf?.overall], ["Your records", conf?.records], ["Balance", conf?.balance]] as const).map(([label, v]) => (
                  <div key={label}>
                    <div className="mb-1.5 flex items-center justify-between text-sm"><span className="font-semibold text-[var(--ink)]">{label}</span><StatusBadge tone={v === "high" ? "ok" : v === "medium" ? "info" : "warn"}>{humanize(v)}</StatusBadge></div>
                    <ProgressBar label={`${label} confidence`} value={v === "high" ? 100 : v === "medium" ? 60 : 25} />
                  </div>
                ))}
              </div>
            </Card>

            {t.uncertainty.missing_inputs.length ? (
              <Card>
                <SectionHeading title="What's missing" description="Adding these makes the twin more reliable." />
                <ul className="grid gap-2 text-sm text-[var(--ink)]">{t.uncertainty.missing_inputs.map((m) => <li key={m} className="rounded-lg bg-[var(--warn-soft)] px-3 py-2 text-[var(--warn)]">{humanize(m)}</li>)}</ul>
                <Link href="/app/money" className="mt-3 inline-block text-sm font-bold text-[var(--brand)]">Add data under Money</Link>
              </Card>
            ) : null}

            <Card>
              <SectionHeading title="Where the data comes from" />
              {t.provenance?.sources_used?.length ? (
                <ul className="divide-y divide-[var(--divider)]">
                  {t.provenance.sources_used.map((s) => (
                    <li key={s.source_id} className="flex items-center justify-between gap-3 py-2.5 text-sm">
                      <div><p className="font-semibold text-[var(--ink)]">{humanize(s.source_id.replaceAll(".", " "))}</p>{s.reason ? <p className="text-xs text-[var(--muted)]">{humanize(s.reason)}</p> : null}</div>
                      <StatusBadge tone={s.used === false ? "neutral" : "ok"}>{s.used === false ? "Not used" : "Used"}</StatusBadge>
                    </li>
                  ))}
                </ul>
              ) : <p className="text-sm text-[var(--muted)]">The backend did not list sources for this snapshot.</p>}
              <p className="mt-3 text-xs text-[var(--muted)]">{t.data_quality.bank_connected ? "A bank connection is contributing data. It may not be a complete ledger." : "No bank is connected. Everything here comes from figures you entered."}</p>
            </Card>

            <Card>
              <SectionHeading title="Next months: KobIQ payments" description="Forecast of confirmed payments made through KobIQ only. It is not your total spending." />
              {forecast.isPending ? <Skeleton className="h-20" /> : forecast.isError ? <p className="text-sm text-[var(--muted)]">A forecast isn&apos;t available right now: {forecast.error.message}</p>
                : forecast.data.predictions.every((p) => p.predicted_value === null) ? (
                  <p className="text-sm text-[var(--muted)]">Not enough confirmed KobIQ payments yet to forecast.{forecast.data.missing_information.length ? ` Missing: ${forecast.data.missing_information.map(humanize).join(", ")}.` : ""}</p>
                ) : (
                  <>
                    <ul className="divide-y divide-[var(--divider)]">{forecast.data.predictions.map((p) => (
                      <li key={p.period} className="flex items-center justify-between gap-3 py-2.5 text-sm"><span className="font-semibold text-[var(--ink)]">{p.period}</span><span className="text-right"><Amount value={p.predicted_value} size="sm" />{p.lower_bound && p.upper_bound ? <span className="block text-xs text-[var(--muted)]">Range <Amount value={p.lower_bound} size="sm" /> to <Amount value={p.upper_bound} size="sm" /></span> : null}</span></li>
                    ))}</ul>
                    <p className="mt-3 text-xs text-[var(--muted)]">{forecast.data.uncertainty}</p>
                    {forecast.data.assumptions.length ? <ul className="mt-2 list-disc pl-5 text-xs text-[var(--muted)]">{forecast.data.assumptions.map((a) => <li key={a}>{a}</li>)}</ul> : null}
                  </>
                )}
            </Card>

            {history.isError && <ErrorState message={history.error.message} onRetry={() => void history.refetch()} />}
            {history.data?.items.length ? (
              <Card>
                <SectionHeading title="Recent snapshots" />
                <ul className="divide-y divide-[var(--divider)] text-sm">{history.data.items.map((h) => <li key={h.id} className="flex justify-between py-2"><span className="text-[var(--ink)]">Version {h.snapshot_version}</span><span className="text-[var(--muted)]">{dateTimeLabel(h.as_of)}</span></li>)}</ul>
              </Card>
            ) : null}
          </>
        )}
    </div>
  );
}
