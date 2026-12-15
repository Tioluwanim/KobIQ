"use client";

import Link from "next/link";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api } from "@/lib/api";

type Payment = {
  id: string;
  order_type: string;
  amount: string;
  currency: string;
  customer_reference: string;
  provider_reference: string | null;
  status: string;
  description: string;
};

function PaymentCompleteContent() {
  const params = useSearchParams();
  const orderId =
    params.get("order_id") ||
    params.get("transactionReference") ||
    params.get("transaction_reference") ||
    params.get("reference") ||
    "";
  const [payment, setPayment] = useState<Payment | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function verify(idOrRef: string) {
    setBusy(true);
    setError("");
    try {
      const isUuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(idOrRef);
      let orderIdToVerify = idOrRef;
      if (!isUuid) {
        const byRef = await api<Payment>(`/payments/by-reference/${encodeURIComponent(idOrRef)}`);
        orderIdToVerify = byRef.id;
      }
      const result = await api<Payment>(`/payments/${orderIdToVerify}/verify`, { method: "POST" });
      setPayment(result);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    if (orderId) void verify(orderId);
  }, [orderId]);

  return (
    <main className="mx-auto max-w-xl px-5 py-12">
      <Link href="/app" className="text-sm font-semibold text-[#4955c2] underline">
        Back to KobIQ
      </Link>
      <h1 className="mt-4 text-3xl font-extrabold text-[#10172a]">Payment status</h1>
      <p className="mt-2 text-sm text-[#515a70]">
        KobIQ confirms payments server-side with Novac. A redirect alone does not mean a service was delivered.
      </p>

      {!orderId ? (
        <p className="mt-6 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          Missing payment reference. Open this page from a KobIQ checkout flow. If Novac redirected you here, copy the order reference from your KobIQ activity and contact support.
        </p>
      ) : null}

      {error ? <p role="alert" className="mt-4 rounded-xl bg-red-50 p-4 text-sm text-red-700">{error}</p> : null}

      {payment ? (
        <div className="mt-6 rounded-2xl border border-[#e2e5ef] bg-white p-5">
          <p className="text-xs font-bold uppercase tracking-wider text-[#515a70]">Order</p>
          <p className="mt-1 font-extrabold text-[#10172a]">{payment.description}</p>
          <dl className="mt-4 space-y-2 text-sm">
            <div className="flex justify-between gap-4"><dt className="text-[#515a70]">Status</dt><dd className="font-bold">{payment.status}</dd></div>
            <div className="flex justify-between gap-4"><dt className="text-[#515a70]">Amount</dt><dd className="font-bold">{payment.currency} {payment.amount}</dd></div>
            <div className="flex justify-between gap-4"><dt className="text-[#515a70]">Reference</dt><dd className="font-mono text-xs">{payment.customer_reference}</dd></div>
          </dl>
          <button disabled={busy} onClick={() => void verify(payment.id)} className="btn btn-alt mt-5">
            {busy ? "Checking..." : "Refresh status"}
          </button>
        </div>
      ) : orderId ? (
        <div className="mt-6 rounded-2xl border border-[#e2e5ef] bg-white p-5 text-sm text-[#515a70]">
          {busy ? "Checking payment status..." : "No payment details loaded yet."}
        </div>
      ) : null}
    </main>
  );
}

function PaymentCompleteFallback() {
  return (
    <main className="mx-auto max-w-xl px-5 py-12">
      <p className="text-sm text-[#515a70]">Loading payment status...</p>
    </main>
  );
}

export default function PaymentComplete() {
  return (
    <Suspense fallback={<PaymentCompleteFallback />}>
      <PaymentCompleteContent />
    </Suspense>
  );
}
