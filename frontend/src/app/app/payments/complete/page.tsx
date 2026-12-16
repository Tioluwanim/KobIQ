"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import { Amount, Button, Card, ErrorState, Skeleton, StatusBadge } from "@/components/ui";
import { api } from "@/lib/api";
import { dateTimeLabel, paymentStatus } from "@/lib/labels";
import type { Payment } from "@/lib/types";

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function Content() {
  const params = useSearchParams();
  const ref = params.get("order_id") || params.get("transactionReference") || params.get("transaction_reference") || params.get("reference") || "";
  const [payment, setPayment] = useState<Payment | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  /** Always asks the backend, which checks with the provider. The URL we landed on proves nothing. */
  const verify = useCallback(async (idOrRef: string) => {
    setBusy(true); setError("");
    try {
      const id = UUID.test(idOrRef) ? idOrRef : (await api<Payment>(`/payments/by-reference/${encodeURIComponent(idOrRef)}`)).id;
      setPayment(await api<Payment>(`/payments/${id}/verify`, { method: "POST" }));
    } catch (e) { setError((e as Error).message); } finally { setBusy(false); }
  }, []);

  useEffect(() => { if (ref) void verify(ref); }, [ref, verify]);
  const st = payment ? paymentStatus(payment.status) : null;

  return (
    <div className="grid gap-5">
      <Link href="/app/pay" className="text-sm font-bold text-[var(--brand)]">← Pay</Link>
      <header>
        <h1 className="text-2xl font-extrabold text-[var(--ink)] sm:text-3xl">Payment status</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">KobIQ confirms the result with the payment provider. Returning from checkout isn&apos;t proof of payment.</p>
      </header>
      {!ref ? <ErrorState title="No payment to check" message="Open this page from a payment in your list." /> : null}
      {error ? <ErrorState title="Couldn't check this payment" message={error} onRetry={() => void verify(ref)} /> : null}
      {busy && !payment ? <Skeleton className="h-40" /> : null}
      {payment && st ? (
        <Card aria-live="polite">
          <div className="flex items-start justify-between gap-3"><p className="font-extrabold text-[var(--ink)]">{payment.description}</p><StatusBadge tone={st.tone}>{st.label}</StatusBadge></div>
          <p className="mt-2 text-sm text-[var(--muted)]">{st.detail}</p>
          <dl className="mt-4 grid gap-2 text-sm">
            <div className="flex justify-between gap-4"><dt className="text-[var(--muted)]">Amount</dt><dd><Amount value={payment.amount} size="sm" /></dd></div>
            <div className="flex justify-between gap-4"><dt className="text-[var(--muted)]">Your reference</dt><dd className="font-mono text-xs">{payment.customer_reference}</dd></div>
            {payment.provider_reference ? <div className="flex justify-between gap-4"><dt className="text-[var(--muted)]">Provider reference</dt><dd className="font-mono text-xs">{payment.provider_reference}</dd></div> : null}
            <div className="flex justify-between gap-4"><dt className="text-[var(--muted)]">Last updated</dt><dd>{dateTimeLabel(payment.updated_at)}</dd></div>
          </dl>
          <p className="mt-4 text-xs text-[var(--muted)]">KobIQ records the payment outcome. It doesn&apos;t track whether a separate service was delivered.</p>
          <Button variant="alt" className="mt-4" loading={busy} onClick={() => void verify(payment.id)}>Check again</Button>
        </Card>
      ) : null}
    </div>
  );
}

export default function PaymentComplete() {
  return <Suspense fallback={<Skeleton className="h-40" />}><Content /></Suspense>;
}
