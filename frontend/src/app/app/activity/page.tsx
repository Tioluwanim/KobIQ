"use client";
import { Card, EmptyState, ErrorState, SearchField, Skeleton, StatusBadge, Amount } from "@/components/ui";
import { useMemo, useState } from "react";
import { dateLabel, dateTimeLabel, humanize } from "@/lib/labels";
import { useActivity } from "@/lib/queries";

export default function ActivityPage() {
  const activity = useActivity();
  const [q, setQ] = useState("");
  const groups = useMemo(() => {
    const items = (activity.data?.items ?? []).filter((a) => `${a.description} ${a.event_type} ${a.status}`.toLowerCase().includes(q.toLowerCase()));
    const map = new Map<string, typeof items>();
    for (const a of items) { const k = dateLabel(a.timestamp); map.set(k, [...(map.get(k) ?? []), a]); }
    return [...map.entries()];
  }, [activity.data, q]);

  return (
    <div className="grid gap-5">
      <header>
        <h1 className="text-2xl font-extrabold text-[var(--ink)] sm:text-3xl">Activity</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">Payments, savings records and other account events, newest first.</p>
      </header>
      <SearchField label="Search activity" placeholder="Search activity" value={q} onChange={(e) => setQ(e.target.value)} />
      {activity.isPending ? <div className="grid gap-3"><Skeleton className="h-16" /><Skeleton className="h-16" /></div>
        : activity.isError ? <ErrorState message={activity.error.message} onRetry={() => void activity.refetch()} />
        : groups.length ? groups.map(([day, items]) => (
          <section key={day} aria-label={day}>
            <h2 className="mb-2 text-sm font-bold text-[var(--muted)]">{day}</h2>
            <Card className="p-0 sm:p-0"><ul className="divide-y divide-[var(--divider)]">
              {items.map((a) => (
                <li key={a.event_id} className="flex items-start justify-between gap-3 p-4">
                  <div className="min-w-0"><p className="text-xs text-[var(--muted)]">{humanize(a.event_type)}</p><p className="text-sm font-semibold text-[var(--ink)]">{a.description}</p><p className="text-xs text-[var(--muted)]">{dateTimeLabel(a.timestamp)}</p></div>
                  <div className="shrink-0 text-right">{a.amount ? <Amount value={a.amount} size="sm" /> : null}<div className="mt-1"><StatusBadge>{humanize(a.status)}</StatusBadge></div></div>
                </li>
              ))}
            </ul></Card>
          </section>
        )) : <EmptyState title={q ? "No matches" : "No activity yet"} description={q ? "Try a different search." : "Events appear here as you pay, save and connect accounts."} />}
    </div>
  );
}
