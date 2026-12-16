"use client";
import Link from 'next/link';
import { useDeferredValue, useState } from 'react';
import { Amount, Button, Card, EmptyState, ErrorState, SearchField, Select, Skeleton, StatusBadge } from '@/components/ui';
import { dateTimeLabel, humanize, paymentStatus } from '@/lib/labels';
import { useActivity } from '@/lib/queries';
import type { Activity } from '@/lib/types';

function destination(a: Activity) {
  switch (a.source) {
    case 'NOVAC': return `/app/payments/complete?order_id=${a.event_id}`;
    case 'MONO': return '/app/banks';
    case 'SAVINGS': return '/app/plans';
    default: return '/app/money';
  }
}

export default function ActivityPage() {
  const [query, setQuery] = useState('');
  const [source, setSource] = useState('');
  const [offset, setOffset] = useState(0);
  const q = useDeferredValue(query);
  const activity = useActivity(q, source, offset);
  return <div className="grid min-w-0 gap-5">
    <header>
      <h1 className="text-2xl font-extrabold text-[var(--ink)] sm:text-3xl">Activity</h1>
      <p className="mt-1 text-sm text-[var(--muted)]">A timeline, not a balance. Bank imports, plans and payment orders can describe the same money. Only exact matches are grouped.</p>
      <div className="mt-3 flex flex-wrap gap-4 text-sm font-bold text-[var(--brand)]">
        <Link href="/app/twin">See your Financial Twin →</Link><Link href="/app/protect">Review alerts →</Link>
      </div>
    </header>
    <div className="grid items-end gap-3 sm:grid-cols-[1fr_14rem]">
      <SearchField label="Search activity" placeholder="Description, reference or status" maxLength={100} value={query} onChange={e => { setQuery(e.target.value); setOffset(0); }} />
      <Select label="Source" value={source} onChange={e => { setSource(e.target.value); setOffset(0); }}>
        <option value="">All sources</option><option value="MONO">Bank imports</option><option value="NOVAC">Novac orders</option>
        <option value="SAVINGS">Savings</option><option value="RECORD">Financial records</option><option value="SNAPSHOT">Reported balances</option>
      </Select>
    </div>
    {activity.isPending ? <Skeleton className="h-32" /> : activity.isError ? <ErrorState message={activity.error.message} onRetry={() => void activity.refetch()} /> : <>
      {activity.data.items.length ? <Card className="p-0 sm:p-0"><ul className="divide-y divide-[var(--divider)]">
        {activity.data.items.map(a => {
          const status = a.source === 'NOVAC' ? paymentStatus(a.status) : null;
          return <li key={`${a.source}:${a.event_id}`}><Link href={destination(a)} className="flex flex-wrap justify-between gap-3 p-4 hover:bg-[var(--soft)]">
            <div className="min-w-0 flex-1 basis-40 [overflow-wrap:anywhere]">
              <p className="text-xs text-[var(--muted)]">{humanize(a.source)}{a.bank_observed && ' + Mono'} · {humanize(a.event_type)}</p>
              <p className="font-semibold">{a.description}</p>
              <p className="text-xs text-[var(--muted)]">{dateTimeLabel(a.timestamp)}</p>
              {a.related_reference && <p className="mt-1 font-mono text-xs">{a.related_reference}</p>}
            </div>
            <div className="text-right">{a.amount && <>{a.direction === 'CREDIT' ? '+ ' : a.direction === 'DEBIT' ? '− ' : ''}<Amount value={a.amount} size="sm" /></>}
              <div className="mt-1"><StatusBadge tone={status?.tone}>{status?.label ?? humanize(a.status)}</StatusBadge></div>
            </div>
          </Link></li>;
        })}
      </ul></Card> : <EmptyState title={q || source ? 'No matches' : 'No activity yet'} description={q || source ? 'Try a different search or source.' : 'Start by adding your financial records or connecting a bank.'} />}
      <div className="flex items-center justify-between gap-2">
        {offset > 0 && <Button variant="alt" onClick={() => setOffset(offset - activity.data.limit)}>Previous</Button>}
        <span role="status" className="text-sm">{activity.data.total} events</span>
        {offset + activity.data.limit < activity.data.total && <Button variant="alt" onClick={() => setOffset(offset + activity.data.limit)}>Next</Button>}
      </div>
    </>}
  </div>;
}
