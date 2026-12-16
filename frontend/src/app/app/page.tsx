"use client";
import { ArrowUpRight, ChevronRight } from "lucide-react";
import Link from "next/link";
import { Amount, ButtonLink, Card, ProgressBar, EmptyState, ErrorState, SectionHeading, Skeleton, StatusBadge } from "@/components/ui";
import { secondaryNav } from "@/components/shell/nav";
import { dateLabel, dateTimeLabel, humanize, verificationLabel } from "@/lib/labels";
import { useActivity, useBalance, useGuardianHistory, useMe, usePlans, useRecommended, useRecords, useSummary, useTwin, useUpcoming } from "@/lib/queries";

function greeting() {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
}

export default function Home() {
  const me = useMe();
  const balance = useBalance();
  const summary = useSummary();
  const upcoming = useUpcoming();
  const twin = useTwin();
  const activity = useActivity();
  const records = useRecords();
  const plans = usePlans();
  const rec = useRecommended();
  const guardian = useGuardianHistory();
  const toReview = (guardian.data?.items ?? []).filter((a) => !a.resolved_at && (a.classification === "HIGH_RISK" || a.classification === "MEDIUM_RISK"));
  const activePlan = plans.data?.items.find((p) => p.status.toUpperCase() === "ACTIVE");

  const next = upcoming.data?.items?.[0];
  const missing = summary.data?.summary.missing ?? [];
  const noData = !balance.isPending && !records.isPending && !plans.isPending && !balance.data && !records.data?.items.length && !plans.data?.items.length;
  const today = new Date().toLocaleDateString("en-NG", { weekday: "long", day: "numeric", month: "long" });

  return (
    <div className="grid gap-5">
      <header>
        <p className="text-sm text-[var(--muted)]">{today}</p>
        <h1 className="text-2xl font-extrabold text-[var(--ink)] sm:text-3xl">{greeting()}, {me.data?.first_name}</h1>
      </header>

      <nav aria-label="Money actions" className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {secondaryNav.filter(i => ['/app/banks','/app/plans','/app/pay','/app/money'].includes(i.href)).map(i => (
          <Link key={i.href} href={i.href} className="flex min-h-16 items-center gap-2 rounded-xl bg-[var(--ink)] p-3 text-sm font-semibold text-[var(--paper)]">
            <i.icon aria-hidden className="size-5 shrink-0 text-[var(--node)]" />{i.href === '/app/pay' && process.env.NEXT_PUBLIC_NOVAC_RECEIVING_ENABLED === 'true' ? 'Pay & receive' : i.label}
          </Link>
        ))}
      </nav>
      {noData ? (
        <Card>
          <h2 className="text-lg font-extrabold text-[var(--ink)]">Start with what you know</h2>
          <p className="mt-1 text-sm text-[var(--muted)]">KobIQ only shows figures it can trace to you. Add your balance and a few regular amounts and this page fills in. A bank connection is optional.</p>
          <div className="mt-4 flex flex-wrap gap-2">
            <ButtonLink href="/app/money">Add balance and records</ButtonLink>
            <ButtonLink href="/app/banks" variant="alt">Connect a bank (optional)</ButtonLink>
          </div>
        </Card>
      ) : null}

      <Card aria-labelledby="snap">
        <h2 id="snap" className="text-sm font-bold text-[var(--muted)]">Balance you reported</h2>
        {balance.isPending ? <Skeleton className="mt-2 h-9 w-40" /> : balance.isError ? <ErrorState message={balance.error.message} onRetry={() => void balance.refetch()} /> : (
          <>
            <div className="mt-1"><Amount value={balance.data?.amount} size="xl" /></div>
            <p className="mt-1 text-xs text-[var(--muted)]">
              {balance.data ? `As of ${dateLabel(balance.data.as_of)} · ${verificationLabel(balance.data.verification_status)}` : "Not set yet. Add it under Money."}
            </p>
          </>
        )}
        <dl className="mt-4 grid grid-cols-2 gap-3 border-t border-[var(--divider)] pt-4">
          <div>
            <dt className="text-xs font-semibold text-[var(--muted)]">Monthly net · your records</dt>
            <dd className="mt-0.5">{summary.isPending ? <Skeleton className="h-6 w-24" /> : <Amount value={summary.data?.summary.net} />}</dd>
            {missing.length ? <p className="mt-0.5 text-xs text-[var(--warn)]">Missing: {missing.join(", ")}</p> : null}
          </div>
          <div>
            <dt className="text-xs font-semibold text-[var(--muted)]">Next commitment</dt>
            <dd className="mt-0.5 truncate font-bold text-[var(--ink)]">{upcoming.isPending ? <Skeleton className="h-6 w-28" /> : upcoming.isError ? "Unavailable" : next ? next.name : "None upcoming"}</dd>
            {next ? <p className="text-xs text-[var(--muted)]">{dateLabel(next.due)} · <Amount value={next.amount} size="sm" />{next.estimated ? " (estimate)" : ""}</p> : null}
          </div>
        </dl>
      </Card>

      {toReview.length ? (
        <Link href="/app/protect" role="status" className="flex items-center justify-between gap-3 rounded-[var(--radius-card)] border border-[var(--warn)]/40 bg-[var(--warn-soft)] p-4">
          <div><p className="font-extrabold text-[var(--ink)]">{toReview.length} {toReview.length === 1 ? "item needs" : "items need"} your review</p><p className="text-sm text-[var(--muted)]">Guardian flagged unusual activity. It isn&apos;t confirmed fraud.</p></div>
          <ChevronRight className="size-5 shrink-0 text-[var(--warn)]" aria-hidden />
        </Link>
      ) : null}

      <div className="grid gap-5 sm:grid-cols-2">
        <Link href="/app/protect" className="group rounded-[var(--radius-card)] border border-[var(--line)] bg-[var(--paper)] p-5 shadow-[var(--shadow-sm)] transition hover:border-[var(--brand)]">
          <p className="font-extrabold text-[var(--ink)]">Can you afford it?</p>
          <p className="mt-1 text-sm text-[var(--muted)]">Check a purchase against your balance and commitments. Nothing is charged.</p>
          <span className="mt-3 inline-flex items-center gap-1 text-sm font-bold text-[var(--brand)]">Check a purchase <ArrowUpRight className="size-4 transition group-hover:translate-x-0.5 group-hover:-translate-y-0.5 motion-reduce:transform-none" aria-hidden /></span>
        </Link>
        <Link href="/app/twin" className="group rounded-[var(--radius-card)] border border-[var(--line)] bg-[var(--paper)] p-5 shadow-[var(--shadow-sm)] transition hover:border-[var(--brand)]">
          <p className="font-extrabold text-[var(--ink)]">Your financial twin</p>
          <p className="mt-1 text-sm text-[var(--muted)]">
            {twin.isPending ? "Loading..." : twin.data?.uncertainty?.confidence?.overall ? `Confidence in your picture: ${humanize(twin.data.uncertainty.confidence.overall)}.` : "See what KobIQ knows and what it is missing."}
          </p>
          <span className="mt-3 inline-flex items-center gap-1 text-sm font-bold text-[var(--brand)]">Open twin <ChevronRight className="size-4" aria-hidden /></span>
        </Link>
      </div>

      {activePlan ? (
        <Card aria-labelledby="goal">
          <div className="flex items-start justify-between gap-3"><div><h2 id="goal" className="text-sm font-bold text-[var(--muted)]">Savings goal</h2><p className="font-extrabold text-[var(--ink)]">{activePlan.name}</p></div><Link href="/app/plans" className="text-sm font-bold text-[var(--brand)]">Open</Link></div>
          <div className="mt-3"><ProgressBar label={`${activePlan.name} progress`} value={Number(activePlan.progress.percent_recorded)} /></div>
          <p className="mt-2 text-sm text-[var(--muted)]"><Amount value={activePlan.progress.total_recorded} size="sm" /> recorded of <Amount value={activePlan.target_amount} size="sm" />. Tracked by you; KobIQ doesn&apos;t hold this money.</p>
        </Card>
      ) : null}

      {rec.data?.items.length ? (
        <section aria-labelledby="forme">
          <SectionHeading title="Opportunities for you" description="Listings that fit your profile. Check the requirements yourself." action={<Link href="/app/opportunities" className="text-sm font-bold text-[var(--brand)]">See all</Link>} />
          <Card className="p-0 sm:p-0"><ul className="divide-y divide-[var(--divider)]">{rec.data.items.slice(0, 2).map((o) => (
            <li key={o.id}><Link href={`/app/opportunities/${o.id}`} className="flex items-center justify-between gap-3 p-4 hover:bg-[var(--soft)]"><div className="min-w-0"><p className="truncate text-sm font-semibold text-[var(--ink)]">{o.title}</p><p className="text-xs text-[var(--muted)]">{o.closes_on ? `Closes ${dateLabel(o.closes_on)}` : "No closing date listed"}</p></div><ChevronRight className="size-4 shrink-0 text-[var(--muted)]" aria-hidden /></Link></li>
          ))}</ul></Card>
        </section>
      ) : null}

      <section aria-labelledby="recent">
        <SectionHeading title="Recent activity" action={<Link href="/app/activity" className="text-sm font-bold text-[var(--brand)]">See all</Link>} />
        <Card className="p-0 sm:p-0">
          {activity.isPending ? <div className="grid gap-3 p-4"><Skeleton className="h-10" /><Skeleton className="h-10" /></div>
            : activity.isError ? <div className="p-4"><ErrorState message={activity.error.message} onRetry={() => void activity.refetch()} /></div>
            : activity.data?.items.length ? (
              <ul className="divide-y divide-[var(--divider)]">
                {activity.data.items.slice(0, 3).map((a) => (
                  <li key={a.event_id} className="flex items-center justify-between gap-3 p-4">
                    <div className="min-w-0"><p className="truncate text-sm font-semibold text-[var(--ink)]">{a.description}</p><p className="text-xs text-[var(--muted)]">{humanize(a.source)}{a.bank_observed && " + Mono"} · {dateTimeLabel(a.timestamp)}</p></div>
                    <div className="text-right">{a.direction === "CREDIT" ? "+ " : a.direction === "DEBIT" ? "− " : ""}{a.amount ? <Amount value={a.amount} size="sm" /> : null}<div className="mt-0.5"><StatusBadge>{humanize(a.status)}</StatusBadge></div></div>
                  </li>
                ))}
              </ul>
            ) : <div className="p-4"><EmptyState title="No activity yet" description="Payments, savings records and other account events appear here." /></div>}
        </Card>
      </section>

      <section aria-labelledby="more">
        <SectionHeading title="More" />
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          {secondaryNav.filter((i) => ["/app/simulate", "/app/settings"].includes(i.href)).map((i) => (
            <Link key={i.href} href={i.href} className="flex min-h-14 items-center gap-3 rounded-xl border border-[var(--line)] bg-[var(--paper)] px-4 text-sm font-bold text-[var(--ink)] transition hover:border-[var(--brand)]">
              <i.icon className="size-5 text-[var(--brand)]" aria-hidden />{i.label}
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
