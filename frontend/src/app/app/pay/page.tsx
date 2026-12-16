"use client";
import { useQuery } from "@tanstack/react-query";
import { Receiving } from "./receiving";
import { ExternalLink } from "lucide-react";
import Link from "next/link";
import { useRef, useState, type FormEvent } from "react";
import { Amount, Button, Card, EmptyState, ErrorState, Input, SectionHeading, Skeleton, StatusBadge } from "@/components/ui";
import { api } from "@/lib/api";
import { dateTimeLabel, paymentStatus } from "@/lib/labels";
import { usePayments, useRefreshAll } from "@/lib/queries";
import { useRun } from "@/lib/use-run";
import type { Checkout, Payment } from "@/lib/types";

/** Checkout links must be https. The user sees the destination host and follows it themselves. */
function safeCheckout(url: string) {
  try { const u = new URL(url); return u.protocol === "https:" && !u.username && !u.password ? u : null; } catch { return null; }
}

export default function PayPage() {
  const { run, busy } = useRun();
  const refresh = useRefreshAll();
  const attempt = useRef<{ payload: string; key: string } | null>(null);
  const payments = usePayments();
  const config = useQuery({ queryKey: ['payment-config'], retry: false,
    queryFn: () => api<{checkout_configured: boolean; environment: 'test' | 'live'}>('/payments/capabilities') });
  const [checkout, setCheckout] = useState<{ order: Payment; url: URL } | null>(null);

  async function start(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    await run(async () => {
      const body = { amount: f.get("amount"), description: f.get("description"), order_type: "general" };
      const payload = JSON.stringify(body);
      if (attempt.current?.payload !== payload) attempt.current = { payload, key: crypto.randomUUID() };
      const order = await api<Payment>("/payments", {
        method: "POST", body, headers: { "Idempotency-Key": attempt.current.key },
      });
      void refresh("payments");
      if (order.status !== "CREATED") throw new Error("This order already exists. Check its status in Your payments before continuing.");
      await initiate(order);
    });
  }

  async function initiate(order: Payment) {
    try {
      const co = await api<Checkout>(`/payments/${order.id}/initiate`, { method: "POST" });
      const url = safeCheckout(co.redirect_url);
      if (!url || co.order_id !== order.id || co.status !== "PENDING") throw new Error("The payment provider returned an unusable checkout link. Check your payment history before trying again.");
      attempt.current = null;
      setCheckout({ order, url });
    } finally {
      void refresh('payments');
    }
  }

  return (
    <div className="grid gap-5">
      <header>
        <h1 className="text-2xl font-extrabold text-[var(--ink)] sm:text-3xl">Pay</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">Pay through KobIQ&apos;s payment partner, Novac. KobIQ isn&apos;t a bank and there&apos;s no wallet to fund. You pay directly at checkout.</p>
      </header>
      {process.env.NEXT_PUBLIC_NOVAC_RECEIVING_ENABLED === "true" && <Receiving />}

      {config.isPending ? <Skeleton className="h-32" /> : config.isError ? <ErrorState message="Could not check payment configuration." onRetry={() => void config.refetch()} /> :
        !config.data.checkout_configured ? <Card>Checkout is unavailable. You can still review previous orders.</Card> : checkout ? (
        <Card aria-live="polite">
          <h2 className="font-extrabold text-[var(--ink)]">Ready to pay</h2>
          <p className="mt-1 text-sm text-[var(--muted)]">{checkout.order.description} · <Amount value={checkout.order.amount} size="sm" /></p>
          <p className="mt-2 break-all text-xs">Reference: {checkout.order.customer_reference}</p>
          <p className="mt-3 text-sm text-[var(--muted)]">You&apos;ll continue to <span className="font-bold text-[var(--ink)]">{checkout.url.host}</span> to complete payment. When you come back, KobIQ checks the result with the provider. Coming back doesn&apos;t prove you paid.</p>
          <div className="mt-4 flex flex-wrap gap-2">
            <a href={checkout.url.toString()} rel="noopener noreferrer" className="btn btn-main">Continue to checkout <ExternalLink className="size-4" aria-hidden /></a>
            <Button variant="alt" onClick={() => setCheckout(null)}>Back to payments</Button>
          </div>
        </Card>
      ) : (
        <Card>
          <SectionHeading title="New payment" description={config.data.environment === "test" ? "Test checkout only. Do not use real funds." : "This pays the KobIQ merchant, not a beneficiary. A description is not a transfer instruction."} />
          <form onSubmit={start} className="grid gap-3 sm:grid-cols-2">
            <Input label="What is this for?" name="description" required maxLength={200} className="sm:col-span-2" />
            <Input label="Amount (NGN)" name="amount" type="number" inputMode="decimal" min="1" step="0.01" required />
            <Button type="submit" loading={busy} className="sm:col-span-2">Review and continue</Button>
          </form>
          <p className="mt-3 text-xs text-[var(--muted)]">Airtime, data and bill payments aren&apos;t available yet.</p>
        </Card>
      )}

      <section>
        <SectionHeading title="Your payments" action={<Link className="text-sm font-semibold text-[var(--brand)]" href="/app/activity">All activity →</Link>} />
        {payments.isPending ? <Skeleton className="h-20" /> : payments.isError ? <ErrorState message={payments.error.message} onRetry={() => void payments.refetch()} />
          : payments.data.items.length ? (
            <Card className="p-0 sm:p-0"><ul className="divide-y divide-[var(--divider)]">
              {payments.data.items.map((p) => { const st = paymentStatus(p.status); return (
                <li key={p.id}><Link href={`/app/payments/complete?order_id=${p.id}`} className="flex items-center justify-between gap-3 p-4 hover:bg-[var(--soft)]">
                  <div className="min-w-0"><p className="truncate text-sm font-semibold text-[var(--ink)]">{p.description}</p><p className="break-all text-xs text-[var(--muted)]">{p.customer_reference} · {dateTimeLabel(p.created_at)}</p></div>
                  <div className="text-right"><Amount value={p.amount} size="sm" /><div className="mt-1"><StatusBadge tone={st.tone}>{st.label}</StatusBadge></div></div>
                </Link>
                  {config.data?.checkout_configured && p.status === 'CREATED' && !p.provider_reference && (!p.expires_at || Date.parse(p.expires_at) > Date.now()) && !checkout &&
                    <Button variant="alt" className="mb-3 ml-4" loading={busy} onClick={() => void run(() => initiate(p))}>Continue this order</Button>}
                </li>
              ); })}
            </ul></Card>
          ) : <EmptyState title="No payments yet" description="Payments you start here will be listed with their confirmed status." />}
      </section>
    </div>
  );
}
