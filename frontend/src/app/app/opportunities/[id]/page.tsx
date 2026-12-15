"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

type Opp = {
  id: string;
  title: string;
  summary: string;
  category: string;
  eligibility: string;
  link: string | null;
  cost_amount: string | null;
  closes_on: string | null;
  location: string | null;
  organiser_verified: boolean;
};

export default function Detail() {
  const { id } = useParams<{ id: string }>();
  const [item, setItem] = useState<Opp | null>();
  const [error, setError] = useState("");

  useEffect(() => {
    if (!id) return;
    api<Opp>(`/opportunities/${id}`)
      .then(setItem)
      .catch((e) => setError((e as Error).message));
  }, [id]);

  return (
    <main className="mx-auto max-w-2xl px-5 py-10">
      <Link href="/app" className="underline text-sm font-semibold text-[#4955c2]">
        Back to KobIQ
      </Link>
      {error ? (
        <p role="alert" className="mt-6 rounded-xl bg-red-50 p-4 text-red-700">
          {error} <Link href="/login" className="underline">Sign in</Link>
        </p>
      ) : item === undefined ? (
        <div className="mt-6 h-40 animate-pulse rounded-2xl bg-slate-100" />
      ) : item === null ? (
        <p className="mt-6">This opportunity is no longer listed.</p>
      ) : (
        <article className="mt-6 rounded-3xl border border-[#e2e5ef] bg-white p-6 shadow-sm">
          <p className="text-xs font-bold uppercase tracking-wider text-[#4955c2]">
            {item.category.replaceAll("_", " ")}
          </p>
          <h1 className="mt-2 text-3xl font-extrabold text-[#10172a]">{item.title}</h1>
          <p className="mt-3 text-[#515a70]">{item.summary}</p>
          <dl className="mt-6 space-y-4 text-sm">
            <div>
              <dt className="font-bold text-[#10172a]">Eligibility</dt>
              <dd className="text-[#515a70]">{item.eligibility}</dd>
            </div>
            <div>
              <dt className="font-bold text-[#10172a]">Closing date</dt>
              <dd className="text-[#515a70]">{item.closes_on ?? "Not specified"}</dd>
            </div>
            <div>
              <dt className="font-bold text-[#10172a]">Location</dt>
              <dd className="text-[#515a70]">{item.location ?? "Not specified"}</dd>
            </div>
            <div>
              <dt className="font-bold text-[#10172a]">Cost / fee</dt>
              <dd className="text-[#515a70]">{item.cost_amount ? `₦${item.cost_amount}` : "No fee listed"}</dd>
            </div>
            <div>
              <dt className="font-bold text-[#10172a]">Verification</dt>
              <dd className="text-[#515a70]">
                {item.organiser_verified
                  ? "Organiser verified by KobIQ moderation"
                  : "Verification pending / not verified"}
              </dd>
            </div>
          </dl>
          {item.link ? (
            <a
              href={item.link}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn-main mt-6 inline-flex"
            >
              Visit official listing
            </a>
          ) : null}
          <p className="mt-4 text-xs text-[#515a70]">
            Confirm details with the organiser before paying or sharing sensitive information.
          </p>
        </article>
      )}
    </main>
  );
}
