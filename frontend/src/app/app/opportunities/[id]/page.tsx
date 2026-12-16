"use client";
import { Flag } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState, type FormEvent } from "react";
import { useQuery } from "@tanstack/react-query";
import { Amount, Button, Card, ErrorState, Select, Sheet, Skeleton, StatusBadge, Input } from "@/components/ui";
import { api } from "@/lib/api";
import { categoryLabel, dateLabel } from "@/lib/labels";
import { useRun } from "@/lib/use-run";
import type { Opportunity } from "@/lib/types";

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return <div><dt className="text-sm font-bold text-[var(--ink)]">{label}</dt><dd className="mt-0.5 whitespace-pre-line text-sm text-[var(--muted)]">{children}</dd></div>;
}

export default function OpportunityDetail() {
  const { id } = useParams<{ id: string }>();
  const q = useQuery({ queryKey: ["opportunity", id], queryFn: () => api<Opportunity>(`/opportunities/${id}`), enabled: !!id });
  const { run, busy } = useRun();
  const [reporting, setReporting] = useState(false);
  const o = q.data;

  async function report(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    if (await run(() => api(`/opportunities/${id}/report`, { method: "POST", body: { reason: f.get("reason"), details: String(f.get("details") || "").trim() || undefined } }), "Thanks. A moderator will review this listing.")) setReporting(false);
  }

  return (
    <div className="grid gap-5">
      <Link href="/app/opportunities" className="text-sm font-bold text-[var(--brand)]">← All opportunities</Link>
      {q.isPending ? <Skeleton className="h-48" /> : q.isError ? <ErrorState title="Couldn't load this opportunity" message={q.error.message} onRetry={() => void q.refetch()} /> : o ? (
        <Card as="article">
          <div className="flex flex-wrap gap-2"><StatusBadge tone="info">{categoryLabel(o.category)}</StatusBadge><StatusBadge tone={o.organiser_verified ? "ok" : "neutral"}>{o.organiser_verified ? "Organiser verified by KobIQ" : "Organiser not verified"}</StatusBadge>{!o.is_open ? <StatusBadge tone="warn">Closed</StatusBadge> : null}</div>
          <h1 className="mt-3 text-2xl font-extrabold text-[var(--ink)]">{o.title}</h1>
          <p className="text-sm text-[var(--muted)]">Offered by {o.organiser}</p>
          <p className="mt-4 whitespace-pre-line text-sm text-[var(--ink)]">{o.description}</p>
          <dl className="mt-5 grid gap-4">
            <Row label="Who can take part">{o.eligibility}<span className="mt-1 block text-xs">KobIQ hasn&apos;t checked whether you qualify. Read the requirements before you apply.</span></Row>
            <Row label="How to take part">{o.participation_instructions}</Row>
            <Row label="Dates">{o.opens_on ? `Opens ${dateLabel(o.opens_on)}. ` : ""}{o.closes_on ? `Closes ${dateLabel(o.closes_on)}.` : "No closing date listed."}</Row>
            <Row label="Cost">{o.fee_amount ? <Amount value={o.fee_amount} size="sm" sensitive={false} /> : "No fee listed"}{o.financial_requirements ? ` · ${o.financial_requirements}` : ""}</Row>
            {o.verification_note ? <Row label="What KobIQ checked">{o.verification_note}</Row> : null}
          </dl>
          <p className="mt-5 rounded-lg bg-[var(--warn-soft)] px-3 py-2 text-sm text-[var(--warn)]">{o.notice}</p>
          <Button variant="alt" className="mt-4" onClick={() => setReporting(true)}><Flag className="size-4" aria-hidden />Report this listing</Button>
        </Card>
      ) : null}

      <Sheet open={reporting} onClose={() => setReporting(false)} title="Report this listing">
        <form onSubmit={report} className="grid gap-3">
          <Select label="What's wrong?" name="reason" required>
            <option value="scam">It looks like a scam</option><option value="misleading">It's misleading</option><option value="offensive">It's offensive</option><option value="unavailable">It's no longer available</option><option value="other">Something else</option>
          </Select>
          <Input label="Details (optional)" name="details" maxLength={500} />
          <Button type="submit" loading={busy}>Send report</Button>
        </form>
      </Sheet>
    </div>
  );
}
