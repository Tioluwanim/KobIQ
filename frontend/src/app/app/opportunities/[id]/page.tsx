"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
type Opp = { id: string; title: string; kind: string; closes: string; eligibility: string; verified: boolean };
export default function Detail() {
  const { id } = useParams<{ id: string }>();
  const [item, setItem] = useState<Opp | null>(); const [error, setError] = useState("");
  useEffect(() => { api<Opp[]>("/opportunities").then(l => setItem(l.find(o => o.id === id) ?? null), e => setError(e.message)); }, [id]);
  return (
    <main className="mx-auto max-w-xl px-5 py-10">
      <Link href="/app" className="underline">Back to KobIQ</Link>
      {error ? <p role="alert" className="mt-6">{error} <Link href="/login" className="underline">Sign in</Link></p>
        : item === undefined ? <div className="mt-6 h-40 animate-pulse rounded-2xl bg-slate-100" />
        : item === null ? <p className="mt-6">This opportunity is no longer listed.</p>
        : <><h1 className="mt-6 text-3xl font-extrabold">{item.title}</h1>
          <dl className="mt-4 space-y-3">{[["Type", item.kind], ["Eligibility", item.eligibility], ["Closing date", item.closes], ["Verification", item.verified ? "Verified" : "Not verified"], ["Next step", "Confirm the details with the provider before paying anything."]].map(([k, v]) => <div key={k}><dt className="font-bold">{k}</dt><dd className="text-ink">{v}</dd></div>)}</dl></>}
    </main>
  );
}
