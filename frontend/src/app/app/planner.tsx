"use client";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import { leftAfter, naira } from "@/lib/finance";
type Item = { id: string; title: string; amount: number; due: string };
const card = "space-y-2 rounded-2xl border border-slate-200 bg-white p-5";
export function Planner() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["commitments"], queryFn: () => api<Item[]>("/commitments") });
  const [have, setHave] = useState(""); const [cost, setCost] = useState(""); const [error, setError] = useState("");
  async function add(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); const form = e.currentTarget; const f = new FormData(form);
    try {
      await api("/commitments", { title: f.get("title"), amount: Number(f.get("amount")), due: f.get("due") });
      form.reset(); setError(""); await qc.invalidateQueries({ queryKey: ["commitments"] });
    } catch (x) { setError((x as Error).message); }
  }
  const left = leftAfter(have ? Number(have) : null, cost ? Number(cost) : null, q.data?.map(i => i.amount));
  return (
    <>
      <section className={card}>
        <h2 className="font-extrabold">Upcoming commitments</h2>
        {q.isPending && <div className="h-10 animate-pulse rounded-xl bg-slate-100" />}
        {q.data?.length === 0 && <p>Nothing added yet.</p>}
        {q.data?.map(i => <p key={i.id}>{i.title}: {naira(i.amount)} due {i.due} (you reported this)</p>)}
        <form onSubmit={add} className="grid gap-2 sm:grid-cols-3">
          <input name="title" required minLength={2} aria-label="Commitment" placeholder="Commitment" className="field" />
          <input name="amount" type="number" min="1" required aria-label="Commitment amount" placeholder="Amount" className="field" />
          <input name="due" type="date" required aria-label="Due date" className="field" />
          <button className="btn btn-alt sm:col-span-3">Add commitment</button>
        </form>
        {(error || q.error) && <p role="alert" className="text-red-700">{error || q.error?.message}</p>}
      </section>
      <section className={card}>
        <h2 className="font-extrabold">Can I afford it?</h2>
        <input type="number" min="0" aria-label="Money available" placeholder="Money you have now" value={have} onChange={e => setHave(e.target.value)} className="field" />
        <input type="number" min="0" aria-label="Cost" placeholder="Cost of the thing" value={cost} onChange={e => setCost(e.target.value)} className="field" />
        <p role="status">{left === null ? "Enter both amounts to see an estimate." : left >= 0 ? `Estimated ${naira(left)} left after this and all listed commitments.` : `Estimated shortfall of ${naira(-left)}.`}</p>
        <p className="text-sm text-ink">Based only on what you entered. Future income isn’t included.</p>
      </section>
      <section className={card}><h2 className="font-extrabold">Investments</h2><p>Not available. No licensed provider is connected.</p><button disabled className="btn btn-alt opacity-50">Invest</button></section>
    </>
  );
}
