"use client";
import Link from "next/link";
import { useState } from "react";
import { Card, EmptyState, ErrorState, SearchField, Skeleton, StatusBadge } from "@/components/ui";
import { categoryLabel, dateLabel } from "@/lib/labels";
import { useOpportunities, useRecommended } from "@/lib/queries";
import { Button } from "@/components/ui";

export default function OpportunitiesPage() {
  const [q, setQ] = useState("");
  const [mode, setMode] = useState<"all" | "recommended">("all");
  const all = useOpportunities(q);
  const rec = useRecommended();
  const opps = mode === "all" ? all : rec;
  return (
    <div className="grid gap-5">
      <header>
        <h1 className="text-2xl font-extrabold text-[var(--ink)] sm:text-3xl">Opportunities</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">Published listings for students. KobIQ does not guarantee any organiser, so check requirements before you send money or personal details.</p>
      </header>
      <div role="group" aria-label="Show" className="flex gap-2">
        <Button variant={mode === "all" ? "main" : "alt"} aria-pressed={mode === "all"} onClick={() => setMode("all")}>All</Button>
        <Button variant={mode === "recommended" ? "main" : "alt"} aria-pressed={mode === "recommended"} onClick={() => setMode("recommended")}>Recommended</Button>
      </div>
      {mode === "recommended" ? <p className="text-sm text-[var(--muted)]">Ranked by how well listings fit your profile. KobIQ hasn&apos;t checked your eligibility for any of them.</p> : <SearchField label="Search opportunities" placeholder="Search opportunities" value={q} onChange={(e) => setQ(e.target.value)} />}
      {opps.isPending ? <div className="grid gap-3"><Skeleton className="h-24" /><Skeleton className="h-24" /></div>
        : opps.isError ? <ErrorState message={opps.error.message} onRetry={() => void opps.refetch()} />
        : opps.data.items.length ? (
          <ul className="grid gap-3">
            {opps.data.items.map((o) => (
              <li key={o.id}>
                <Link href={`/app/opportunities/${o.id}`} className="block">
                  <Card as="article" className="transition hover:border-[var(--brand)]">
                    <p className="font-extrabold text-[var(--ink)]">{o.title}</p>
                    <div className="mt-2 flex flex-wrap items-center gap-2">
                      <StatusBadge tone="info">{categoryLabel(o.category)}</StatusBadge>
                      <StatusBadge tone={o.organiser_verified ? "ok" : "neutral"}>{o.organiser_verified ? "Organiser verified by KobIQ" : "Organiser not verified"}</StatusBadge>
                    </div>
                    {o.closes_on ? <p className="mt-2 text-sm text-[var(--muted)]">Closes {dateLabel(o.closes_on)}</p> : null}
                  </Card>
                </Link>
              </li>
            ))}
          </ul>
        ) : <EmptyState title={q ? "No matches" : "No opportunities yet"} description={q ? "Try a different word or clear the search." : "Published opportunities will appear here."} />}
    </div>
  );
}
