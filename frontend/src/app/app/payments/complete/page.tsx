"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { Amount, Button, Card, ErrorState, Skeleton, StatusBadge } from "@/components/ui";
import { useRefreshAll } from "@/lib/queries";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { dateTimeLabel, paymentStatus } from "@/lib/labels";
import type { Payment } from "@/lib/types";

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function Content() {
  const refresh = useRefreshAll();
  const params = useSearchParams();
  const ref = params.get("order_id") || params.get("transactionReference") || params.get("transaction_reference") || params.get("reference") || "";
  const { data: payment, error, isFetching: busy, refetch } = useQuery({
    queryKey: ["payment-status", ref],
    enabled: !!ref,
    retry: false,
    refetchInterval: query => query.state.data?.status === 'PENDING' && query.state.dataUpdateCount < 4 ? 12000 : false,
    refetchOnWindowFocus: false,
    queryFn: async () => {
      const path = UUID.test(ref) ? `/payments/${ref}` : `/payments/by-reference/${encodeURIComponent(ref)}`;
      const order = await api<Payment>(path);
      // Uninitiated orders have no Novac reference and cannot be verified.
      if (!order.provider_reference || ["REVERSED", "REFUNDED"].includes(order.status)) return order;
      const verified = await api<Payment>(`/payments/${order.id}/verify`, { method: "POST" });
      if (verified.status !== order.status) void refresh('payments');
      return verified;
    },
  });
  const expired = payment?.status === 'CREATED' && payment.expires_at && Date.parse(payment.expires_at) <= Date.now();
  const st = expired ? { label: 'Expired', tone: 'warn' as const, detail: 'This uninitiated order has expired. Start a new order from Pay.' } : payment ? paymentStatus(payment.status) : null;

  return (
    <div className="grid gap-5">
      <Link href="/app/pay" className="text-sm font-bold text-[var(--brand)]">← Pay</Link>
      <header>
        <h1 className="text-2xl font-extrabold text-[var(--ink)] sm:text-3xl">Payment status</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">KobIQ confirms the result with the payment provider. Returning from checkout isn&apos;t proof of payment.</p>
      </header>
      {!ref ? <ErrorState title="No payment to check" message="Open this page from a payment in your list." /> : null}
      {error ? <ErrorState title="Couldn't check this payment" message={error.message} onRetry={() => void refetch()} /> : null}
      {busy && !payment ? <Skeleton className="h-40" /> : null}
      {!error && payment && st ? (
        <Card aria-live="polite">
          <div className="flex items-start justify-between gap-3"><p className="font-extrabold text-[var(--ink)]">{payment.description}</p><StatusBadge tone={st.tone}>{st.label}</StatusBadge></div>
          <p className="mt-2 text-sm text-[var(--muted)]">{st.detail}</p>
          <dl className="mt-4 grid gap-2 text-sm">
            <div className="flex justify-between gap-4"><dt className="text-[var(--muted)]">Amount</dt><dd><Amount value={payment.amount} size="sm" /></dd></div>
            <div className="flex justify-between gap-4"><dt className="text-[var(--muted)]">Your reference</dt><dd className="break-all font-mono text-xs">{payment.customer_reference}</dd></div>
            {payment.provider_reference ? <div className="flex justify-between gap-4"><dt className="text-[var(--muted)]">Provider reference</dt><dd className="break-all font-mono text-xs">{payment.provider_reference}</dd></div> : null}
            <div className="flex justify-between gap-4"><dt className="text-[var(--muted)]">Last updated</dt><dd>{dateTimeLabel(payment.updated_at)}</dd></div>
          </dl>
          <p className="mt-4 text-xs text-[var(--muted)]">KobIQ records the payment outcome. It doesn&apos;t track whether a separate service was delivered.</p>
          <div className="mt-3 flex flex-wrap gap-4 text-sm font-semibold text-[var(--brand)]">
            <Link href="/app/activity">Review activity →</Link>
            {payment.status === 'SUCCEEDED' && <Link href="/app/twin">See financial insights →</Link>}
            {payment.status === 'FAILED' && <Link href="/app/pay">Review before retrying →</Link>}
          </div>
          <Button variant="alt" className="mt-4" loading={busy} onClick={() => void refetch()}>Check again</Button>
        </Card>
      ) : null}
    </div>
  );
}

export default function PaymentComplete() {
  return <Suspense fallback={<Skeleton className="h-40" />}><Content /></Suspense>;
}
